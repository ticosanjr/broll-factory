"""Orquestrador de ingestão: URL → B-roll normalizado no inbox (+indexação)."""

from __future__ import annotations

import contextlib
import re
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import numpy as np
from pydantic import BaseModel, Field

from broll_factory.config import Settings
from broll_factory.db import (
    AssetCreate,
    AssetRecord,
    AssetRepository,
    format_dhash,
    normalize_tag,
)
from broll_factory.extractors.tweet import (
    TweetData,
    download_image_as_data_uri,
    resolve_tweet_provider,
)
from broll_factory.extractors.video import (
    download_video_section,
    slice_video_into_brolls,
)
from broll_factory.extractors.web import capture_website
from broll_factory.http_utils import clean_source_url
from broll_factory.io_utils import move_atomic
from broll_factory.media.ffmpeg import (
    FitMode,
    KenBurnsMotion,
    compute_sha256,
    extract_middle_frame,
    image_to_ken_burns,
    normalize_video,
    probe_media,
)
from broll_factory.media.quality import compute_dhash, hamming_distance
from broll_factory.render.renderer import (
    RenderOptions,
    Site3DPayload,
    TweetCardPayload,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.search.embedder import Embedder, SemanticSearchEngine

UrlKind = Literal["tweet", "video", "website"]

_KEN_BURNS_ROTATION: tuple[KenBurnsMotion, ...] = (
    "zoom_in",
    "pan_left",
    "zoom_out",
    "pan_right",
    "diagonal_kb",
)


class BatchIngestReport(BaseModel):
    """Relatório de ingestão em lote: criados e erros por URL (nunca silenciados)."""

    created: list[AssetRecord] = Field(default_factory=list)
    errors: list[tuple[str, str, str]] = Field(default_factory=list)


def classify_url(url: str) -> UrlKind:
    """Classifica uma URL em tweet, video ou website."""
    candidate = str(url).strip()
    if not candidate:
        raise ValueError("url vazia")
    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"URL inválida (esperado http/https): {url!r}")
    host = parsed.hostname.lower()
    for prefix in ("www.", "m.", "mobile."):
        if host.startswith(prefix):
            host = host[len(prefix) :]
            break
    path = parsed.path or ""
    if host in ("x.com", "twitter.com") and "/status/" in path:
        return "tweet"
    if host in ("youtube.com", "youtu.be", "facebook.com", "fb.watch"):
        return "video"
    return "website"


def _slugify(value: str, fallback: str = "asset") -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", str(value)).strip("-").lower()
    return slug[:80] or fallback


def _merged_tags(mandatory: Sequence[str], extra_tags: Sequence[str]) -> list[str]:
    merged = [normalize_tag(tag) for tag in mandatory]
    merged.extend(normalize_tag(tag) for tag in extra_tags)
    return list(dict.fromkeys(merged))


def _validate_max_duplicate_sim(value: float | None) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not (0.0 < float(value) <= 1.0):
        raise ValueError("max_duplicate_sim deve estar no intervalo (0.0, 1.0]")


def _validate_max_dhash_distance(value: int | None) -> None:
    if value is None:
        return
    if isinstance(value, bool) or int(value) < 0:
        raise ValueError("max_dhash_distance deve ser >= 0")


