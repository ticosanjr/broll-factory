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
from broll_factory.extractors.web import (
    WebCaptureResult,
    WebSessionConfig,
    capture_website,
    capture_website_passages,
)
from broll_factory.extractors.web_utils import decode_data_uri_to_file, parse_text_fragment
from broll_factory.http_utils import build_http_client, clean_source_url, download_with_limit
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
    SiteRenderConfig,
    TweetCardPayload,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.search.embedder import Embedder, SemanticSearchEngine

UrlKind = Literal["tweet", "video", "image", "website", "data_video", "data_image"]

_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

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
    """Classifica uma URL/data URI em tweet, video, image, website ou data_*."""
    candidate = str(url).strip()
    if not candidate:
        raise ValueError("url vazia")
    if candidate.startswith("data:"):
        mime = candidate[len("data:") :].split(";", 1)[0].strip().lower()
        if mime.startswith("video/"):
            return "data_video"
        if mime.startswith("image/"):
            return "data_image"
        raise ValueError(f"data URI não suportada (MIME: {mime or '<vazio>'})")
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
    if path.lower().endswith(_IMAGE_EXTENSIONS):
        return "image"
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

    def _resolved_site_config(
        self, site_config: SiteRenderConfig | None
    ) -> SiteRenderConfig:
        if site_config is not None:
            return site_config
        return SiteRenderConfig(
            duration_sec=float(self.settings.site_default_duration_sec)
        )

    def _resolved_web_session(
        self, web_session: WebSessionConfig | None
    ) -> WebSessionConfig:
        if web_session is not None:
            return web_session
        return WebSessionConfig.from_settings(self.settings)

    def pre_capture_websites(
        self,
        urls: Sequence[str],
        work_dir: Path,
        *,
        site_config: SiteRenderConfig,
        web_session: WebSessionConfig,
    ) -> dict[str, WebCaptureResult | Exception]:
        """Captura cada ``base_url`` uma vez (1 carregamento para N passagens)."""
        groups: dict[str, list[str]] = {}
        for raw_url in urls:
            original = str(raw_url)
            try:
                kind = classify_url(original)
            except ValueError:
                continue
            if kind != "website":
                continue
            base_url, _highlight = parse_text_fragment(original)
            groups.setdefault(base_url, []).append(original)
        results: dict[str, WebCaptureResult | Exception] = {}
        for group_index, (base_url, originals) in enumerate(groups.items(), start=1):
            passages = [parse_text_fragment(url)[1] for url in originals]
            capture_dir = Path(work_dir) / f"precapture-{group_index:02d}"
            try:
                captured = capture_website_passages(
                    base_url,
                    passages,
                    capture_dir,
                    session=web_session,
                )
            except Exception as exc:
                for original in originals:
                    results[original] = exc
                continue
            for original, result in zip(originals, captured, strict=False):
                results[original] = result
        return results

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
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        *,
        _precaptured: WebCaptureResult | Exception | None = None,
    ) -> list[AssetRecord]:
        resolved_site_config = self._resolved_site_config(site_config)
        resolved_session = self._resolved_web_session(web_session)
        base_url, fragment_text = parse_text_fragment(url)
        effective_highlight = (
            fragment_text if resolved_site_config.enable_highlight else None
        )
        if isinstance(_precaptured, Exception):
            raise _precaptured
        capture_dir = work_dir / "capture"
        capture_dir.mkdir(parents=True, exist_ok=True)
        if _precaptured is not None:
            result = _precaptured
        elif include_ken_burns:
            result = capture_website(
                base_url,
                capture_dir,
                extract_images=True,
                highlight_text=effective_highlight,
                session=resolved_session,
            )
        else:
            result = capture_website(
                base_url,
                capture_dir,
                highlight_text=effective_highlight,
                session=resolved_session,
            )
        screenshot_path = Path(result.screenshot_path)
        title = str(getattr(result, "title", "") or "")
        if resolved_site_config.scroll_start_pct is not None:
            scroll_start = float(resolved_site_config.scroll_start_pct)
        elif effective_highlight:
            scroll_start = float(result.recommended_scroll_start_pct)
        elif resolved_site_config.scroll_mode in ("down_up", "up_down"):
            scroll_start = 0.0
        else:
            scroll_start = float(result.recommended_scroll_start_pct)
        if resolved_site_config.scroll_end_pct is not None:
            scroll_end = float(resolved_site_config.scroll_end_pct)
        elif effective_highlight:
            scroll_end = float(result.recommended_scroll_end_pct)
        elif resolved_site_config.scroll_mode in ("down_up", "up_down"):
            scroll_end = 0.85
        else:
            scroll_end = float(result.recommended_scroll_end_pct)
        alpha_fmt = self.settings.default_alpha_format
        suffix = alpha_fmt if alpha else "mp4"
        temp_output = work_dir / f"site3d.{suffix}"
        site_payload = Site3DPayload(
            screenshot_path=screenshot_path,
            title=title,
            url_label=url,
            scroll_start_pct=scroll_start,
            scroll_end_pct=scroll_end,
            tilt_x_deg=float(resolved_site_config.tilt_x_deg),
            tilt_y_deg=float(resolved_site_config.tilt_y_deg),
            camera_preset=resolved_site_config.camera_preset,
            alpha=bool(alpha),
            scroll_mode=resolved_site_config.scroll_mode,
            animated=bool(resolved_site_config.animated),
            enable_3d=bool(resolved_site_config.enable_3d),
            enable_scroll=bool(resolved_site_config.enable_scroll),
        )
        render_site_3d(
            site_payload,
            temp_output,
            RenderOptions(
                duration_sec=float(resolved_site_config.duration_sec),
                alpha=bool(alpha),
                alpha_format=alpha_fmt,
                encoder=self.settings.video_encoder,
            ),
        )
        effective_max_sim = None if effective_highlight else max_duplicate_sim
        effective_max_dhash = None if effective_highlight else max_dhash_distance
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
                max_duplicate_sim=effective_max_sim,
                max_dhash_distance=effective_max_dhash,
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
                        max_duplicate_sim=effective_max_sim,
                        max_dhash_distance=effective_max_dhash,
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
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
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
        uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
        tags = _merged_tags(["tipo:footage", uso_tag], extra_tags)
        if (
            slice_long_videos
            and start_sec is None
            and end_sec is None
            and float(probe_media(Path(downloaded)).duration_sec)
            > float(long_video_threshold_sec)
        ):
            clips_dir = work_dir / "slices"
            clips = slice_video_into_brolls(
                Path(downloaded),
                clips_dir,
                max_clips=int(clips_per_video),
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            sliced_records: list[AssetRecord] = []
            for clip_index, clip_obj in enumerate(list(clips), start=1):
                sliced_records.append(
                    self._register_file(
                        temp_file=Path(str(clip_obj)),
                        stem_hint=f"video_{Path(downloaded).stem}_{clip_index}",
                        source_url=url,
                        source_type="video",
                        title=Path(downloaded).stem,
                        tags=tags,
                        max_duplicate_sim=max_duplicate_sim,
                        max_dhash_distance=max_dhash_distance,
                    )
                )
            return sliced_records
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

    def _ingest_image_url(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
    ) -> list[AssetRecord]:
        image_path = work_dir / "downloaded_image"
        with build_http_client(timeout=30.0) as client:
            download_with_limit(
                client, url, image_path, max_bytes=15 * 1024 * 1024
            )
        temp_ken = work_dir / "image_normalized.mp4"
        image_to_ken_burns(
            image_path,
            temp_ken,
            duration_sec=2.0,
            encoder=self.settings.video_encoder,
        )
        tags = _merged_tags(["tipo:kenburns", "uso:fullscreen"], extra_tags)
        stem = Path(urlparse(url).path).stem or "image"
        record = self._register_file(
            temp_file=temp_ken,
            stem_hint=f"image_{stem}",
            source_url=url,
            source_type="image",
            title=stem,
            tags=tags,
            max_duplicate_sim=max_duplicate_sim,
            max_dhash_distance=max_dhash_distance,
        )
        return [record]

    def _ingest_data_uri(
        self,
        url: str,
        work_dir: Path,
        extra_tags: Sequence[str],
        max_duplicate_sim: float | None = 0.95,
        max_dhash_distance: int | None = 6,
        fit_mode: FitMode = "auto",
    ) -> list[AssetRecord]:
        decoded_path, decoded_kind = decode_data_uri_to_file(
            url, work_dir / "datauri", "asset"
        )
        if decoded_kind == "video":
            temp_output = work_dir / "data_video_normalized.mp4"
            normalize_video(
                decoded_path,
                temp_output,
                encoder=self.settings.video_encoder,
                fit_mode=fit_mode,
            )
            tags = _merged_tags(["tipo:footage", "uso:fullscreen"], extra_tags)
            record = self._register_file(
                temp_file=temp_output,
                stem_hint="data_video",
                source_url=None,
                source_type="video",
                title="data video",
                tags=tags,
                max_duplicate_sim=max_duplicate_sim,
                max_dhash_distance=max_dhash_distance,
            )
            return [record]
        temp_ken = work_dir / "data_image_normalized.mp4"
        image_to_ken_burns(
            decoded_path,
            temp_ken,
            duration_sec=2.0,
            min_width=320,
            encoder=self.settings.video_encoder,
        )
        tags = _merged_tags(["tipo:kenburns", "uso:fullscreen"], extra_tags)
        record = self._register_file(
            temp_file=temp_ken,
            stem_hint="data_image",
            source_url=None,
            source_type="image",
            title="data image",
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
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
        *,
        _precaptured: WebCaptureResult | Exception | None = None,
    ) -> list[AssetRecord]:
        _validate_max_duplicate_sim(max_duplicate_sim)
        _validate_max_dhash_distance(max_dhash_distance)
        if int(clips_per_video) < 1:
            raise ValueError("clips_per_video deve ser >= 1")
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
                    site_config=site_config,
                    web_session=web_session,
                    _precaptured=_precaptured,
                )
            if kind == "image":
                return self._ingest_image_url(
                    url,
                    work_dir,
                    list(extra_tags),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                )
            if kind in ("data_video", "data_image"):
                return self._ingest_data_uri(
                    url,
                    work_dir,
                    list(extra_tags),
                    max_duplicate_sim=max_duplicate_sim,
                    max_dhash_distance=max_dhash_distance,
                    fit_mode=fit_mode,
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
                slice_long_videos=bool(slice_long_videos),
                long_video_threshold_sec=float(long_video_threshold_sec),
                clips_per_video=int(clips_per_video),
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
        site_config: SiteRenderConfig | None = None,
        web_session: WebSessionConfig | None = None,
        slice_long_videos: bool = False,
        long_video_threshold_sec: float = 20.0,
        clips_per_video: int = 5,
    ) -> BatchIngestReport:
        report = BatchIngestReport()
        url_list = [str(url) for url in urls]
        resolved_site_config = self._resolved_site_config(site_config)
        resolved_session = self._resolved_web_session(web_session)
        precapture_dir = self._work_dir()
        try:
            precaptured = self.pre_capture_websites(
                url_list,
                precapture_dir,
                site_config=resolved_site_config,
                web_session=resolved_session,
            )
            for url in url_list:
                try:
                    precaptured_for_url: WebCaptureResult | Exception | None = None
                    try:
                        if classify_url(url) == "website":
                            precaptured_for_url = precaptured.get(url)
                    except ValueError:
                        precaptured_for_url = None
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
                        site_config=resolved_site_config,
                        web_session=resolved_session,
                        slice_long_videos=bool(slice_long_videos),
                        long_video_threshold_sec=float(long_video_threshold_sec),
                        clips_per_video=int(clips_per_video),
                        _precaptured=precaptured_for_url,
                    )
                    report.created.extend(records)
                except Exception as exc:
                    report.errors.append(
                        (str(url), type(exc).__name__, str(exc))
                    )
        finally:
            self._cleanup_dir(precapture_dir)
        return report


__all__ = [
    "BatchIngestReport",
    "IngestPipeline",
    "UrlKind",
    "classify_url",
]
