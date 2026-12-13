"""API local FastAPI: assets, busca, ingestão, mídia e UI de aprovação."""

from __future__ import annotations

import asyncio
import contextlib
import mimetypes
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    AssetStatus,
    DuplicateAssetError,
    normalize_tag,
)
from broll_factory.doctor import DoctorReport, run_doctor
from broll_factory.pipeline.ingest import BatchIngestReport, IngestPipeline
from broll_factory.pipeline.matcher import (
    MatchPlan,
    ScriptCue,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    RenderOptions,
    TweetCardPayload,
    render_headline_card,
    render_preview_png,
    render_tweet_card,
)
from broll_factory.search.embedder import (
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
)

_STATIC_INDEX = Path(__file__).parent / "static" / "index.html"
_TWEET_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "tweet_card.html"
)


class TagsUpdate(BaseModel):
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    min_score: float | None = None
    limit: int = 10


class MatchScriptRequest(BaseModel):
    srt_content: str | None = None
    cues: list[ScriptCue] | None = None
    min_window_sec: float = 2.0
    max_window_sec: float = 8.0
    min_score: float | None = None
    allow_intra_video_reuse: bool = False


class ManualTweetRequest(BaseModel):
    payload: TweetCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class ManualHeadlineRequest(BaseModel):
    payload: HeadlineCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class IngestRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    extra_tags: list[str] | None = None
    alpha: bool = False


def _not_found(asset_id: int) -> HTTPException:
    return HTTPException(status_code=404, detail=f"asset não encontrado: {asset_id}")


def _media_type(path: Path) -> str:
    mime, _encoding = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