class IngestPipeline:
    """Converte URLs (X, YouTube/Facebook, sites) em assets no inbox."""

    def __init__(
        self,
        settings: Settings,
        repo: AssetRepository,
        embedder: Embedder | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.embedder = embedder
        self.settings.ensure_dirs()

    # -- registro ----------------------------------------------------------

    def _find_visual_duplicate(
        self, candidate: Path | np.ndarray, max_duplicate_sim: float = 0.95
    ) -> int | None:
        """Maior similaridade (mesmo modelo) em inbox/approved, se >= limiar."""
        _validate_max_duplicate_sim(float(max_duplicate_sim))
        if self.embedder is None:
            return None
        if isinstance(candidate, np.ndarray):
            vector = np.asarray(candidate, dtype=np.float32).reshape(-1)
        else:
            vector = np.asarray(
                self.embedder.embed_image(Path(candidate)), dtype=np.float32
            ).reshape(-1)
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = (vector / norm).astype(np.float32)
        best_id: int | None = None
        best_sim = -2.0
        for status in ("inbox", "approved"):
            for row in self.repo.load_embeddings(status=status, media_type="video"):
                if row.model_id != self.embedder.model_id:
                    continue
                existing = np.frombuffer(row.vector, dtype=np.float32)
                if existing.size != vector.size or int(row.dim) != int(existing.size):
                    continue
                existing_norm = float(np.linalg.norm(existing))
                if existing_norm > 0:
                    existing = (existing / existing_norm).astype(np.float32)
                sim = float(np.dot(vector, existing))
                if sim >= float(max_duplicate_sim) and sim > best_sim:
                    best_sim = sim
                    best_id = int(row.asset_id)
        return best_id

    def _register_file(
        self,
        *,
        temp_file: Path,
        stem_hint: str,
        source_url: str | None,
        source_type: str,
        title: str,
        tags: Sequence[str],
        max_duplicate_sim: float | None = None,
        max_dhash_distance: int | None = None,
        creator: str = "",
        license: str = "local_curated",
    ) -> AssetRecord:
        source_temp = Path(temp_file)
        if not source_temp.exists():
            raise FileNotFoundError(f"arquivo temporário não encontrado: {source_temp}")
        sha256 = compute_sha256(source_temp)
        existing = self.repo.get_by_sha256(sha256)
        if existing is not None:
            source_temp.unlink(missing_ok=True)
            return existing

        self.settings.ensure_dirs()
        media_dir = Path(self.settings.media_dir or (self.settings.data_dir / "media"))
        thumb_dir = Path(self.settings.thumb_dir or (self.settings.data_dir / "thumbs"))
        suffix = source_temp.suffix.lower() or ".mp4"
        stem = f"{_slugify(stem_hint)}_{sha256[:12]}"
        final_path = media_dir / f"{stem}{suffix}"
        move_atomic(source_temp, final_path)

        info = probe_media(final_path)
        thumb_path = thumb_dir / f"{stem}.png"
        extract_middle_frame(
            final_path, thumb_path, duration_sec=float(info.duration_sec)
        )
        candidate_dhash = compute_dhash(thumb_path)
        candidate_dhash_hex = format_dhash(candidate_dhash)
        if max_dhash_distance is not None:
            for existing_id, existing_hash in self.repo.list_dhashes(
                media_type="video", statuses=("inbox", "approved")
            ):
                if (
                    hamming_distance(candidate_dhash, existing_hash)
                    <= int(max_dhash_distance)
                ):
                    existing_record = self.repo.get_asset(existing_id)
                    if existing_record is not None:
                        with contextlib.suppress(OSError):
                            final_path.unlink(missing_ok=True)
                        with contextlib.suppress(OSError):
                            thumb_path.unlink(missing_ok=True)
                        return existing_record
        if self.embedder is not None and max_duplicate_sim is not None:
            duplicate_id = self._find_visual_duplicate(
                thumb_path, float(max_duplicate_sim)
            )
            if duplicate_id is not None:
                existing_record = self.repo.get_asset(duplicate_id)
                if existing_record is not None:
                    with contextlib.suppress(OSError):
                        final_path.unlink(missing_ok=True)
                    with contextlib.suppress(OSError):
                        thumb_path.unlink(missing_ok=True)
                    return existing_record
        payload = AssetCreate(
            file_path=final_path,
            sha256=sha256,
            thumb_path=thumb_path,
            source_url=clean_source_url(source_url) or None,
            creator=creator,
            license=license,
            source_type=source_type,
            duration_sec=float(info.duration_sec),
            width=int(info.width),
            height=int(info.height),
            has_alpha=bool(info.has_alpha),
            status="inbox",
            title=title or "",
            dhash=candidate_dhash_hex,
        )
        record = self.repo.create_asset(payload, tags=list(tags))
        if self.embedder is not None:
            SemanticSearchEngine(self.repo, self.embedder).index_asset(record.id)
        return record

    def _work_dir(self) -> Path:
        tmp_dir = Path(self.settings.tmp_dir or (self.settings.data_dir / "tmp"))
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="ingest-", dir=str(tmp_dir)))

    @staticmethod
    def _cleanup_dir(path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    # -- branches ----------------------------------------------------------

    def _ingest_tweet(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> list[AssetRecord]:
        provider = resolve_tweet_provider(self.settings)
        tweet: TweetData = provider.fetch(url)
        records: list[AssetRecord] = []
        if tweet.has_video and prefer_tweet_video:
            download_target = tweet.video_url or url
            downloaded = download_video_section(
                download_target,
                work_dir / "tweet-video-download",
                cookies_file=self.settings.ytdlp_cookies_file,
                cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                js_runtime=self.settings.ytdlp_js_runtime,
            )
            normalized_temp = work_dir / "tweet_video_normalized.mp4"
            normalize_video(
                Path(downloaded),
                normalized_temp,
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            video_tags = _merged_tags(
                ["tipo:tweet-video", "uso:fullscreen"], extra_tags
            )
            records.append(
                self._register_file(
                    temp_file=normalized_temp,
                    stem_hint=f"tweetvideo_{tweet.tweet_id}",
                    source_url=url,
                    source_type="video",
                    title=(tweet.text or "")[:80],
                    tags=video_tags,
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    creator=f"@{tweet.author_handle}" if tweet.author_handle else "",
                    license="social_embed",
                )
            )
            if not alpha:
                return records
        avatar_uri = (
            download_image_as_data_uri(tweet.avatar_url)
            if tweet.avatar_url
            else None
        )
        media_uri: str | None = None
        if tweet.media_urls:
            media_uri = download_image_as_data_uri(tweet.media_urls[0])
        payload = TweetCardPayload(
            author_name=tweet.author_name,
            author_handle=tweet.author_handle,
            text=tweet.text,
            created_at=tweet.created_at,
            verified=bool(tweet.verified),
            avatar_data_uri=avatar_uri,
            media_data_uri=media_uri,
            likes=tweet.likes,
            retweets=tweet.retweets,
            alpha=bool(alpha),
        )
        alpha_fmt = self.settings.default_alpha_format
        suffix = alpha_fmt if alpha else "mp4"
        temp_output = work_dir / f"tweet.{suffix}"
        render_tweet_card(
            payload,
            temp_output,
            RenderOptions(
                alpha=bool(alpha),
                alpha_format=alpha_fmt,
                encoder=self.settings.video_encoder,
            ),
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:tweet", uso_tag], extra_tags)
        record = self._register_file(
            temp_file=temp_output,
            stem_hint=f"tweet_{tweet.tweet_id}",
            source_url=url,
            source_type="tweet",
            title=(tweet.text or "")[:80],
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
            creator=f"@{tweet.author_handle}" if tweet.author_handle else "",
            license="social_embed",
        )
        records.append(record)
        return records

    def _ingest_website(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        include_ken_burns: bool,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
    ) -> list[AssetRecord]:
        capture_dir = work_dir / "capture"
        capture_dir.mkdir(parents=True, exist_ok=True)
        if include_ken_burns:
            result = capture_website(url, capture_dir, extract_images=True)
        else:
            result = capture_website(url, capture_dir)
        screenshot_path = Path(result.screenshot_path)
        title = str(getattr(result, "title", "") or "")
        alpha_fmt = self.settings.default_alpha_format
        suffix = alpha_fmt if alpha else "mp4"
        temp_output = work_dir / f"site3d.{suffix}"
        site_payload = Site3DPayload(
            screenshot_path=screenshot_path,
            title=title,
            url_label=url,
            alpha=bool(alpha),
        )
        render_site_3d(
            site_payload,
            temp_output,
            RenderOptions(
                alpha=bool(alpha),
                alpha_format=alpha_fmt,
                encoder=self.settings.video_encoder,
            ),
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        site_tags = _merged_tags(["tipo:site3d", uso_tag], extra_tags)
        records = [
            self._register_file(
                temp_file=temp_output,
                stem_hint=f"site_{_slugify(url)}",
                source_url=url,
                source_type="website",
                title=title or url,
                tags=site_tags,
                max_duplicate_sim=max_duplicate_sim,
                max_dhash_distance=max_dhash_distance,
            )
        ]
        if include_ken_burns:
            extracted = list(getattr(result, "extracted_images", []) or [])
            ken_tags = _merged_tags(
                ["tipo:kenburns", "uso:fullscreen"], extra_tags
            )
            for index, image_obj in enumerate(extracted, start=1):
                image_path = Path(str(image_obj))
                if not image_path.exists():
                    continue
                temp_ken = work_dir / f"kenburns_{index}.mp4"
                motion = _KEN_BURNS_ROTATION[(index - 1) % len(_KEN_BURNS_ROTATION)]
                image_to_ken_burns(
                    image_path,
                    temp_ken,
                    encoder=self.settings.video_encoder,
                    motion=motion,
                )
                records.append(
                    self._register_file(
                        temp_file=temp_ken,
                        stem_hint=f"kenburns_{image_path.stem}",
                        source_url=url,
                        source_type="image",
                        title=image_path.stem,
                        tags=ken_tags,
                        max_duplicate_sim=max_duplicate_sim,
                        max_dhash_distance=max_dhash_distance,
                    )
                )
        return records

    def _ingest_video(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        alpha: bool,
        start_sec: float | None,
        end_sec: float | None,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> list[AssetRecord]:
        download_dir = work_dir / "download"
        downloaded = download_video_section(
            url,
            download_dir,
            start_sec=start_sec,
            end_sec=end_sec,
            cookies_file=self.settings.ytdlp_cookies_file,
            cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
            js_runtime=self.settings.ytdlp_js_runtime,
        )
        normalized_temp = work_dir / "video_normalized.mp4"
        normalize_video(
            Path(downloaded),
            normalized_temp,
            encoder=self.settings.video_encoder,
            fit_mode=fit_mode,
        )
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:footage", uso_tag], extra_tags)
        record = self._register_file(
            temp_file=normalized_temp,
            stem_hint=f"video_{Path(downloaded).stem}",
            source_url=url,
            source_type="video",
            title=Path(downloaded).stem,
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
        )
        return [record]

    # -- API pública ---------------------------------------------------------

    def ingest_url(
        self,
        url: str,
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        start_sec: float | None = None,
        end_sec: float | None = None,
        include_ken_burns: bool = False,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> list[AssetRecord]:
        _validate_max_duplicate_sim(max_duplicate_sim)
        _validate_max_dhash_distance(max_dhash_distance)
        kind = classify_url(url)
        # Valida tags extras antes de qualquer trabalho custoso (fail-fast).
        _merged_tags([], list(extra_tags))
        work_dir = self._work_dir()
        try:
            if kind == "tweet":
                return self._ingest_tweet(
                    url,
                    work_dir,
                    list(extra_tags),
                    bool(alpha),
                    prefer_tweet_video=bool(prefer_tweet_video),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    fit_mode=fit_mode,
                )
            if kind == "website":
                return self._ingest_website(
                    url,
                    work_dir,
                    list(extra_tags),
                    bool(alpha),
                    bool(include_ken_burns),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                )
            return self._ingest_video(
                url,
                work_dir,
                list(extra_tags),
                bool(alpha),
                start_sec,
                end_sec,
                max_duplicate_sim=max_duplicate_sim,
                max_dhash_distance=max_dhash_distance,
                fit_mode=fit_mode,
            )
        finally:
            self._cleanup_dir(work_dir)

    def ingest_entity_video(
        self,
        url_or_path: str,
        entity_slug: str,
        max_clips: int = 30,
        auto_approve: bool = False,
        extra_tags: Sequence[str] = (),
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> list[AssetRecord]:
        _validate_max_duplicate_sim(max_duplicate_sim)
        _validate_max_dhash_distance(max_dhash_distance)
        entity_tag = normalize_tag(f"ent:{entity_slug}")
        mandatory = [entity_tag, "tipo:footage", "uso:fullscreen"]
        tags = _merged_tags(mandatory, list(extra_tags))
        work_dir = self._work_dir()
        try:
            local_candidate = Path(str(url_or_path))
            if local_candidate.exists():
                source_path = local_candidate
                source_url: str | None = str(local_candidate)
            else:
                download_dir = work_dir / "download"
                source_path = Path(
                    download_video_section(
                        str(url_or_path),
                        download_dir,
                        start_sec=None,
                        end_sec=None,
                        cookies_file=self.settings.ytdlp_cookies_file,
                        cookies_from_browser=self.settings.ytdlp_cookies_from_browser,
                        js_runtime=self.settings.ytdlp_js_runtime,
                    )
                )
                source_url = str(url_or_path)
            clips_dir = work_dir / "clips"
            clips = slice_video_into_brolls(
                source_path,
                clips_dir,
                max_clips=int(max_clips),
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            records: list[AssetRecord] = []
            for index, clip_obj in enumerate(list(clips), start=1):
                clip_path = Path(str(clip_obj))
                record = self._register_file(
                    temp_file=clip_path,
                    stem_hint=f"entity_{entity_slug}_{index}",
                    source_url=source_url,
                    source_type="video",
                    title=f"{entity_slug} clip {index}",
                    tags=tags,
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                )
                if auto_approve and record.status != "approved":
                    record = self.repo.set_status(record.id, "approved")
                records.append(record)
            return records
        finally:
            self._cleanup_dir(work_dir)

    def ingest_urls_batch(
        self,
        urls: Sequence[str],
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        start_sec: float | None = None,
        end_sec: float | None = None,
        include_ken_burns: bool = False,
        prefer_tweet_video: bool = True,
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> BatchIngestReport:
        report = BatchIngestReport()
        for url in list(urls):
            try:
                records = self.ingest_url(
                    str(url),
                    extra_tags=list(extra_tags),
                    alpha=bool(alpha),
                    start_sec=start_sec,
                    end_sec=end_sec,
                    include_ken_burns=bool(include_ken_burns),
                    prefer_tweet_video=bool(prefer_tweet_video),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    fit_mode=fit_mode,
                )
                report.created.extend(records)
            except Exception as exc:
                report.errors.append(
                    (str(url), type(exc).__name__, str(exc))
                )
        return report


__all__ = [
    "BatchIngestReport",
    "IngestPipeline",
    "UrlKind",
    "classify_url",
]
