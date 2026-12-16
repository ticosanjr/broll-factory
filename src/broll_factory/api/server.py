"""API local FastAPI: assets, busca, ingestão, mídia e UI de aprovação."""

from __future__ import annotations

import asyncio
import contextlib
import hmac
import json
import mimetypes
import shutil
import tempfile
import threading
from collections.abc import AsyncIterator, Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal, cast
from urllib.parse import parse_qs

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    AssetSortBy,
    AssetStatus,
    CardPresetRecord,
    DuplicateAssetError,
    LibraryStats,
    MediaType,
    OrientationFilter,
    normalize_tag,
)
from broll_factory.doctor import DoctorReport, run_doctor
from broll_factory.extractors.news_meta import (
    NewsMetadata,
    extract_news_metadata_from_url,
)
from broll_factory.extractors.video import (
    DiscoveredVideo,
    VideoExtractionError,
    search_youtube_urls,
)
from broll_factory.logging_utils import (
    ExportFormat,
    LogEntry,
    LogLevel,
    configure_log_store,
    redact_secrets,
)
from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS
from broll_factory.media.ffmpeg import (
    WEB_NATIVE_VIDEO_SUFFIXES,
    FitMode,
    KenBurnsMotion,
    VideoLookEffect,
    VideoTransitionEffect,
    build_web_preview_mp4,
    compose_video_over_wallpaper,
    image_to_ken_burns,
    normalize_video,
)
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    UrlGroupingPlan,
    group_urls_for_ingest,
)
from broll_factory.pipeline.jobs import JobManager, JobRecord
from broll_factory.pipeline.maintenance import (
    GcReport,
    backfill_dhashes,
    backup_database,
    garbage_collect,
    reindex_embeddings,
)
from broll_factory.pipeline.matcher import (
    MatchPlan,
    ScriptCue,
    attach_music_tracks,
    attach_sfx_suggestions,
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.pipeline.music import MusicIngestPipeline
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.cards import (
    CARD_REGISTRY,
    CardKind,
    get_card_catalog,
    render_card,
)
from broll_factory.render.cards import preview_card_png as preview_card_png_unified
from broll_factory.render.renderer import (
    HeadlineCardPayload,
    QuoteCardPayload,
    RenderOptions,
    SiteRenderConfig,
    TweetCardPayload,
    render_headline_card,
    render_preview_png,
    render_quote_card,
    render_tweet_card,
)
from broll_factory.render.styles_config import (
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardStyleConfig,
)
from broll_factory.render.wallpapers import (
    WALLPAPER_PRESETS,
    WallpaperConfig,
    delete_wallpaper_image,
    list_saved_wallpapers,
    render_wallpaper_png,
    save_wallpaper_image,
)
from broll_factory.search.embedder import (
    BatchSearchItemResult,
    BatchSearchQuery,
    BatchSearchResponse,
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
    search_music_lexical,
    search_sfx_lexical,
)

_FIT_MODE_FORM: Any = Form(default="auto")
_MOTION_FORM: Any = Form(default="zoom_in")
_LOOK_FORM: Any = Form(default="none")
_TRANSITION_FORM: Any = Form(default="none")
_STATIC_INDEX = Path(__file__).parent / "static" / "index.html"
_STATIC_DIR = Path(__file__).parent / "static"
_TWEET_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "tweet_card.html"
)
_HEADLINE_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "headline_card.html"
)
_QUOTE_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "render" / "templates" / "quote_card.html"
)


class TagsUpdate(BaseModel):
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    min_score: float | None = None
    limit: int = 10
    exclude_ids: list[int] | None = None
    orientation: OrientationFilter = "any"
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class SearchBatchRequest(BaseModel):
    queries: list[BatchSearchQuery | str] = Field(default_factory=list)
    exclude_ids: list[int] = Field(default_factory=list)
    deduplicate_across_batch: bool = True
    default_media_type: MediaType = "video"
    default_orientation: OrientationFilter = "any"
    default_limit: int = 2
    default_min_score: float | None = None


class MatchScriptRequest(BaseModel):
    srt_content: str | None = None
    cues: list[ScriptCue] | None = None
    min_window_sec: float = 2.0
    max_window_sec: float = 8.0
    min_score: float | None = None
    allow_intra_video_reuse: bool = False
    include_sfx: bool = True
    include_music: bool = False
    music_query: str = ""
    music_prefer_tags: list[str] | None = None


class SfxSearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    limit: int = 10
    min_score: float = 0.0
    exclude_ids: list[int] | None = None
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class SfxFolderRequest(BaseModel):
    folder_path: str
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False
    recursive: bool = True


class SfxUrlRequest(BaseModel):
    url: str
    start_sec: float | None = None
    end_sec: float | None = None
    title: str | None = None
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False


class ExportFcpxmlRequest(BaseModel):
    plan: MatchPlan
    project_name: str = "broll_plan"
    fps: int = 30


class JobsIngestRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    extra_tags: list[str] = Field(default_factory=list)
    alpha: bool = False
    include_ken_burns: bool = False
    fit_mode: FitMode = "auto"
    site_config: SiteRenderConfig | None = None
    slice_long_videos: bool = False
    clips_per_video: int = Field(default=5, ge=1, le=40)
    look_effect: VideoLookEffect = "none"
    transition_effect: VideoTransitionEffect = "none"


class JobSliceRequest(BaseModel):
    url_or_path: str
    entity_slug: str
    max_clips: int = 30
    auto_approve: bool = False
    fit_mode: FitMode = "auto"


class BatchStatusRequest(BaseModel):
    asset_ids: list[int] = Field(default_factory=list)
    status: Literal["approved", "rejected"]
    delete_files: bool = False


class BatchStatusResult(BaseModel):
    updated: list[int] = Field(default_factory=list)
    missing: list[int] = Field(default_factory=list)


class AssetMetadataUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    bpm: float | None = None
    musical_key: str | None = None
    peak_offset_sec: float | None = None
    creator: str | None = None
    license: str | None = None
    license_version: str | None = None
    attribution_required: bool | None = None


class BatchTagsRequest(BaseModel):
    asset_ids: list[int] = Field(default_factory=list)
    add_tags: list[str] = Field(default_factory=list)
    remove_tags: list[str] = Field(default_factory=list)


class BatchTagsResult(BaseModel):
    updated: list[int] = Field(default_factory=list)
    missing: list[int] = Field(default_factory=list)


class StatsResponse(LibraryStats):
    disk_usage_mb: dict[str, float] = Field(default_factory=dict)


class MusicSearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    prefer_tags: list[str] | None = None
    min_bpm: float | None = None
    max_bpm: float | None = None
    limit: int = 10
    min_score: float = 0.0
    exclude_ids: list[int] | None = None
    min_duration_sec: float | None = None
    max_duration_sec: float | None = None


class MusicFolderRequest(BaseModel):
    folder_path: str
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False
    recursive: bool = True


class MusicUrlRequest(BaseModel):
    url: str
    start_sec: float | None = None
    end_sec: float | None = None
    title: str | None = None
    description: str = ""
    bpm: float | None = None
    musical_key: str = ""
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False


class ManualTweetRequest(BaseModel):
    payload: TweetCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class ManualHeadlineRequest(BaseModel):
    payload: HeadlineCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class ManualQuoteRequest(BaseModel):
    payload: QuoteCardPayload
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0


class CardPreviewRequest(BaseModel):
    kind: str
    payload: dict[str, object]
    sample_t: float = 0.5
    style_preset: str | None = None
    aspect_preset: AspectPreset = "landscape_16_9"
    alpha: bool | None = None


