"""Servidor MCP (stdio) do broll-factory para editores semi-automáticos."""

from __future__ import annotations

import contextlib
import inspect
import json
import shutil
import tempfile
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Any, Literal, cast

try:
    from mcp.server.fastmcp import FastMCP  # type: ignore[attr-defined]
except ImportError:  # mcp >= 2 renomeou FastMCP para MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    DuplicateAssetError,
    normalize_tag,
)
from broll_factory.doctor import run_doctor
from broll_factory.extractors.news_meta import extract_news_metadata_from_url
from broll_factory.io_utils import write_bytes_atomic
from broll_factory.logging_utils import (
    ExportFormat,
    LogLevel,
    configure_log_store,
    get_log_store,
)
from broll_factory.media.ffmpeg import compose_video_over_wallpaper
from broll_factory.pipeline.export import export_match_plan_fcpxml
from broll_factory.pipeline.ingest import (
    BatchIngestReport,
    IngestPipeline,
    group_urls_for_ingest,
)
from broll_factory.pipeline.jobs import JobManager
from broll_factory.pipeline.matcher import (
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
from broll_factory.render.renderer import RenderOptions, SiteRenderConfig
from broll_factory.render.styles_config import (
    CARD_STYLE_PRESETS,
    AspectPreset,
    CardStyleConfig,
)
from broll_factory.render.wallpapers import (
    WallpaperConfig,
    render_wallpaper_png,
)
from broll_factory.search.embedder import (
    BatchSearchQuery,
    Embedder,
    SemanticSearchEngine,
    SiglipEmbedder,
)

# Dependências resolvidas sob demanda / injetadas via configure_mcp (testes).
settings: Settings | None = None
repo: AssetRepository | None = None
search_engine: SemanticSearchEngine | None = None
pipeline: IngestPipeline | None = None
embedder: Embedder | None = None
sfx_pipeline: SfxIngestPipeline | None = None
music_pipeline: MusicIngestPipeline | None = None
job_manager: JobManager | None = None


class _Context:
    def __init__(
        self,
        resolved_settings: Settings,
        resolved_repo: AssetRepository,
        resolved_engine: SemanticSearchEngine,
        resolved_pipeline: IngestPipeline,
        resolved_sfx_pipeline: SfxIngestPipeline | None = None,
        resolved_music_pipeline: MusicIngestPipeline | None = None,
        resolved_job_manager: JobManager | None = None,
    ) -> None:
        self.settings = resolved_settings
        self.repo = resolved_repo
        self.search_engine = resolved_engine
        self.pipeline = resolved_pipeline
        self.sfx_pipeline = resolved_sfx_pipeline
        self.music_pipeline = resolved_music_pipeline
        self.job_manager = resolved_job_manager


def configure_mcp(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
    sfx_pipeline: SfxIngestPipeline | None = None,
    music_pipeline: MusicIngestPipeline | None = None,
    job_manager: JobManager | None = None,
) -> _Context:
    """Configura as dependências globais usadas pelas tools (injeção de teste)."""
    previous_job_manager = globals().get("job_manager")
    globals()["settings"] = settings
    globals()["repo"] = repo
    globals()["search_engine"] = search_engine
    globals()["pipeline"] = pipeline
    globals()["embedder"] = embedder
    globals()["sfx_pipeline"] = sfx_pipeline
    globals()["music_pipeline"] = music_pipeline
    globals()["job_manager"] = job_manager
    if previous_job_manager is not None and previous_job_manager is not job_manager:
        with contextlib.suppress(Exception):
            previous_job_manager.shutdown(wait=False)
    return _resolve_context()


def _resolve_context() -> _Context:
    global settings, repo, search_engine, pipeline, embedder
    global sfx_pipeline, music_pipeline, job_manager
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
    resolved_sfx_pipeline = (
        sfx_pipeline
        if sfx_pipeline is not None
        else SfxIngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    resolved_music_pipeline = (
        music_pipeline
        if music_pipeline is not None
        else MusicIngestPipeline(resolved_settings, resolved_repo, resolved_embedder)
    )
    resolved_job_manager = (
        job_manager
        if job_manager is not None
        else JobManager(resolved_pipeline, resolved_sfx_pipeline)
    )
    settings = resolved_settings
    repo = resolved_repo
    search_engine = resolved_engine
    pipeline = resolved_pipeline
    embedder = resolved_embedder
    sfx_pipeline = resolved_sfx_pipeline
    music_pipeline = resolved_music_pipeline
    job_manager = resolved_job_manager
    return _Context(
        resolved_settings,
        resolved_repo,
        resolved_engine,
        resolved_pipeline,
        resolved_sfx_pipeline,
        resolved_music_pipeline,
        resolved_job_manager,
    )


def _asset_to_dict(asset: Any) -> dict[str, object]:
    if isinstance(asset, dict):
        return {
            "id": asset.get("id", asset.get("asset_id")),
            "file_path": str(asset.get("file_path", "")),
            "duration_sec": float(asset.get("duration_sec", 0) or 0),
            "has_alpha": bool(asset.get("has_alpha", False)),
            "tags": list(asset.get("tags") or []),
            "media_type": asset.get("media_type", "video"),
            "status": asset.get("status"),
            "title": asset.get("title", ""),
            "use_count": asset.get("use_count", 0),
            "last_used_at": str(asset["last_used_at"]) if asset.get("last_used_at") else None,
            "source_url": asset.get("source_url"),
            "creator": str(asset.get("creator", "") or ""),
            "license": str(asset.get("license", "local_curated") or "local_curated"),
            "license_version": str(asset.get("license_version", "") or ""),
            "attribution_required": bool(asset.get("attribution_required", False)),
            "peak_offset_sec": asset.get("peak_offset_sec"),
        }
    if isinstance(asset, AssetRecord):
        return {
            "id": asset.id,
            "file_path": str(asset.file_path),
            "duration_sec": float(asset.duration_sec),
            "has_alpha": bool(asset.has_alpha),
            "tags": list(asset.tags),
            "media_type": asset.media_type,
            "status": asset.status,
            "title": asset.title,
            "use_count": int(asset.use_count),
            "last_used_at": asset.last_used_at.isoformat() if asset.last_used_at else None,
            "source_url": asset.source_url,
            "creator": asset.creator,
            "license": asset.license,
            "license_version": asset.license_version,
            "attribution_required": bool(asset.attribution_required),
            "peak_offset_sec": asset.peak_offset_sec,
        }
    return {
        "id": getattr(asset, "id", getattr(asset, "asset_id", None)),
        "file_path": str(getattr(asset, "file_path", "")),
        "duration_sec": float(getattr(asset, "duration_sec", 0) or 0),
        "has_alpha": bool(getattr(asset, "has_alpha", False)),
        "tags": list(getattr(asset, "tags", []) or []),
        "media_type": getattr(asset, "media_type", "video"),
        "status": getattr(asset, "status", None),
        "title": getattr(asset, "title", ""),
        "use_count": getattr(asset, "use_count", 0),
        "last_used_at": str(getattr(asset, "last_used_at", "") or "") or None,
        "source_url": getattr(asset, "source_url", None),
        "creator": str(getattr(asset, "creator", "") or ""),
        "license": str(getattr(asset, "license", "local_curated") or "local_curated"),
        "license_version": str(getattr(asset, "license_version", "") or ""),
        "attribution_required": bool(getattr(asset, "attribution_required", False)),
        "peak_offset_sec": getattr(asset, "peak_offset_sec", None),
    }


def _hit_to_dict(hit: Any) -> dict[str, object] | None:
    if isinstance(hit, dict):
        asset_obj = hit.get("asset")
        score_value = hit.get("score", hit.get("final_score", 0.0))
        status = asset_obj.get("status") if isinstance(asset_obj, dict) else hit.get("status")
        if status is not None and status != "approved":
            return None
        base: dict[str, object] = {
            "id": hit.get("asset_id", hit.get("id")),
            "score": float(score_value or 0.0),
            "base_similarity": float(
                hit.get(
                    "base_similarity",
                    hit.get("cosine_similarity", score_value),
                )
                or 0.0
            ),
        }
        if isinstance(asset_obj, dict):
            base.update(_asset_to_dict(asset_obj))
            base["score"] = float(score_value or 0.0)
        else:
            base.update(
                {
                    "file_path": str(hit.get("file_path", "")),
                    "duration_sec": float(hit.get("duration_sec", 0) or 0),
                    "has_alpha": bool(hit.get("has_alpha", False)),
                    "tags": list(hit.get("tags") or []),
                }
            )
        return base
    asset = getattr(hit, "asset", None)
    status_value = getattr(asset, "status", None) if asset is not None else None
    if status_value is not None and status_value != "approved":
        return None
    score_obj = getattr(hit, "score", None)
    if score_obj is None:
        score_obj = getattr(hit, "final_score", 0.0)
    base_obj = getattr(hit, "base_similarity", None)
    if base_obj is None:
        base_obj = getattr(hit, "cosine_similarity", score_obj)
    result: dict[str, object] = {
        "score": float(score_obj or 0.0),
        "base_similarity": float(base_obj or 0.0),
    }
    if asset is not None:
        result.update(_asset_to_dict(asset))
        result["score"] = float(score_obj or 0.0)
    else:
        result.update(
            {
                "id": getattr(hit, "asset_id", getattr(hit, "id", None)),
                "file_path": str(getattr(hit, "file_path", "")),
                "duration_sec": float(getattr(hit, "duration_sec", 0) or 0),
                "has_alpha": bool(getattr(hit, "has_alpha", False)),
                "tags": list(getattr(hit, "tags", []) or []),
            }
        )
    return result


def _report_to_dict(report: Any) -> dict[str, object]:
    if isinstance(report, dict):
        created_obj = report.get("created") or []
        errors_obj = report.get("errors") or []
    elif isinstance(report, BatchIngestReport):
        created_obj = report.created
        errors_obj = report.errors
    else:
        created_obj = getattr(report, "created", []) or []
        errors_obj = getattr(report, "errors", []) or []
    created: list[dict[str, object]] = []
    for item in created_obj:
        created.append(_asset_to_dict(item))
    errors: list[tuple[str, str, str]] = []
    for error in errors_obj:
        if isinstance(error, (list, tuple)) and len(error) >= 3:
            errors.append((str(error[0]), str(error[1]), str(error[2])))
        elif isinstance(error, dict):
            errors.append(
                (
                    str(error.get("url", "")),
                    str(error.get("type", error.get("error_type", "Error"))),
                    str(error.get("message", error.get("error", ""))),
                )
            )
        else:
            errors.append((str(error), "Error", str(error)))
    return {"created": created, "errors": errors}


_FIX_HINTS: dict[str, str] = {
    "asset_not_found": (
        "confirme o asset_id com search_broll/search_sfx/search_music ou list_assets"
    ),
    "duplicate_asset": "o arquivo já está na biblioteca; busque pelo sha256/título existente",
    "invalid_media_type": "use a tool correspondente ao media_type do asset (video/sfx/music)",
    "validation_error": (
        "corrija os parâmetros (query vazia, min_score ou faixa de duração inválida)"
    ),
    "file_not_found": "verifique se o caminho existe e se o diretório de dados está correto",
    "media_error": "verifique o ffmpeg/ffprobe e a integridade do arquivo de mídia",
    "embedder_unavailable": (
        "instale o extra de IA (pip install \"broll-factory[ai]\") ou rode o doctor"
    ),
    "unexpected_error": "consulte o doctor (broll-factory doctor) e tente novamente",
}


def _error_code(exc: BaseException) -> str:
    if isinstance(exc, AssetNotFoundError):
        return "asset_not_found"
    if isinstance(exc, DuplicateAssetError):
        return "duplicate_asset"
    if isinstance(exc, FileNotFoundError):
        return "file_not_found"
    if type(exc).__name__ in ("MediaProcessingError", "VideoExtractionError"):
        return "media_error"
    if isinstance(exc, ValueError):
        message = str(exc).casefold()
        if "não é sfx" in message or "não é música" in message or "media_type" in message:
            return "invalid_media_type"
        return "validation_error"
    if isinstance(exc, RuntimeError):
        message = str(exc).casefold()
        if any(term in message for term in ("siglip", "embedder", "transformers", "torch")):
            return "embedder_unavailable"
    return "unexpected_error"


def tool_guard(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Envelopa erros em ``{ok, error_code, message, fix_hint}`` preservando a assinatura.

    Em sucesso retorna o payload; dicts ganham ``ok: True`` (se ainda não o têm).
    As funções puras continuam lançando exceções — o guard vale só no registro MCP.
    """

    @wraps(fn)
    def guarded(*args: Any, **kwargs: Any) -> Any:
        try:
            result = fn(*args, **kwargs)
        except Exception as exc:
            code = _error_code(exc)
            return {
                "ok": False,
                "error_code": code,
                "message": f"{type(exc).__name__}: {exc}",
                "fix_hint": _FIX_HINTS.get(code, _FIX_HINTS["unexpected_error"]),
            }
        if isinstance(result, dict) and "ok" not in result:
            return {"ok": True, **result}
        return result

    try:
        evaluated_signature = inspect.signature(fn, eval_str=True)
    except Exception:
        evaluated_signature = inspect.signature(fn)
    guarded.__signature__ = evaluated_signature  # type: ignore[attr-defined]
    return guarded


def call_guarded(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Chama ``fn`` através do ``tool_guard`` (envelope estruturado de erro)."""
    return tool_guard(fn)(*args, **kwargs)


mcp = FastMCP("broll-factory")


def search_broll(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    min_score: float | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    orientation: Literal["landscape", "portrait", "any"] = "any",
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca B-rolls aprovados; lista vazia quando nada atinge ``min_score``."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    hits = context.search_engine.search(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        min_score=resolved_min_score,
        limit=limit,
        exclude_ids=exclude_ids,
        orientation=orientation,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def match_script_brolls(
    srt_content: str,
    min_score: float | None = None,
    min_window_sec: float = 2.0,
    max_window_sec: float = 8.0,
    allow_intra_video_reuse: bool = False,
    include_sfx: bool = True,
    include_music: bool = False,
    music_query: str = "",
) -> dict[str, object]:
    """Casa um roteiro SRT com B-rolls locais e retorna o plano (com gaps)."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    cues = group_cues_into_windows(
        parse_srt(srt_content),
        min_window_sec=float(min_window_sec),
        max_window_sec=float(max_window_sec),
    )
    plan = match_cues(
        cues,
        context.search_engine,
        min_score=resolved_min_score,
        allow_intra_video_reuse=bool(allow_intra_video_reuse),
    )
    if include_sfx:
        attach_sfx_suggestions(plan, context.repo, context.search_engine)
    if include_music:
        attach_music_tracks(
            plan,
            context.repo,
            context.search_engine,
            music_query=music_query,
        )
    return plan.model_dump(mode="json")


def search_sfx(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca efeitos sonoros aprovados no banco local."""
    context = _resolve_context()
    hits = context.search_engine.search_sfx(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        limit=limit,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def mark_sfx_used(asset_id: int) -> dict[str, object]:
    """Marca um SFX como usado (valida ``media_type == "sfx"``)."""
    context = _resolve_context()
    record = context.repo.get_asset(int(asset_id))
    if record is None:
        raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
    if record.media_type != "sfx":
        raise ValueError(f"asset {asset_id} não é SFX (media_type={record.media_type})")
    return _asset_to_dict(context.repo.mark_used(int(asset_id)))


def ingest_sfx(
    source: str,
    extra_tags: list[str] | None = None,
    auto_approve: bool = False,
) -> dict[str, object]:
    """Ingere SFX de URL, arquivo ou pasta local."""
    context = _resolve_context()
    assert context.sfx_pipeline is not None
    tags = list(extra_tags or [])
    if str(source).startswith(("http://", "https://")):
        record = context.sfx_pipeline.ingest_url(
            str(source), extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    source_path = Path(str(source))
    if source_path.is_dir():
        report = context.sfx_pipeline.ingest_folder(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _report_to_dict(report)
    if source_path.is_file():
        record = context.sfx_pipeline.ingest_file(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    raise FileNotFoundError(f"fonte SFX não encontrada: {source}")


def export_timeline_fcpxml(
    srt_content: str,
    output_path: str,
    project_name: str = "broll_plan",
    fps: int = 30,
    include_sfx: bool = True,
    min_score: float | None = None,
    include_music: bool = False,
    music_query: str = "",
) -> dict[str, object]:
    """Gera o MatchPlan do SRT e exporta FCPXML com B-rolls + SFX."""
    context = _resolve_context()
    resolved_min_score = (
        context.settings.min_search_score
        if min_score is None
        else float(min_score)
    )
    cues = group_cues_into_windows(parse_srt(srt_content))
    plan = match_cues(
        cues,
        context.search_engine,
        min_score=resolved_min_score,
    )
    if include_sfx:
        attach_sfx_suggestions(plan, context.repo, context.search_engine)
    if include_music:
        attach_music_tracks(
            plan,
            context.repo,
            context.search_engine,
            music_query=music_query,
        )
    destination = export_match_plan_fcpxml(
        plan,
        Path(output_path),
        project_name=project_name,
        fps=int(fps),
    )
    return {
        "output_path": str(destination),
        "project_name": project_name,
        "fps": int(fps),
        "total_cues": int(plan.total_cues),
        "matched_count": int(plan.matched_count),
        "gap_count": int(plan.gap_count),
        "coverage_ratio": float(plan.coverage_ratio),
        "sfx_count": len(plan.sfx_suggestions),
        "sfx_suggestions": len(plan.sfx_suggestions),
        "music_count": len(plan.music_tracks),
    }


def search_music(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    min_bpm: float | None = None,
    max_bpm: float | None = None,
    limit: int = 5,
    exclude_ids: list[int] | None = None,
    min_duration_sec: float | None = None,
    max_duration_sec: float | None = None,
) -> list[dict[str, object]]:
    """Busca músicas de fundo aprovadas (com filtro opcional de BPM)."""
    context = _resolve_context()
    hits = context.search_engine.search_music(
        query,
        tags=tags,
        prefer_tags=prefer_tags,
        min_bpm=min_bpm,
        max_bpm=max_bpm,
        limit=limit,
        exclude_ids=exclude_ids,
        min_duration_sec=min_duration_sec,
        max_duration_sec=max_duration_sec,
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


def mark_music_used(asset_id: int) -> dict[str, object]:
    """Marca uma música como usada (valida ``media_type == "music"``)."""
    context = _resolve_context()
    record = context.repo.get_asset(int(asset_id))
    if record is None:
        raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
    if record.media_type != "music":
        raise ValueError(
            f"asset {asset_id} não é música (media_type={record.media_type})"
        )
    return _asset_to_dict(context.repo.mark_used(int(asset_id)))


def ingest_music(
    source: str,
    extra_tags: list[str] | None = None,
    auto_approve: bool = False,
) -> dict[str, object]:
    """Ingere música de URL, arquivo ou pasta local."""
    context = _resolve_context()
    assert context.music_pipeline is not None
    tags = list(extra_tags or [])
    if str(source).startswith(("http://", "https://")):
        record = context.music_pipeline.ingest_url(
            str(source), extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    source_path = Path(str(source))
    if source_path.is_dir():
        report = context.music_pipeline.ingest_folder(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _report_to_dict(report)
    if source_path.is_file():
        record = context.music_pipeline.ingest_file(
            source_path, extra_tags=tags, auto_approve=bool(auto_approve)
        )
        return _asset_to_dict(record)
    raise FileNotFoundError(f"fonte de música não encontrada: {source}")


def get_library_stats() -> dict[str, object]:
    """Retorna estatísticas da biblioteca (totais, tipos, status e tops)."""
    context = _resolve_context()
    return context.repo.get_stats().model_dump(mode="json")


def search_broll_batch(
    queries: list[dict[str, object] | str],
    exclude_ids: list[int] | None = None,
    deduplicate_across_batch: bool = True,
    default_orientation: Literal["landscape", "portrait", "any"] = "any",
    default_limit: int = 2,
    min_score: float | None = None,
) -> dict[str, object]:
    """Busca em lote com exclusão mútua entre slots (zero repetição se deduplicar)."""
    context = _resolve_context()
    converted: list[BatchSearchQuery] = []
    for raw_item in list(queries):
        if isinstance(raw_item, str):
            converted.append(
                BatchSearchQuery(
                    query=raw_item,
                    orientation=default_orientation,
                    limit=int(default_limit),
                    min_score=min_score,
                )
            )
        elif isinstance(raw_item, dict):
            data = dict(raw_item)
            if "orientation" not in data:
                data["orientation"] = default_orientation
            if "limit" not in data:
                data["limit"] = int(default_limit)
            if min_score is not None and "min_score" not in data:
                data["min_score"] = float(min_score)
            converted.append(BatchSearchQuery.model_validate(data))
        else:
            raise ValueError(
                f"query inválida no lote (esperado str ou dict): {raw_item!r}"
            )
    response = context.search_engine.search_batch(
        converted,
        exclude_ids=list(exclude_ids or []),
        deduplicate_across_batch=bool(deduplicate_across_batch),
        default_min_score=(
            float(min_score)
            if min_score is not None
            else float(context.settings.min_search_score)
        ),
    )
    results: list[dict[str, object]] = []
    for item in response.results:
        mapped_hits: list[dict[str, object]] = []
        for hit in item.hits:
            mapped = _hit_to_dict(hit)
            if mapped is not None:
                mapped_hits.append(mapped)
        results.append(
            {
                "query": item.query,
                "media_type": item.media_type,
                "hits": mapped_hits,
                "count": len(mapped_hits),
            }
        )
    return {
        "results": results,
        "query_count": int(response.query_count),
        "claimed_ids": list(response.claimed_ids),
    }


def health_check() -> dict[str, object]:
    """Saúde do ambiente: doctor + versão + estatísticas da biblioteca."""
    context = _resolve_context()
    report = run_doctor(context.settings)
    return {
        "ok": bool(report.ok),
        "version": __version__,
        "checks": report.model_dump(mode="json")["checks"],
        "stats": context.repo.get_stats().model_dump(mode="json"),
    }


def mark_broll_used(asset_id: int) -> dict[str, object]:
    """Marca um B-roll como usado agora (anti-repetição)."""
    context = _resolve_context()
    record = context.repo.mark_used(int(asset_id))
    return _asset_to_dict(record)


def ingest_urls(
    urls: list[str],
    extra_tags: list[str] | None = None,
    alpha: bool = False,
    site_config: dict[str, object] | None = None,
    slice_long_videos: bool = False,
    clips_per_video: int = 5,
) -> dict[str, object]:
    """Ingere URLs (X, YouTube/Facebook, sites) para o inbox via pipeline."""
    context = _resolve_context()
    resolved_site_config = (
        SiteRenderConfig.model_validate(site_config)
        if site_config is not None
        else None
    )
    report = context.pipeline.ingest_urls_batch(
        list(urls),
        extra_tags=list(extra_tags or []),
        alpha=bool(alpha),
        site_config=resolved_site_config,
        slice_long_videos=bool(slice_long_videos),
        clips_per_video=int(clips_per_video),
    )
    return _report_to_dict(report)


def group_urls(
    urls: list[str],
    site_config: dict[str, object] | None = None,
) -> dict[str, object]:
    """Agrupa URLs por tipo e prevê criação/reúso/dedupe (sem baixar nada)."""
    context = _resolve_context()
    resolved_site_config = (
        SiteRenderConfig.model_validate(site_config)
        if isinstance(site_config, dict)
        else None
    )
    plan = group_urls_for_ingest(
        list(urls), repo=context.repo, site_config=resolved_site_config
    )
    return plan.model_dump(mode="json")


def cancel_job(job_id: str) -> dict[str, object] | None:
    """Cancela um job (queued imediato; running cooperativo). None se inexistente."""
    context = _resolve_context()
    manager = context.job_manager
    if manager is None:
        raise RuntimeError("job_manager não configurado no contexto MCP")
    record = manager.cancel_job(str(job_id))
    return record.model_dump(mode="json") if record is not None else None


def export_debug_logs(
    output_path: str,
    fmt: Literal["zip", "jsonl", "txt"] = "zip",
    job_id: str | None = None,
    level: str | None = None,
) -> dict[str, object]:
    """Exporta logs de debug (segredos redigidos) para ``output_path`` atomicamente."""
    normalized_fmt = str(fmt).strip().lower()
    if normalized_fmt not in ("zip", "jsonl", "txt"):
        raise ValueError(f"formato não suportado: {fmt!r} (use zip, jsonl ou txt)")
    normalized_level: LogLevel | None = None
    if level is not None and str(level).strip():
        candidate = str(level).strip().upper()
        if candidate not in ("DEBUG", "INFO", "WARNING", "ERROR"):
            raise ValueError(f"level inválido: {level!r}")
        normalized_level = cast(LogLevel, candidate)
    context = _resolve_context()
    store = get_log_store() or configure_log_store(context.settings)
    entry_count = len(
        store.query(level=normalized_level, job_id=job_id, limit=1_000_000)
    )
    extra_files: dict[str, bytes] = {}
    if normalized_fmt == "zip":
        extra_files["stats.json"] = json.dumps(
            context.repo.get_stats().model_dump(mode="json"), ensure_ascii=False
        ).encode("utf-8")
        extra_files["doctor.json"] = json.dumps(
            run_doctor(context.settings).model_dump(mode="json"),
            ensure_ascii=False,
        ).encode("utf-8")
    payload, _media_type, _filename = store.export_bytes(
        cast(ExportFormat, normalized_fmt),
        job_id=job_id,
        level=normalized_level,
        extra_files=extra_files,
    )
    destination = Path(output_path)
    write_bytes_atomic(destination, payload)
    return {
        "output_path": str(destination),
        "format": normalized_fmt,
        "size_bytes": int(len(payload)),
        "entry_count": int(entry_count),
    }


def list_entities() -> list[str]:
    """Lista as entidades (tags ``ent:``) presentes no banco, ordenadas."""
    context = _resolve_context()
    resolved_repo: Any = context.repo
    all_tags: list[str] = []
    list_all = getattr(resolved_repo, "list_all_tags", None)
    if callable(list_all):
        all_tags = [str(tag) for tag in list_all()]
    else:
        seen: set[str] = set()
        for asset in resolved_repo.list_assets(limit=10000):
            for tag in list(getattr(asset, "tags", []) or []):
                seen.add(str(tag))
        all_tags = sorted(seen)
    entities = [tag for tag in all_tags if tag.startswith("ent:")]
    return sorted(entities)


def _resolve_card_preset(name: str, repo: AssetRepository) -> CardStyleConfig:
    if name in CARD_STYLE_PRESETS:
        return CARD_STYLE_PRESETS[name]
    for record in repo.list_card_presets():
        if record.name == name:
            return record.style
    raise ValueError(f"style_preset desconhecido: {name!r}")


def _mcp_card_payload(
    payload: dict[str, object],
    style_preset: str | None,
    repo: AssetRepository,
) -> dict[str, object]:
    merged = dict(payload)
    if style_preset is not None and merged.get("style") is None:
        merged["style"] = _resolve_card_preset(
            style_preset, repo
        ).model_dump(mode="json")
    return merged


def _mcp_card_title(payload: dict[str, object], kind: str) -> str:
    for key in ("title", "label", "headline", "quote", "text", "author_name"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:80]
    return f"card-{kind}"


def list_card_types_and_effects() -> dict[str, object]:
    """Catálogo completo: 13 cards, presets (built-in + custom) e efeitos."""
    context = _resolve_context()
    custom = {
        record.name: record.style
        for record in context.repo.list_card_presets()
    }
    return get_card_catalog(custom)


def _mcp_wallpapers_dir(context: _Context) -> Path:
    directory = Path(
        context.settings.wallpapers_dir
        or (context.settings.data_dir / "wallpapers")
    )
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def preview_card_broll(
    kind: CardKind,
    payload: dict[str, object],
    output_path: str,
    sample_t: float = 0.5,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    alpha: bool | None = None,
) -> dict[str, object]:
    """Gera um PNG de preview de card em ``sample_t``."""
    context = _resolve_context()
    merged = _mcp_card_payload(payload, style_preset, context.repo)
    result = preview_card_png_unified(
        kind,
        merged,
        Path(output_path),
        sample_t=float(sample_t),
        aspect_preset=aspect_preset,
        alpha=alpha,
        wallpapers_dir=_mcp_wallpapers_dir(context),
    )
    return {
        "output_path": str(result),
        "kind": kind,
        "aspect_preset": aspect_preset,
    }


def generate_card_broll(
    kind: CardKind,
    payload: dict[str, object],
    extra_tags: list[str] | None = None,
    duration_sec: float = 5.0,
    fps: int = 30,
    style_preset: str | None = None,
    aspect_preset: AspectPreset = "landscape_16_9",
    auto_approve: bool = False,
) -> dict[str, object]:
    """Renderiza um card, registra no banco e retorna o asset."""
    context = _resolve_context()
    info = CARD_REGISTRY.get(kind)
    if info is None:
        raise ValueError(f"kind de card desconhecido: {kind!r}")
    validated_tags = [normalize_tag(tag) for tag in (extra_tags or [])]
    if float(duration_sec) <= 0:
        raise ValueError("duration_sec deve ser > 0")
    if int(fps) not in (24, 25, 30, 50, 60):
        raise ValueError("fps deve ser um de (24, 25, 30, 50, 60)")
    merged = _mcp_card_payload(payload, style_preset, context.repo)
    alpha_effective = bool(merged.get("alpha"))
    try:
        validated = info.payload_model.model_validate(merged)
    except Exception:
        validated = None
    if validated is not None:
        alpha_effective = alpha_effective or bool(
            getattr(validated, "alpha", False)
        )
        style = getattr(validated, "style", None)
        if isinstance(style, CardStyleConfig):
            alpha_effective = alpha_effective or bool(style.alpha)
            if (
                style.wallpaper is not None
                and style.wallpaper.mode == "transparent"
            ):
                alpha_effective = True
    style_raw = merged.get("style")
    if isinstance(style_raw, dict):
        alpha_effective = alpha_effective or bool(style_raw.get("alpha"))
        wallpaper_raw = style_raw.get("wallpaper")
        if (
            isinstance(wallpaper_raw, dict)
            and wallpaper_raw.get("mode") == "transparent"
        ):
            alpha_effective = True
    tmp_root = context.settings.tmp_dir or (context.settings.data_dir / "tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="mcp-card-", dir=str(tmp_root)))
    try:
        suffix = (
            f".{context.settings.default_alpha_format}"
            if alpha_effective
            else ".mp4"
        )
        temp_output = work_dir / f"card-{kind}{suffix}"
        render_card(
            kind,
            merged,
            temp_output,
            RenderOptions(
                duration_sec=float(duration_sec),
                fps=int(fps),
                alpha=alpha_effective,
                alpha_format=context.settings.default_alpha_format,
                encoder=context.settings.video_encoder,
            ),
            aspect_preset=aspect_preset,
            wallpapers_dir=_mcp_wallpapers_dir(context),
        )
        uso_tag = "uso:alpha" if alpha_effective else "uso:fullscreen"
        tags = list(dict.fromkeys([info.default_tag, uso_tag, *validated_tags]))
        record = context.pipeline._register_file(
            temp_file=temp_output,
            stem_hint=f"card-{kind}",
            source_url=None,
            source_type=kind,
            title=_mcp_card_title(merged, kind),
            tags=tags,
        )
        if auto_approve and record.status != "approved":
            record = context.repo.set_status(record.id, "approved")
        return _asset_to_dict(record)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def apply_wallpaper_to_broll(
    asset_id: int,
    wallpaper: dict[str, object],
    extra_tags: list[str] | None = None,
    auto_approve: bool = False,
) -> dict[str, object]:
    """Compõe novo MP4 opaco sobre wallpaper mantendo o master alpha."""
    context = _resolve_context()
    record = context.repo.get_asset(int(asset_id))
    if record is None:
        raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
    if record.media_type != "video":
        raise ValueError("apply_wallpaper_to_broll exige um asset de vídeo")
    if not record.has_alpha:
        raise ValueError(
            "asset sem transparência (has_alpha=False); "
            "use um master alpha (.mov/.webm)"
        )
    config = WallpaperConfig.model_validate(wallpaper)
    if config.mode == "transparent":
        raise ValueError("wallpaper transparente não gera versão opaca MP4")
    validated_tags = [normalize_tag(tag) for tag in (extra_tags or [])]
    source_path = Path(record.file_path)
    if not source_path.exists():
        raise FileNotFoundError(f"arquivo de mídia ausente: {source_path}")
    tmp_root = context.settings.tmp_dir or (context.settings.data_dir / "tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    work_dir = Path(
        tempfile.mkdtemp(prefix="mcp-wallpaper-", dir=str(tmp_root))
    )
    try:
        wallpaper_png = work_dir / "wallpaper.png"
        render_wallpaper_png(
            config,
            wallpaper_png,
            width=max(1, int(record.width)),
            height=max(1, int(record.height)),
            wallpapers_dir=_mcp_wallpapers_dir(context),
        )
        composed_path = work_dir / f"wallpaper-{record.id}.mp4"
        compose_video_over_wallpaper(
            source_path,
            wallpaper_png,
            composed_path,
            encoder=context.settings.video_encoder,
        )
        base_tags = [tag for tag in record.tags if tag != "uso:alpha"]
        tags = list(
            dict.fromkeys([*base_tags, "uso:fullscreen", *validated_tags])
        )
        new_record = context.pipeline._register_file(
            temp_file=composed_path,
            stem_hint=f"wallpaper_{record.id}",
            source_url=None,
            source_type=record.source_type,
            title=record.title or "wallpaper",
            tags=tags,
        )
        if auto_approve and new_record.status != "approved":
            new_record = context.repo.set_status(new_record.id, "approved")
        return _asset_to_dict(new_record)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def extract_news_brief_metadata(url: str) -> dict[str, object]:
    """Extrai metadados base da notícia (OG/JSON-LD) sem baixar a matéria."""
    metadata = extract_news_metadata_from_url(url)
    return metadata.model_dump(mode="json")


# Registro MCP: apenas as versões com tool_guard entram no FastMCP; as funções
# puras acima (importadas pelos testes) seguem lançando exceções de domínio.
for _tool_fn in (
    search_broll,
    search_broll_batch,
    match_script_brolls,
    search_sfx,
    mark_sfx_used,
    ingest_sfx,
    export_timeline_fcpxml,
    generate_card_broll,
    apply_wallpaper_to_broll,
    extract_news_brief_metadata,
    search_music,
    mark_music_used,
    ingest_music,
    get_library_stats,
    health_check,
    mark_broll_used,
    ingest_urls,
    list_card_types_and_effects,
    list_entities,
    group_urls,
    cancel_job,
    export_debug_logs,
    preview_card_broll,
):
    mcp.tool()(tool_guard(_tool_fn))
del _tool_fn


def run_mcp_server(settings: Settings | None = None) -> None:
    """Inicia o servidor MCP em stdio."""
    configure_mcp(settings=settings)
    mcp.run(transport="stdio")


# Compatibilidade: alguns chamadores usam o nome ``settings`` para a função.
run_server = run_mcp_server

__all__ = [
    "apply_wallpaper_to_broll",
    "call_guarded",
    "cancel_job",
    "configure_mcp",
    "export_debug_logs",
    "export_timeline_fcpxml",
    "extract_news_brief_metadata",
    "generate_card_broll",
    "get_library_stats",
    "group_urls",
    "health_check",
    "ingest_music",
    "ingest_sfx",
    "ingest_urls",
    "job_manager",
    "list_card_types_and_effects",
    "list_entities",
    "mark_broll_used",
    "mark_music_used",
    "mark_sfx_used",
    "music_pipeline",
    "match_script_brolls",
    "mcp",
    "preview_card_broll",
    "repo",
    "run_mcp_server",
    "search_broll",
    "search_broll_batch",
    "search_engine",
    "search_music",
    "search_sfx",
    "settings",
    "sfx_pipeline",
    "tool_guard",
]