def create_app(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
) -> FastAPI:
    """Cria a aplicação FastAPI com dependências injetáveis (testável)."""
    resolved_settings = settings if settings is not None else Settings()
    resolved_settings.ensure_dirs()
    resolved_repo = repo if repo is not None else AssetRepository(resolved_settings)
    resolved_embedder = embedder
    if resolved_embedder is None and search_engine is not None:
        resolved_embedder = search_engine.embedder
    if resolved_embedder is None and pipeline is not None:
        resolved_embedder = pipeline.embedder
    if resolved_embedder is None:
        resolved_embedder = SiglipEmbedder(resolved_settings)
    resolved_engine = (
        search_engine
        if search_engine is not None
        else SemanticSearchEngine(resolved_repo, resolved_embedder)
    )
    resolved_pipeline = (
        pipeline
        if pipeline is not None
        else IngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )

    app = FastAPI(title="broll-factory", version=__version__)
    app.state.settings = resolved_settings
    app.state.repo = resolved_repo
    app.state.search_engine = resolved_engine
    app.state.pipeline = resolved_pipeline
    app.state.embedder = resolved_embedder

    def _get_asset_or_404(asset_id: int) -> AssetRecord:
        record = resolved_repo.get_asset(int(asset_id))
        if record is None:
            raise _not_found(int(asset_id))
        return record

    def _validate_extra_tags(tags: Sequence[str]) -> list[str]:
        try:
            return [normalize_tag(tag) for tag in tags]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _tmp_dir() -> Path:
        tmp_dir = Path(
            resolved_settings.tmp_dir or (resolved_settings.data_dir / "tmp")
        )
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return tmp_dir

    def _register_manual_file(
        temp_file: Path,
        stem_hint: str,
        source_type: str,
        title: str,
        tags: Sequence[str],
    ) -> AssetRecord:
        registrar = IngestPipeline(
            resolved_settings, resolved_repo, resolved_embedder
        )
        return registrar._register_file(
            temp_file=temp_file,
            stem_hint=stem_hint,
            source_url=None,
            source_type=source_type,
            title=title,
            tags=list(tags),
        )

    def _render_manual_tweet(
        body: ManualTweetRequest, validated_tags: list[str]
    ) -> AssetRecord:
        work_dir = Path(tempfile.mkdtemp(prefix="manual-tweet-", dir=str(_tmp_dir())))
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}"
                if body.payload.alpha
                else ".mp4"
            )
            temp_output = work_dir / f"manual-tweet{suffix}"
            render_tweet_card(
                body.payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(body.duration_sec),
                    alpha=bool(body.payload.alpha),
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
            )
            uso_tag = "uso:alpha" if body.payload.alpha else "uso:fullscreen"
            tags = list(dict.fromkeys(["tipo:tweet", uso_tag, *validated_tags]))
            return _register_manual_file(
                temp_output,
                f"manual-tweet_{body.payload.author_handle}",
                "tweet",
                (body.payload.text or "")[:80],
                tags,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _render_manual_headline(
        body: ManualHeadlineRequest, validated_tags: list[str]
    ) -> AssetRecord:
        work_dir = Path(tempfile.mkdtemp(prefix="manual-headline-", dir=str(_tmp_dir())))
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}"
                if body.payload.alpha
                else ".mp4"
            )
            temp_output = work_dir / f"manual-headline{suffix}"
            render_headline_card(
                body.payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(body.duration_sec),
                    alpha=bool(body.payload.alpha),
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
            )
            uso_tag = "uso:alpha" if body.payload.alpha else "uso:fullscreen"
            tags = list(dict.fromkeys(["tipo:headline", uso_tag, *validated_tags]))
            return _register_manual_file(
                temp_output,
                f"manual-headline_{body.payload.source_name}",
                "headline",
                (body.payload.headline or "")[:80],
                tags,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    @app.get("/", include_in_schema=False)
    async def root() -> FileResponse:
        return FileResponse(str(_STATIC_INDEX), media_type="text/html")

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/doctor", response_model=DoctorReport)
    async def doctor() -> DoctorReport:
        return await asyncio.to_thread(run_doctor, resolved_settings)

    @app.get("/api/assets", response_model=list[AssetRecord])
    async def list_assets(
        status: AssetStatus | None = None,
        tags: Annotated[list[str] | None, Query()] = None,
        limit: Annotated[int, Query(ge=0)] = 100,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> list[AssetRecord]:
        try:
            return resolved_repo.list_assets(
                status=status, tags=tags, limit=limit, offset=offset
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/approve", response_model=AssetRecord)
    async def approve_asset(asset_id: int) -> AssetRecord:
        try:
            return resolved_repo.set_status(asset_id, "approved")
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/reject", response_model=AssetRecord)
    async def reject_asset(asset_id: int, delete_file: bool = False) -> AssetRecord:
        record = _get_asset_or_404(asset_id)
        if not delete_file:
            try:
                return resolved_repo.set_status(asset_id, "rejected")
            except AssetNotFoundError as exc:
                raise _not_found(asset_id) from exc
        files = [record.file_path]
        if record.thumb_path is not None:
            files.append(record.thumb_path)
        resolved_repo.delete_asset(asset_id)
        for path in files:
            with contextlib.suppress(OSError):
                Path(path).unlink(missing_ok=True)
        return record.model_copy(update={"status": "rejected"})

    @app.put("/api/assets/{asset_id}/tags", response_model=AssetRecord)
    async def replace_asset_tags(asset_id: int, body: TagsUpdate) -> AssetRecord:
        try:
            return resolved_repo.replace_tags(asset_id, body.tags)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except DuplicateAssetError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/mark-used", response_model=AssetRecord)
    async def mark_asset_used(asset_id: int) -> AssetRecord:
        try:
            return resolved_repo.mark_used(asset_id)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/search", response_model=list[SearchHit])
    async def search_assets(body: SearchRequest) -> list[SearchHit]:
        resolved_min_score = (
            resolved_settings.min_search_score
            if body.min_score is None
            else float(body.min_score)
        )
        try:
            return resolved_engine.search(
                body.query,
                tags=body.tags,
                prefer_tags=body.prefer_tags,
                min_score=resolved_min_score,
                limit=body.limit,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ingest", response_model=BatchIngestReport)
    async def ingest_urls(body: IngestRequest) -> BatchIngestReport:
        extra_tags: Sequence[str] = list(body.extra_tags or [])
        return await asyncio.to_thread(
            resolved_pipeline.ingest_urls_batch,
            list(body.urls),
            extra_tags=extra_tags,
            alpha=bool(body.alpha),
        )

    @app.post("/api/match-script", response_model=MatchPlan)
    async def match_script(body: MatchScriptRequest) -> MatchPlan:
        has_srt = body.srt_content is not None
        has_cues = body.cues is not None
        if has_srt == has_cues:
            raise HTTPException(
                status_code=400,
                detail="informe exatamente um entre srt_content e cues",
            )
        resolved_min_score = (
            resolved_settings.min_search_score
            if body.min_score is None
            else float(body.min_score)
        )

        def _run_match() -> MatchPlan:
            raw_cues = (
                parse_srt(body.srt_content or "")
                if body.srt_content is not None
                else list(body.cues or [])
            )
            windowed = group_cues_into_windows(
                raw_cues,
                min_window_sec=float(body.min_window_sec),
                max_window_sec=float(body.max_window_sec),
            )
            return match_cues(
                windowed,
                resolved_engine,
                min_score=resolved_min_score,
                allow_intra_video_reuse=bool(body.allow_intra_video_reuse),
            )

        try:
            return await asyncio.to_thread(_run_match)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/preview/tweet")
    async def preview_tweet(body: TweetCardPayload) -> Response:
        with tempfile.NamedTemporaryFile(
            prefix="preview-tweet-",
            suffix=".png",
            dir=str(_tmp_dir()),
            delete=False,
        ) as tmp_handle:
            temp_path = Path(tmp_handle.name)
        try:
            await asyncio.to_thread(
                render_preview_png,
                _TWEET_TEMPLATE,
                body.model_dump(mode="json"),
                temp_path,
                alpha=bool(body.alpha),
            )
            content = temp_path.read_bytes()
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            with contextlib.suppress(OSError):
                temp_path.unlink(missing_ok=True)

    @app.post("/api/ingest/manual-tweet", status_code=201, response_model=AssetRecord)
    async def ingest_manual_tweet(body: ManualTweetRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        try:
            return await asyncio.to_thread(
                _render_manual_tweet, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/ingest/headline", status_code=201, response_model=AssetRecord)
    async def ingest_headline(body: ManualHeadlineRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        try:
            return await asyncio.to_thread(
                _render_manual_headline, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/media/{asset_id}", include_in_schema=False)
    async def asset_media(asset_id: int) -> FileResponse:
        record = _get_asset_or_404(asset_id)
        media_path = Path(record.file_path)
        if not media_path.exists():
            raise HTTPException(status_code=404, detail="arquivo de mídia ausente")
        return FileResponse(
            str(media_path),
            media_type=_media_type(media_path),
            filename=media_path.name,
        )

    @app.get("/thumbs/{asset_id}", include_in_schema=False)
    async def asset_thumb(asset_id: int) -> FileResponse:
        record = _get_asset_or_404(asset_id)
        if record.thumb_path is None:
            raise HTTPException(status_code=404, detail="asset sem thumbnail")
        thumb_path = Path(record.thumb_path)
        if not thumb_path.exists():
            raise HTTPException(status_code=404, detail="arquivo de thumbnail ausente")
        return FileResponse(
            str(thumb_path), media_type=_media_type(thumb_path), filename=thumb_path.name
        )

    return app


__all__ = [
    "IngestRequest",
    "ManualHeadlineRequest",
    "ManualTweetRequest",
    "MatchScriptRequest",
    "SearchRequest",
    "TagsUpdate",
    "create_app",
]