class CardGenerateRequest(BaseModel):
    kind: str
    payload: dict[str, object]
    extra_tags: list[str] = Field(default_factory=list)
    duration_sec: float = 5.0
    fps: int = 30
    style_preset: str | None = None
    aspect_preset: AspectPreset = "landscape_16_9"
    auto_approve: bool = False


class CardPresetCreateRequest(BaseModel):
    name: str
    style: CardStyleConfig


class ApplyWallpaperRequest(BaseModel):
    wallpaper: WallpaperConfig
    extra_tags: list[str] = Field(default_factory=list)
    auto_approve: bool = False


class ExtractNewsMetaRequest(BaseModel):
    url: str


class AssetStatusUpdate(BaseModel):
    status: AssetStatus


class MaintenanceReindexRequest(BaseModel):
    force: bool = False


class MaintenanceGcRequest(BaseModel):
    dry_run: bool = True


class IngestRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    extra_tags: list[str] | None = None
    alpha: bool = False
    site_config: SiteRenderConfig | None = None
    slice_long_videos: bool = False
    clips_per_video: int = Field(default=5, ge=1, le=40)
    look_effect: VideoLookEffect = "none"
    transition_effect: VideoTransitionEffect = "none"


class PreviewUrlsRequest(BaseModel):
    urls: list[str] = Field(default_factory=list)
    site_config: SiteRenderConfig | None = None


def _not_found(asset_id: int) -> HTTPException:
    return HTTPException(status_code=404, detail=f"asset não encontrado: {asset_id}")


def _media_type(path: Path) -> str:
    mime, _encoding = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


_PREVIEW_LOCKS_GUARD = threading.Lock()
_PREVIEW_LOCKS: dict[int, threading.Lock] = {}


def _preview_lock_for(asset_id: int) -> threading.Lock:
    with _PREVIEW_LOCKS_GUARD:
        lock = _PREVIEW_LOCKS.get(int(asset_id))
        if lock is None:
            lock = threading.Lock()
            _PREVIEW_LOCKS[int(asset_id)] = lock
        return lock


def _preview_proxy_path(settings: Settings, asset: AssetRecord) -> Path:
    thumb_dir = Path(settings.thumb_dir or (settings.data_dir / "thumbs"))
    return thumb_dir / f"preview_v2_{asset.id}_{asset.sha256[:12]}.mp4"


def _ensure_preview_proxy(
    settings: Settings, asset: AssetRecord, media_path: Path
) -> Path:
    proxy_path = _preview_proxy_path(settings, asset)
    if proxy_path.exists():
        return proxy_path
    with _preview_lock_for(int(asset.id)):
        if proxy_path.exists():
            return proxy_path
        proxy_path.parent.mkdir(parents=True, exist_ok=True)
        build_web_preview_mp4(
            media_path,
            proxy_path,
            has_alpha=bool(asset.has_alpha),
        )
    return proxy_path


class _TokenAuthMiddleware:
    """ASGI middleware: token opcional via Bearer, X-API-Key ou ?token=."""

    def __init__(self, app: Any, token: str) -> None:
        self.app = app
        self.token = token
        self.public_paths = {"/", "/api/health", "/docs", "/openapi.json"}

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = str(scope.get("path", ""))
        method = str(scope.get("method", "GET")).upper()
        if path in self.public_paths or path.startswith("/static/") or method == "OPTIONS":
            await self.app(scope, receive, send)
            return
        headers: dict[str, str] = {}
        for key, value in scope.get("headers", []):
            headers[bytes(key).decode("latin-1").lower()] = bytes(value).decode(
                "latin-1"
            )
        provided: str | None = None
        authorization = headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            provided = authorization[7:].strip()
        if provided is None:
            provided = headers.get("x-api-key")
        if provided is None:
            query_params = parse_qs(
                bytes(scope.get("query_string", b"")).decode("latin-1")
            )
            token_values = query_params.get("token")
            provided = token_values[0] if token_values else None
        if provided is None or not hmac.compare_digest(provided, self.token):
            response = JSONResponse(
                {"detail": "token inválido ou ausente"}, status_code=401
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


def _directory_size_mb(directory: Path) -> float:
    if not directory.exists() or not directory.is_dir():
        return 0.0
    total = sum(
        entry.stat().st_size
        for entry in directory.rglob("*")
        if entry.is_file()
    )
    return round(total / 1_000_000.0, 3)


def create_app(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
    sfx_pipeline: SfxIngestPipeline | None = None,
    job_manager: JobManager | None = None,
    music_pipeline: MusicIngestPipeline | None = None,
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
    if sfx_pipeline is not None:
        resolved_sfx_pipeline = sfx_pipeline
    else:
        sfx_embedder: Embedder | None = None
        if search_engine is not None:
            sfx_embedder = search_engine.embedder
        elif embedder is not None:
            sfx_embedder = embedder
        resolved_sfx_pipeline = SfxIngestPipeline(
            resolved_settings, resolved_repo, sfx_embedder
        )

    resolved_job_manager = (
        job_manager
        if job_manager is not None
        else JobManager(resolved_pipeline, resolved_sfx_pipeline)
    )
    resolved_log_store = configure_log_store(resolved_settings)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            resolved_job_manager.shutdown(wait=False)
            resolved_log_store.close()

    app = FastAPI(title="broll-factory", version=__version__, lifespan=lifespan)
    app.state.settings = resolved_settings
    app.state.repo = resolved_repo
    app.state.search_engine = resolved_engine
    app.state.pipeline = resolved_pipeline
    app.state.embedder = resolved_embedder
    app.state.sfx_pipeline = resolved_sfx_pipeline
    app.state.job_manager = resolved_job_manager
    app.state.log_store = resolved_log_store
    if music_pipeline is not None:
        resolved_music_pipeline = music_pipeline
    else:
        music_embedder: Embedder | None = (
            search_engine.embedder if search_engine is not None else None
        )
        resolved_music_pipeline = MusicIngestPipeline(
            resolved_settings, resolved_repo, music_embedder
        )
    app.state.music_pipeline = resolved_music_pipeline

    cors_origins = resolved_settings.parsed_cors_origins()
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    if resolved_settings.api_token:
        app.add_middleware(_TokenAuthMiddleware, token=resolved_settings.api_token)
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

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

    def _wallpapers_dir() -> Path:
        directory = Path(
            resolved_settings.wallpapers_dir
            or (resolved_settings.data_dir / "wallpapers")
        )
        directory.mkdir(parents=True, exist_ok=True)
        return directory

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

    def _render_preview_bytes(
        template_path: Path,
        payload_dict: dict[str, object],
        alpha: bool,
        tmp_dir: Path,
    ) -> bytes:
        """Renderiza preview PNG em temporário (limpo em ``finally``) e lê os bytes."""
        with tempfile.NamedTemporaryFile(
            prefix="preview-",
            suffix=".png",
            dir=str(tmp_dir),
            delete=False,
        ) as tmp_handle:
            temp_path = Path(tmp_handle.name)
        try:
            render_preview_png(
                template_path, payload_dict, temp_path, alpha=bool(alpha)
            )
            return temp_path.read_bytes()
        finally:
            with contextlib.suppress(OSError):
                temp_path.unlink(missing_ok=True)

    def _register_rendered_card(
        *,
        render_fn: Callable[..., Any],
        payload: Any,
        duration_sec: float,
        alpha: bool,
        file_stem: str,
        stem_hint: str,
        source_type: str,
        title: str,
        tipo_tag: str,
        validated_tags: list[str],
    ) -> AssetRecord:
        """Renderiza um card manual e o registra (thumbnail/dhash/embedding inclusos)."""
        work_dir = Path(
            tempfile.mkdtemp(prefix=f"{file_stem}-", dir=str(_tmp_dir()))
        )
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}" if alpha else ".mp4"
            )
            temp_output = work_dir / f"{file_stem}{suffix}"
            render_fn(
                payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(duration_sec),
                    alpha=bool(alpha),
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
            )
            uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
            tags = list(dict.fromkeys([tipo_tag, uso_tag, *validated_tags]))
            return _register_manual_file(
                temp_output,
                stem_hint,
                source_type,
                title,
                tags,
            )
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _render_manual_tweet(
        body: ManualTweetRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_tweet_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-tweet",
            stem_hint=f"manual-tweet_{body.payload.author_handle}",
            source_type="tweet",
            title=(body.payload.text or "")[:80],
            tipo_tag="tipo:tweet",
            validated_tags=validated_tags,
        )

    def _render_manual_headline(
        body: ManualHeadlineRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_headline_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-headline",
            stem_hint=f"manual-headline_{body.payload.source_name}",
            source_type="headline",
            title=(body.payload.headline or "")[:80],
            tipo_tag="tipo:headline",
            validated_tags=validated_tags,
        )

    def _render_manual_quote(
        body: ManualQuoteRequest, validated_tags: list[str]
    ) -> AssetRecord:
        return _register_rendered_card(
            render_fn=render_quote_card,
            payload=body.payload,
            duration_sec=float(body.duration_sec),
            alpha=bool(body.payload.alpha),
            file_stem="manual-quote",
            stem_hint=f"manual-quote_{body.payload.author}",
            source_type="quote",
            title=(body.payload.quote or "")[:80],
            tipo_tag="tipo:quote",
            validated_tags=validated_tags,
        )

    @app.get("/", include_in_schema=False)
    async def root() -> FileResponse:
        return FileResponse(str(_STATIC_INDEX), media_type="text/html")

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/api/doctor", response_model=DoctorReport)
    async def doctor() -> DoctorReport:
        return await asyncio.to_thread(run_doctor, resolved_settings)

    @app.get("/api/mcp-config")
    async def mcp_config() -> dict[str, object]:
        project_dir = Path.cwd().resolve()
        return {
            "mcpServers": {
                "broll-factory": {
                    "command": str(project_dir / "broll-factory.bat"),
                    "args": ["mcp"],
                    "cwd": str(project_dir),
                }
            }
        }

    @app.post("/api/maintenance/reindex")
    async def maintenance_reindex(
        body: MaintenanceReindexRequest | None = None,
    ) -> dict[str, object]:
        force = bool(body.force) if body is not None else False

        def _run_reindex() -> dict[str, object]:
            dhash_report = backfill_dhashes(resolved_repo)
            engine_obj: Any = resolved_engine
            if engine_obj is None:
                return {
                    "dhashes_updated": int(dhash_report.updated),
                    "indexed": 0,
                    "skipped": 0,
                    "errors": [list(error) for error in dhash_report.errors],
                    "embeddings_skipped_reason": "search_engine não configurado",
                }
            report = reindex_embeddings(
                resolved_repo,
                resolved_engine,
                force=force,
                run_backfill=False,
            )
            return {
                "dhashes_updated": int(dhash_report.updated),
                "indexed": int(report.indexed),
                "skipped": int(report.skipped),
                "errors": [
                    list(error)
                    for error in [*dhash_report.errors, *report.errors]
                ],
            }

        try:
            return await asyncio.to_thread(_run_reindex)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/maintenance/gc", response_model=GcReport)
    async def maintenance_gc(
        body: MaintenanceGcRequest | None = None,
    ) -> GcReport:
        dry_run = bool(body.dry_run) if body is not None else True
        try:
            return await asyncio.to_thread(
                garbage_collect, resolved_settings, resolved_repo, dry_run
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/maintenance/backup")
    async def maintenance_backup() -> dict[str, object]:
        db_path = resolved_settings.db_path
        if db_path is None or not Path(db_path).exists():
            raise HTTPException(status_code=404, detail="banco de dados não encontrado")
        timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        dest = resolved_settings.data_dir / "backups" / f"broll-{timestamp}.db"
        try:
            backup_path = await asyncio.to_thread(
                backup_database, Path(db_path), dest
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        return {
            "backup_path": str(backup_path),
            "size_bytes": int(Path(backup_path).stat().st_size),
        }

    @app.get("/api/assets", response_model=list[AssetRecord])
    async def list_assets(
        response: Response,
        status: AssetStatus | None = None,
        tags: Annotated[list[str] | None, Query()] = None,
        limit: Annotated[int, Query(ge=0)] = 100,
        offset: Annotated[int, Query(ge=0)] = 0,
        media_type: MediaType | None = None,
        q: str | None = None,
        sort_by: AssetSortBy = "newest",
        min_bpm: float | None = None,
        max_bpm: float | None = None,
        orientation: OrientationFilter = "any",
        min_duration_sec: float | None = None,
        max_duration_sec: float | None = None,
    ) -> list[AssetRecord]:
        normalized_tags: list[str] = []
        for tag_item in tags or []:
            for part in str(tag_item).split(","):
                cleaned = part.strip()
                if cleaned:
                    normalized_tags.append(cleaned)
        effective_tags: list[str] | None = normalized_tags or None
        try:
            total = resolved_repo.count_assets(
                status=status,
                media_type=media_type,
                tags=effective_tags,
                search_text=q,
                orientation=orientation,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
            assets = resolved_repo.list_assets(
                status=status,
                tags=effective_tags,
                limit=limit,
                offset=offset,
                media_type=media_type,
                search_text=q,
                sort_by=sort_by,
                min_bpm=min_bpm,
                max_bpm=max_bpm,
                orientation=orientation,
                min_duration_sec=min_duration_sec,
                max_duration_sec=max_duration_sec,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        response.headers["X-Total-Count"] = str(total)
        return assets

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
        files.append(_preview_proxy_path(resolved_settings, record))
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

    @app.post(
        "/api/assets/{asset_id}/apply-wallpaper",
        status_code=201,
        response_model=AssetRecord,
    )
    async def apply_wallpaper_to_asset(
        asset_id: int, body: ApplyWallpaperRequest
    ) -> AssetRecord:
        record = _get_asset_or_404(asset_id)
        if record.media_type != "video":
            raise HTTPException(
                status_code=400,
                detail="apply-wallpaper exige um asset de vídeo",
            )
        if not record.has_alpha:
            raise HTTPException(
                status_code=400,
                detail=(
                    "asset sem transparência (has_alpha=False); "
                    "use um master alpha (.mov/.webm)"
                ),
            )
        if body.wallpaper.mode == "transparent":
            raise HTTPException(
                status_code=400,
                detail="wallpaper transparente não gera versão opaca MP4",
            )
        validated_tags = _validate_extra_tags(body.extra_tags)
        source_path = Path(record.file_path)

        def _apply_job() -> AssetRecord:
            if not source_path.exists():
                raise FileNotFoundError(
                    f"arquivo de mídia ausente: {source_path}"
                )
            work_dir = Path(
                tempfile.mkdtemp(
                    prefix="apply-wallpaper-", dir=str(_tmp_dir())
                )
            )
            try:
                wallpaper_png = work_dir / "wallpaper.png"
                render_wallpaper_png(
                    body.wallpaper,
                    wallpaper_png,
                    width=max(1, int(record.width)),
                    height=max(1, int(record.height)),
                    wallpapers_dir=_wallpapers_dir(),
                )
                composed_path = work_dir / f"wallpaper-{record.id}.mp4"
                compose_video_over_wallpaper(
                    source_path,
                    wallpaper_png,
                    composed_path,
                    encoder=resolved_settings.video_encoder,
                )
                base_tags = [
                    tag for tag in record.tags if tag != "uso:alpha"
                ]
                tags = list(
                    dict.fromkeys(
                        [
                            *base_tags,
                            "uso:fullscreen",
                            *validated_tags,
                        ]
                    )
                )
                new_record = _register_manual_file(
                    composed_path,
                    f"wallpaper_{record.id}",
                    record.source_type,
                    record.title or "wallpaper",
                    tags,
                )
                if body.auto_approve and new_record.status != "approved":
                    new_record = resolved_repo.set_status(
                        new_record.id, "approved"
                    )
                return new_record
            finally:
                shutil.rmtree(work_dir, ignore_errors=True)

        try:
            return await asyncio.to_thread(_apply_job)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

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
                exclude_ids=body.exclude_ids,
                orientation=body.orientation,
                min_duration_sec=body.min_duration_sec,
                max_duration_sec=body.max_duration_sec,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/search/batch", response_model=BatchSearchResponse)
    async def search_batch(body: SearchBatchRequest) -> BatchSearchResponse:
        if not body.queries:
            raise HTTPException(status_code=400, detail="queries não pode ser vazia")
        if len(body.queries) > 200:
            raise HTTPException(
                status_code=400, detail="queries excede o máximo de 200 itens"
            )
        converted: list[BatchSearchQuery] = []
        for raw_item in body.queries:
            item = (
                raw_item
                if isinstance(raw_item, BatchSearchQuery)
                else BatchSearchQuery(
                    query=str(raw_item),
                    media_type=body.default_media_type,
                    orientation=body.default_orientation,
                    limit=int(body.default_limit),
                )
            )
            if item.min_score is None:
                if body.default_min_score is not None:
                    filled_min_score = float(body.default_min_score)
                elif item.media_type == "video":
                    filled_min_score = float(resolved_settings.min_search_score)
                else:
                    filled_min_score = 0.0
                item = item.model_copy(update={"min_score": filled_min_score})
            converted.append(item)
        try:
            search_batch_fn = getattr(resolved_engine, "search_batch", None)
            if callable(search_batch_fn):
                batch_result = search_batch_fn(
                    converted,
                    exclude_ids=list(body.exclude_ids),
                    deduplicate_across_batch=bool(body.deduplicate_across_batch),
                    default_min_score=0.0,
                )
                return cast(BatchSearchResponse, batch_result)
            if any(item.media_type == "video" for item in converted):
                raise HTTPException(
                    status_code=400,
                    detail="search_batch indisponível para media_type video neste engine",
                )
            initial_excluded: set[int] = {int(item) for item in body.exclude_ids}
            claimed: set[int] = set(initial_excluded)
            newly_claimed: list[int] = []
            fallback_results: list[BatchSearchItemResult] = []
            for item in converted:
                effective_exclude: set[int] = (
                    set(claimed)
                    if body.deduplicate_across_batch
                    else set(initial_excluded)
                )
                if item.media_type == "sfx":
                    hits = search_sfx_lexical(
                        resolved_repo,
                        item.query,
                        tags=item.tags,
                        prefer_tags=item.prefer_tags,
                        limit=int(item.limit),
                        status="approved",
                        exclude_ids=sorted(effective_exclude),
                        min_duration_sec=item.min_duration_sec,
                        max_duration_sec=item.max_duration_sec,
                    )
                else:
                    hits = search_music_lexical(
                        resolved_repo,
                        item.query,
                        tags=item.tags,
                        prefer_tags=item.prefer_tags,
                        min_bpm=item.min_bpm,
                        max_bpm=item.max_bpm,
                        limit=int(item.limit),
                        status="approved",
                        exclude_ids=sorted(effective_exclude),
                        min_duration_sec=item.min_duration_sec,
                        max_duration_sec=item.max_duration_sec,
                    )
                fallback_results.append(
                    BatchSearchItemResult(
                        query=str(item.query),
                        media_type=item.media_type,
                        hits=list(hits),
                        count=len(list(hits)),
                    )
                )
                if body.deduplicate_across_batch:
                    for hit in hits:
                        if int(hit.asset_id) not in claimed:
                            claimed.add(int(hit.asset_id))
                            newly_claimed.append(int(hit.asset_id))
            return BatchSearchResponse(
                results=fallback_results,
                query_count=len(fallback_results),
                claimed_ids=newly_claimed,
            )
        except HTTPException:
            raise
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
            site_config=body.site_config,
            slice_long_videos=bool(body.slice_long_videos),
            clips_per_video=int(body.clips_per_video),
            look_effect=body.look_effect,
            transition_effect=body.transition_effect,
        )

    @app.post("/api/jobs/ingest", status_code=202, response_model=JobRecord)
    async def submit_ingest_job(body: JobsIngestRequest) -> JobRecord:
        try:
            return resolved_job_manager.submit_ingest_urls(
                list(body.urls),
                extra_tags=list(body.extra_tags),
                alpha=bool(body.alpha),
                include_ken_burns=bool(body.include_ken_burns),
                fit_mode=body.fit_mode,
                site_config=body.site_config,
                slice_long_videos=bool(body.slice_long_videos),
                clips_per_video=int(body.clips_per_video),
                look_effect=body.look_effect,
                transition_effect=body.transition_effect,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ingest/preview-urls", response_model=UrlGroupingPlan)
    async def preview_ingest_urls(body: PreviewUrlsRequest) -> UrlGroupingPlan:
        if not body.urls:
            raise HTTPException(status_code=400, detail="urls não pode ser vazia")
        return group_urls_for_ingest(
            list(body.urls),
            repo=resolved_repo,
            site_config=body.site_config,
        )

    @app.get("/api/web/session-status")
    async def web_session_status() -> dict[str, object]:
        storage_path = resolved_settings.web_storage_state_path
        user_data_dir = resolved_settings.web_user_data_dir
        return {
            "browser_channel": resolved_settings.web_browser_channel,
            "cdp_configured": bool(resolved_settings.web_cdp_url),
            "user_data_dir_exists": bool(
                user_data_dir is not None and Path(user_data_dir).exists()
            ),
            "storage_state_exists": bool(
                storage_path is not None and Path(storage_path).exists()
            ),
            "headless": bool(resolved_settings.web_headless),
            "default_locale": resolved_settings.web_default_locale,
            "site_default_duration_sec": float(
                resolved_settings.site_default_duration_sec
            ),
            "hint": (
                "Sem sessão salva, sites com login/Cloudflare podem bloquear; "
                "rode 'broll-factory web-login <url>' ou configure "
                "WEB_CDP_URL/WEB_USER_DATA_DIR/WEB_STORAGE_STATE_PATH no .env."
            ),
        }

    @app.post("/api/jobs/slice-entity", status_code=202, response_model=JobRecord)
    async def submit_slice_job(body: JobSliceRequest) -> JobRecord:
        try:
            return resolved_job_manager.submit_slice_entity(
                body.url_or_path,
                body.entity_slug,
                max_clips=int(body.max_clips),
                auto_approve=bool(body.auto_approve),
                fit_mode=body.fit_mode,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/jobs", response_model=list[JobRecord])
    async def list_jobs(limit: int = 20) -> list[JobRecord]:
        try:
            return resolved_job_manager.list_jobs(limit=int(limit))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/jobs/{job_id}", response_model=JobRecord)
    async def get_job(job_id: str) -> JobRecord:
        record = resolved_job_manager.get_job(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"job não encontrado: {job_id}")
        return record

    @app.post("/api/jobs/{job_id}/cancel", response_model=JobRecord)
    async def cancel_job(job_id: str) -> JobRecord:
        record = resolved_job_manager.cancel_job(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"job não encontrado: {job_id}")
        return record

    @app.get("/api/logs", response_model=list[LogEntry])
    async def list_logs(
        level: str | None = Query(default=None),
        job_id: str | None = Query(default=None),
        q: str | None = Query(default=None),
        limit: int = Query(default=200, ge=1, le=2000),
    ) -> list[LogEntry]:
        normalized_level: LogLevel | None = None
        if level is not None and str(level).strip():
            candidate = str(level).strip().upper()
            if candidate not in ("DEBUG", "INFO", "WARNING", "ERROR"):
                raise HTTPException(status_code=400, detail=f"level inválido: {level}")
            normalized_level = cast(LogLevel, candidate)
        return resolved_log_store.query(
            level=normalized_level,
            job_id=job_id,
            q=q,
            limit=int(limit),
        )

    @app.get("/api/logs/export")
    async def export_logs(
        format: str = Query(default="zip"),
        job_id: str | None = Query(default=None),
        level: str | None = Query(default=None),
        include_doctor: bool = Query(default=True),
    ) -> Response:
        normalized_format = str(format).strip().lower()
        if normalized_format not in ("jsonl", "txt", "zip"):
            raise HTTPException(
                status_code=400, detail=f"formato não suportado: {format}"
            )
        normalized_level: LogLevel | None = None
        if level is not None and str(level).strip():
            candidate_level = str(level).strip().upper()
            if candidate_level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
                raise HTTPException(status_code=400, detail=f"level inválido: {level}")
            normalized_level = cast(LogLevel, candidate_level)
        extra_files: dict[str, bytes] = {}
        if normalized_format == "zip":
            stats_dump = redact_secrets(
                resolved_repo.get_stats().model_dump(mode="json")
            )
            extra_files["stats.json"] = json.dumps(
                stats_dump, ensure_ascii=False
            ).encode("utf-8")
            jobs_dump = redact_secrets(
                {
                    "jobs": [
                        job.model_dump(mode="json")
                        for job in resolved_job_manager.list_jobs(limit=50)
                    ]
                }
            )
            extra_files["jobs.json"] = json.dumps(
                jobs_dump, ensure_ascii=False
            ).encode("utf-8")
            if include_doctor:
                doctor_report = await asyncio.to_thread(
                    run_doctor, resolved_settings
                )
                doctor_dump = redact_secrets(
                    doctor_report.model_dump(mode="json")
                )
                extra_files["doctor.json"] = json.dumps(
                    doctor_dump, ensure_ascii=False
                ).encode("utf-8")
        payload, media_type, filename = resolved_log_store.export_bytes(
            cast(ExportFormat, normalized_format),
            job_id=job_id,
            level=normalized_level,
            extra_files=extra_files,
        )
        return Response(
            content=payload,
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            },
        )

    @app.delete("/api/logs")
    async def clear_logs() -> dict[str, int]:
        cleared = resolved_log_store.clear()
        return {"cleared": int(cleared)}

    @app.post("/api/assets/batch-status", response_model=BatchStatusResult)
    async def batch_status(body: BatchStatusRequest) -> BatchStatusResult:
        asset_ids = list(dict.fromkeys(int(item) for item in body.asset_ids))
        if not asset_ids:
            raise HTTPException(status_code=400, detail="asset_ids não pode ser vazio")
        updated: list[int] = []
        missing: list[int] = []
        for asset_id in asset_ids:
            record = resolved_repo.get_asset(asset_id)
            if record is None:
                missing.append(asset_id)
                continue
            if body.status == "rejected" and body.delete_files:
                files = [record.file_path]
                if record.thumb_path is not None:
                    files.append(record.thumb_path)
                files.append(_preview_proxy_path(resolved_settings, record))
                resolved_repo.delete_asset(asset_id)
                for path in files:
                    with contextlib.suppress(OSError):
                        Path(path).unlink(missing_ok=True)
            else:
                resolved_repo.set_status(asset_id, body.status)
            updated.append(asset_id)
        return BatchStatusResult(updated=updated, missing=missing)

    @app.patch("/api/assets/{asset_id}", response_model=AssetRecord)
    async def patch_asset(asset_id: int, body: AssetMetadataUpdate) -> AssetRecord:
        try:
            return resolved_repo.update_metadata(
                asset_id,
                title=body.title,
                description=body.description,
                bpm=body.bpm,
                musical_key=body.musical_key,
                peak_offset_sec=body.peak_offset_sec,
                creator=body.creator,
                license=body.license,
                license_version=body.license_version,
                attribution_required=body.attribution_required,
            )
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/status", response_model=AssetRecord)
    async def set_asset_status(
        asset_id: int, body: AssetStatusUpdate
    ) -> AssetRecord:
        try:
            return resolved_repo.set_status(asset_id, body.status)
        except AssetNotFoundError as exc:
            raise _not_found(asset_id) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/assets/{asset_id}")
    async def delete_asset(asset_id: int, delete_file: bool = True) -> dict[str, object]:
        record = _get_asset_or_404(asset_id)
        files_removed = False
        if delete_file:
            targets = [Path(record.file_path)]
            if record.thumb_path is not None:
                targets.append(Path(record.thumb_path))
            targets.append(_preview_proxy_path(resolved_settings, record))
            for target in targets:
                existed = target.exists()
                with contextlib.suppress(OSError):
                    target.unlink(missing_ok=True)
                if existed:
                    files_removed = True
        resolved_repo.delete_asset(asset_id)
        return {
            "deleted": True,
            "asset_id": int(asset_id),
            "files_removed": bool(files_removed),
        }

    @app.post("/api/assets/batch-tags", response_model=BatchTagsResult)
    async def batch_tags(body: BatchTagsRequest) -> BatchTagsResult:
        if not body.asset_ids:
            raise HTTPException(status_code=400, detail="asset_ids não pode ser vazio")
        if not body.add_tags and not body.remove_tags:
            raise HTTPException(
                status_code=400, detail="informe add_tags e/ou remove_tags"
            )
        try:
            result = resolved_repo.batch_update_tags(
                list(body.asset_ids),
                add_tags=list(body.add_tags),
                remove_tags=list(body.remove_tags),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return BatchTagsResult(
            updated=list(result["updated"]), missing=list(result["missing"])
        )

    @app.get("/api/stats", response_model=StatsResponse)
    async def stats() -> StatsResponse:
        def _build_stats() -> StatsResponse:
            base = resolved_repo.get_stats()
            media_dir = Path(
                resolved_settings.media_dir or (resolved_settings.data_dir / "media")
            )
            sfx_dir = Path(
                resolved_settings.sfx_dir or (resolved_settings.data_dir / "sfx")
            )
            music_dir = Path(
                resolved_settings.music_dir or (resolved_settings.data_dir / "music")
            )
            thumb_dir = Path(
                resolved_settings.thumb_dir or (resolved_settings.data_dir / "thumbs")
            )
            db_size = 0.0
            if resolved_settings.db_path is not None and resolved_settings.db_path.exists():
                db_size = round(resolved_settings.db_path.stat().st_size / 1_000_000.0, 3)
            usage = {
                "media": _directory_size_mb(media_dir),
                "sfx": _directory_size_mb(sfx_dir),
                "music": _directory_size_mb(music_dir),
                "thumbs": _directory_size_mb(thumb_dir),
                "db": db_size,
            }
            usage["total"] = round(sum(usage.values()), 3)
            return StatsResponse(**base.model_dump(), disk_usage_mb=usage)

        return await asyncio.to_thread(_build_stats)

    @app.get("/api/discover", response_model=list[DiscoveredVideo])
    async def discover(
        query: str = "",
        max_results: int = 5,
        min_sec: float = 120.0,
        max_sec: float = 7200.0,
    ) -> list[DiscoveredVideo]:
        if not query.strip() or not (1 <= int(max_results) <= 25):
            raise HTTPException(
                status_code=400,
                detail="query vazia ou max_results fora do intervalo 1..25",
            )
        try:
            return await asyncio.to_thread(
                search_youtube_urls,
                query,
                max_results=int(max_results),
                min_duration_sec=float(min_sec),
                max_duration_sec=float(max_sec),
                cookies_file=resolved_settings.ytdlp_cookies_file,
                js_runtime=resolved_settings.ytdlp_js_runtime,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/music/search", response_model=list[SearchHit])
    async def search_music(body: MusicSearchRequest) -> list[SearchHit]:
        try:
            search_music_fn = getattr(resolved_engine, "search_music", None)
            hits: list[SearchHit]
            if callable(search_music_fn):
                hits = search_music_fn(
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    min_bpm=body.min_bpm,
                    max_bpm=body.max_bpm,
                    limit=body.limit,
                    min_score=float(body.min_score),
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            else:
                hits = search_music_lexical(
                    resolved_repo,
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    min_bpm=body.min_bpm,
                    max_bpm=body.max_bpm,
                    limit=body.limit,
                    status="approved",
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            return hits
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/music/seed", response_model=list[AssetRecord])
    async def seed_music(auto_approve: bool = True) -> list[AssetRecord]:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.seed_starter_pack, bool(auto_approve)
            )
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/music/ingest-folder", response_model=BatchIngestReport)
    async def ingest_music_folder(body: MusicFolderRequest) -> BatchIngestReport:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_folder,
                Path(body.folder_path),
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
                recursive=bool(body.recursive),
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (NotADirectoryError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/music/ingest-url", status_code=201, response_model=AssetRecord)
    async def ingest_music_url(body: MusicUrlRequest) -> AssetRecord:
        try:
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_url,
                body.url,
                start_sec=body.start_sec,
                end_sec=body.end_sec,
                title=body.title,
                description=body.description,
                bpm=body.bpm,
                musical_key=body.musical_key,
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/upload/music", status_code=201, response_model=AssetRecord)
    async def upload_music(
        file: Annotated[UploadFile, File()],
        title: str = Form(default=""),
        description: str = Form(default=""),
        tags: str = Form(default=""),
        bpm: str = Form(default=""),
        musical_key: str = Form(default=""),
        auto_approve: bool = Form(default=False),
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"extensão de áudio não suportada: {suffix or '<sem extensão>'}",
            )
        bpm_text = str(bpm or "").strip()
        resolved_bpm: float | None = None
        if bpm_text:
            try:
                resolved_bpm = float(bpm_text)
            except ValueError:
                raise HTTPException(
                    status_code=400, detail="bpm inválido: informe número ou deixe vazio"
                ) from None
            if not (30.0 <= float(resolved_bpm) <= 300.0):
                raise HTTPException(status_code=400, detail="bpm fora do intervalo [30, 300]")
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        content = await file.read()
        if len(content) > 150 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="arquivo excede 150 MB")
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-music-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                handle.write(content)
                temp_path = Path(handle.name)
            return await asyncio.to_thread(
                resolved_music_pipeline.ingest_file,
                temp_path,
                title=title or None,
                description=description,
                bpm=resolved_bpm,
                musical_key=musical_key,
                extra_tags=validated_tags,
                auto_approve=bool(auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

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
            plan = match_cues(
                windowed,
                resolved_engine,
                min_score=resolved_min_score,
                allow_intra_video_reuse=bool(body.allow_intra_video_reuse),
            )
            if body.include_sfx:
                attach_sfx_suggestions(plan, resolved_repo, resolved_engine)
            if body.include_music:
                attach_music_tracks(
                    plan,
                    resolved_repo,
                    resolved_engine,
                    music_query=body.music_query or "ambient tech background",
                    prefer_tags=body.music_prefer_tags,
                )
            return plan

        try:
            return await asyncio.to_thread(_run_match)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/preview/tweet")
    async def preview_tweet(body: TweetCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _TWEET_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/preview/headline")
    async def preview_headline(body: HeadlineCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _HEADLINE_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/preview/quote")
    async def preview_quote(body: QuoteCardPayload) -> Response:
        try:
            content = await asyncio.to_thread(
                _render_preview_bytes,
                _QUOTE_TEMPLATE,
                body.model_dump(mode="json"),
                bool(body.alpha),
                _tmp_dir(),
            )
            return Response(content=content, media_type="image/png")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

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

    @app.post("/api/ingest/quote", status_code=201, response_model=AssetRecord)
    async def ingest_quote(body: ManualQuoteRequest) -> AssetRecord:
        validated_tags = _validate_extra_tags(body.extra_tags)
        if float(body.duration_sec) <= 0:
            raise HTTPException(status_code=400, detail="duration_sec deve ser > 0")
        try:
            return await asyncio.to_thread(
                _render_manual_quote, body, validated_tags
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    def _resolve_card_preset(name: str) -> CardStyleConfig:
        if name in CARD_STYLE_PRESETS:
            return CARD_STYLE_PRESETS[name]
        for record in resolved_repo.list_card_presets():
            if record.name == name:
                return record.style
        raise HTTPException(
            status_code=400, detail=f"style_preset desconhecido: {name!r}"
        )

    def _card_payload_with_preset(
        payload: dict[str, object], style_preset: str | None
    ) -> dict[str, object]:
        merged = dict(payload)
        if style_preset is not None and merged.get("style") is None:
            merged["style"] = _resolve_card_preset(
                style_preset
            ).model_dump(mode="json")
        return merged

    def _render_card_preview_bytes(
        kind: str,
        payload: dict[str, object],
        sample_t: float,
        aspect_preset: AspectPreset,
        alpha: bool | None,
        wallpapers_dir: Path,
    ) -> bytes:
        with tempfile.NamedTemporaryFile(
            prefix="card-preview-",
            suffix=".png",
            dir=str(_tmp_dir()),
            delete=False,
        ) as tmp_handle:
            temp_path = Path(tmp_handle.name)
        try:
            preview_card_png_unified(
                cast(CardKind, kind),
                payload,
                temp_path,
                sample_t=float(sample_t),
                aspect_preset=aspect_preset,
                alpha=alpha,
                wallpapers_dir=wallpapers_dir,
            )
            return temp_path.read_bytes()
        finally:
            with contextlib.suppress(OSError):
                temp_path.unlink(missing_ok=True)

    def _card_title(payload: dict[str, object], kind: str) -> str:
        for key in ("title", "label", "headline", "quote", "text", "author_name"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()[:80]
        return f"card-{kind}"

    def _card_alpha_effective(
        kind: str, payload: dict[str, object]
    ) -> bool:
        info = CARD_REGISTRY.get(cast(CardKind, kind))
        if info is not None:
            try:
                validated = info.payload_model.model_validate(payload)
            except Exception:
                validated = None
            if validated is not None:
                style = getattr(validated, "style", None)
                alpha = bool(getattr(validated, "alpha", False))
                if isinstance(style, CardStyleConfig):
                    alpha = alpha or bool(style.alpha)
                    if (
                        style.wallpaper is not None
                        and style.wallpaper.mode == "transparent"
                    ):
                        alpha = True
                return alpha
        style_raw = payload.get("style")
        alpha = bool(
            payload.get("alpha")
            or (isinstance(style_raw, dict) and style_raw.get("alpha"))
        )
        if isinstance(style_raw, dict):
            wallpaper_raw = style_raw.get("wallpaper")
            if (
                isinstance(wallpaper_raw, dict)
                and wallpaper_raw.get("mode") == "transparent"
            ):
                alpha = True
        return alpha

    def _generate_card(
        body: CardGenerateRequest, validated_tags: list[str]
    ) -> AssetRecord:
        payload = _card_payload_with_preset(body.payload, body.style_preset)
        alpha_effective = _card_alpha_effective(body.kind, payload)
        work_dir = Path(
            tempfile.mkdtemp(prefix="card-generate-", dir=str(_tmp_dir()))
        )
        try:
            suffix = (
                f".{resolved_settings.default_alpha_format}"
                if alpha_effective
                else ".mp4"
            )
            temp_output = work_dir / f"card-{body.kind}{suffix}"
            render_card(
                cast(CardKind, body.kind),
                payload,
                temp_output,
                RenderOptions(
                    duration_sec=float(body.duration_sec),
                    fps=int(body.fps),
                    alpha=alpha_effective,
                    alpha_format=resolved_settings.default_alpha_format,
                    encoder=resolved_settings.video_encoder,
                ),
                aspect_preset=body.aspect_preset,
                wallpapers_dir=_wallpapers_dir(),
            )
            uso_tag = "uso:alpha" if alpha_effective else "uso:fullscreen"
            tipo_tag = CARD_REGISTRY[cast(CardKind, body.kind)].default_tag
            tags = list(
                dict.fromkeys([tipo_tag, uso_tag, *validated_tags])
            )
            record = _register_manual_file(
                temp_output,
                f"card-{body.kind}",
                body.kind,
                _card_title(payload, body.kind),
                tags,
            )
            if body.auto_approve and record.status != "approved":
                record = resolved_repo.set_status(record.id, "approved")
            return record
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    @app.get("/api/cards/catalog")
    async def cards_catalog() -> dict[str, object]:
        custom = {
            record.name: record.style
            for record in resolved_repo.list_card_presets()
        }
        return get_card_catalog(custom)

    @app.post("/api/cards/preview")
    async def cards_preview(body: CardPreviewRequest) -> Response:
        try:
            payload = _card_payload_with_preset(
                body.payload, body.style_preset
            )
            content = await asyncio.to_thread(
                _render_card_preview_bytes,
                body.kind,
                payload,
                float(body.sample_t),
                body.aspect_preset,
                body.alpha,
                _wallpapers_dir(),
            )
            return Response(content=content, media_type="image/png")
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post(
        "/api/cards/generate", status_code=201, response_model=AssetRecord
    )
    async def cards_generate(body: CardGenerateRequest) -> AssetRecord:
        if body.kind not in CARD_REGISTRY:
            raise HTTPException(
                status_code=400, detail=f"kind de card desconhecido: {body.kind!r}"
            )
        validated_tags = _validate_extra_tags(body.extra_tags)
        if float(body.duration_sec) <= 0:
            raise HTTPException(status_code=400, detail="duration_sec deve ser > 0")
        if int(body.fps) not in (24, 25, 30, 50, 60):
            raise HTTPException(
                status_code=400, detail="fps deve ser um de (24, 25, 30, 50, 60)"
            )
        try:
            return await asyncio.to_thread(
                _generate_card, body, validated_tags
            )
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post(
        "/api/cards/extract-news-meta", response_model=NewsMetadata
    )
    async def extract_news_meta(
        body: ExtractNewsMetaRequest,
    ) -> NewsMetadata:
        try:
            return await asyncio.to_thread(
                extract_news_metadata_from_url, body.url
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (
            httpx.HTTPError,
            OSError,
            RuntimeError,
        ) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/wallpapers")
    async def list_wallpapers_endpoint() -> dict[str, object]:
        directory = _wallpapers_dir()
        presets = [
            {
                "id": name,
                "label": str(preset["label"]),
                "preview_css": str(preset["preview_css"]),
                "color_a": str(preset["color_a"]),
                "color_b": str(preset["color_b"]),
                "angle_deg": float(str(preset["angle_deg"])),
            }
            for name, preset in WALLPAPER_PRESETS.items()
        ]
        images = [
            {
                "name": entry.name,
                "size_bytes": int(entry.stat().st_size),
                "url": f"/wallpapers/{entry.name}",
            }
            for entry in list_saved_wallpapers(directory)
        ]
        return {"presets": presets, "images": images}

    @app.post("/api/wallpapers", status_code=201)
    async def upload_wallpaper_endpoint(
        file: Annotated[UploadFile, File()],
    ) -> dict[str, object]:
        try:
            content = await file.read()
            saved = await asyncio.to_thread(
                save_wallpaper_image,
                _wallpapers_dir(),
                file.filename or "",
                content,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except OSError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            await file.close()
        return {
            "name": saved.name,
            "size_bytes": int(saved.stat().st_size),
            "url": f"/wallpapers/{saved.name}",
        }

    @app.delete("/api/wallpapers/{name:path}")
    async def delete_wallpaper_endpoint(name: str) -> dict[str, object]:
        if "/" in name or "\\" in name or ".." in name:
            raise HTTPException(
                status_code=400, detail=f"nome de wallpaper inválido: {name!r}"
            )
        try:
            deleted = delete_wallpaper_image(_wallpapers_dir(), name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not deleted:
            raise HTTPException(
                status_code=404, detail=f"wallpaper não encontrado: {name!r}"
            )
        return {"deleted": True, "name": name}

    @app.get("/api/cards/presets", response_model=list[CardPresetRecord])
    async def list_card_presets_endpoint() -> list[CardPresetRecord]:
        builtin = [
            CardPresetRecord(name=name, style=style, builtin=True)
            for name, style in CARD_STYLE_PRESETS.items()
        ]
        return [*builtin, *resolved_repo.list_card_presets()]

    @app.post(
        "/api/cards/presets", status_code=201, response_model=CardPresetRecord
    )
    async def create_card_preset(
        body: CardPresetCreateRequest,
    ) -> CardPresetRecord:
        try:
            return resolved_repo.save_card_preset(body.name, body.style)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/cards/presets/{name}")
    async def delete_card_preset_endpoint(name: str) -> dict[str, object]:
        if name in CARD_STYLE_PRESETS:
            raise HTTPException(
                status_code=400,
                detail=f"não é possível apagar preset built-in: {name!r}",
            )
        try:
            deleted = resolved_repo.delete_card_preset(name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not deleted:
            raise HTTPException(
                status_code=404, detail=f"preset não encontrado: {name!r}"
            )
        return {"deleted": True, "name": name}

    @app.post("/api/sfx/search", response_model=list[SearchHit])
    async def search_sfx(body: SfxSearchRequest) -> list[SearchHit]:
        try:
            search_sfx_fn = getattr(resolved_engine, "search_sfx", None)
            hits: list[SearchHit]
            if callable(search_sfx_fn):
                hits = search_sfx_fn(
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    limit=body.limit,
                    min_score=float(body.min_score),
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            else:
                hits = search_sfx_lexical(
                    resolved_repo,
                    body.query,
                    tags=body.tags,
                    prefer_tags=body.prefer_tags,
                    limit=body.limit,
                    status="approved",
                    exclude_ids=body.exclude_ids,
                    min_duration_sec=body.min_duration_sec,
                    max_duration_sec=body.max_duration_sec,
                )
            return hits
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/sfx/seed", response_model=list[AssetRecord])
    async def seed_sfx(auto_approve: bool = True) -> list[AssetRecord]:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.seed_starter_pack, bool(auto_approve)
            )
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/sfx/ingest-folder", response_model=BatchIngestReport)
    async def ingest_sfx_folder(body: SfxFolderRequest) -> BatchIngestReport:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_folder,
                Path(body.folder_path),
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
                recursive=bool(body.recursive),
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (NotADirectoryError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/sfx/ingest-url", status_code=201, response_model=AssetRecord)
    async def ingest_sfx_url(body: SfxUrlRequest) -> AssetRecord:
        try:
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_url,
                body.url,
                start_sec=body.start_sec,
                end_sec=body.end_sec,
                title=body.title,
                extra_tags=list(body.extra_tags),
                auto_approve=bool(body.auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError, VideoExtractionError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/upload/sfx", status_code=201, response_model=AssetRecord)
    async def upload_sfx(
        file: Annotated[UploadFile, File()],
        title: str = Form(default=""),
        description: str = Form(default=""),
        tags: str = Form(default=""),
        auto_approve: bool = Form(default=False),
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"extensão de áudio não suportada: {suffix or '<sem extensão>'}",
            )
        content = await file.read()
        if len(content) > 50 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="arquivo excede 50 MB")
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-sfx-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                handle.write(content)
                temp_path = Path(handle.name)
            return await asyncio.to_thread(
                resolved_sfx_pipeline.ingest_file,
                temp_path,
                title=title or None,
                description=description,
                extra_tags=validated_tags,
                auto_approve=bool(auto_approve),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

    @app.post("/api/upload/media", status_code=201, response_model=AssetRecord)
    async def upload_media(
        file: Annotated[UploadFile, File()],
        tags: str = Form(default=""),
        ken_burns: bool = Form(default=True),
        auto_approve: bool = Form(default=False),
        fit_mode: FitMode = _FIT_MODE_FORM,
        motion: KenBurnsMotion = _MOTION_FORM,
        look_effect: VideoLookEffect = _LOOK_FORM,
        transition_effect: VideoTransitionEffect = _TRANSITION_FORM,
    ) -> AssetRecord:
        suffix = Path(file.filename or "").suffix.lower()
        video_exts = {".mp4", ".mov", ".mkv", ".webm"}
        image_exts = {".png", ".jpg", ".jpeg", ".webp"}
        if suffix not in video_exts and suffix not in image_exts:
            raise HTTPException(
                status_code=400, detail=f"extensão de mídia não suportada: {suffix}"
            )
        parsed_tags = [part.strip() for part in tags.replace(",", " ").split() if part.strip()]
        validated_tags = _validate_extra_tags(parsed_tags)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="upload-media-",
                suffix=suffix,
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                total = 0
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > 500 * 1024 * 1024:
                        raise HTTPException(
                            status_code=413, detail="arquivo excede 500 MB"
                        )
                    handle.write(chunk)

            def _process_upload() -> AssetRecord:
                assert temp_path is not None
                work_dir = Path(
                    tempfile.mkdtemp(prefix="upload-media-", dir=str(_tmp_dir()))
                )
                try:
                    normalized_temp = work_dir / "normalized.mp4"
                    if suffix in image_exts:
                        image_to_ken_burns(
                            temp_path,
                            normalized_temp,
                            zoom_end=1.12 if ken_burns else 1.0,
                            encoder=resolved_settings.video_encoder,
                            motion=motion,
                            look_effect=look_effect,
                            transition_effect=transition_effect,
                        )
                    else:
                        normalize_video(
                            temp_path,
                            normalized_temp,
                            encoder=resolved_settings.video_encoder,
                            fit_mode=fit_mode,
                            look_effect=look_effect,
                            transition_effect=transition_effect,
                        )
                    merged_tags = list(
                        dict.fromkeys(
                            ["tipo:footage", "uso:fullscreen", *validated_tags]
                        )
                    )
                    record = _register_manual_file(
                        normalized_temp,
                        Path(file.filename or "media").stem,
                        "video",
                        Path(file.filename or "media").stem,
                        merged_tags,
                    )
                    if auto_approve and record.status != "approved":
                        record = resolved_repo.set_status(record.id, "approved")
                    return record
                finally:
                    shutil.rmtree(work_dir, ignore_errors=True)

            return await asyncio.to_thread(_process_upload)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)
            await file.close()

    @app.post("/api/export/fcpxml")
    async def export_fcpxml(body: ExportFcpxmlRequest) -> Response:
        if int(body.plan.total_cues) <= 0:
            raise HTTPException(status_code=400, detail="plan vazio: nada para exportar")
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="export-fcpxml-",
                suffix=".fcpxml",
                dir=str(_tmp_dir()),
                delete=False,
            ) as handle:
                temp_path = Path(handle.name)
            await asyncio.to_thread(
                export_match_plan_fcpxml,
                body.plan,
                temp_path,
                project_name=body.project_name,
                fps=int(body.fps),
            )
            content = temp_path.read_bytes()
            safe_name = (
                str(body.project_name).replace('"', "_").replace("/", "_").strip()
                or "broll_plan"
            )
            return Response(
                content=content,
                media_type="application/xml",
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_name}.fcpxml"'
                },
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_path is not None:
                with contextlib.suppress(OSError):
                    temp_path.unlink(missing_ok=True)

    @app.get("/media/{asset_id}", include_in_schema=False)
    async def asset_media(asset_id: int, web_preview: bool = False) -> FileResponse:
        record = _get_asset_or_404(asset_id)
        media_path = Path(record.file_path)
        if not media_path.exists():
            raise HTTPException(status_code=404, detail="arquivo de mídia ausente")
        if (
            web_preview
            and record.media_type == "video"
            and media_path.suffix.lower() not in WEB_NATIVE_VIDEO_SUFFIXES
        ):
            try:
                proxy_path = await asyncio.to_thread(
                    _ensure_preview_proxy, resolved_settings, record, media_path
                )
            except (OSError, RuntimeError, ValueError) as exc:
                raise HTTPException(
                    status_code=500,
                    detail=str(exc),
                    headers={"Cache-Control": "no-store"},
                ) from exc
            return FileResponse(str(proxy_path), media_type="video/mp4")
        return FileResponse(
            str(media_path),
            media_type=_media_type(media_path),
            filename=media_path.name,
        )

    @app.get("/wallpapers/{name:path}", include_in_schema=False)
    async def serve_wallpaper(name: str) -> FileResponse:
        if (
            "/" in name
            or "\\" in name
            or ".." in name
            or Path(name).name != name
        ):
            raise HTTPException(
                status_code=400, detail=f"nome de wallpaper inválido: {name!r}"
            )
        directory = _wallpapers_dir()
        candidate = directory / name
        try:
            resolved_candidate = candidate.resolve()
            resolved_root = directory.resolve()
            resolved_candidate.relative_to(resolved_root)
        except (OSError, ValueError) as exc:
            raise HTTPException(
                status_code=400, detail=f"nome de wallpaper inválido: {name!r}"
            ) from exc
        if not resolved_candidate.exists() or not resolved_candidate.is_file():
            raise HTTPException(
                status_code=404, detail=f"wallpaper não encontrado: {name!r}"
            )
        return FileResponse(
            str(resolved_candidate),
            media_type=_media_type(resolved_candidate),
            filename=resolved_candidate.name,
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
    "ApplyWallpaperRequest",
    "AssetMetadataUpdate",
    "AssetStatusUpdate",
    "BatchStatusRequest",
    "BatchStatusResult",
    "BatchTagsRequest",
    "BatchTagsResult",
    "ExportFcpxmlRequest",
    "ExtractNewsMetaRequest",
    "IngestRequest",
    "JobSliceRequest",
    "JobsIngestRequest",
    "MusicFolderRequest",
    "MusicSearchRequest",
    "MusicUrlRequest",
    "StatsResponse",
    "MaintenanceGcRequest",
    "MaintenanceReindexRequest",
    "ManualHeadlineRequest",
    "ManualQuoteRequest",
    "CardGenerateRequest",
    "CardPresetCreateRequest",
    "CardPreviewRequest",
    "ManualTweetRequest",
    "MatchScriptRequest",
    "SearchRequest",
    "SfxFolderRequest",
    "SfxSearchRequest",
    "SfxUrlRequest",
    "TagsUpdate",
    "create_app",
]
