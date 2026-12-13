"""Servidor MCP (stdio) do broll-factory para editores semi-automáticos."""

from __future__ import annotations

from typing import Any

try:
    from mcp.server.fastmcp import FastMCP  # type: ignore[attr-defined]
except ImportError:  # mcp >= 2 renomeou FastMCP para MCPServer
    from mcp.server.mcpserver import MCPServer as FastMCP

from broll_factory.config import Settings
from broll_factory.db import AssetRecord, AssetRepository
from broll_factory.pipeline.ingest import BatchIngestReport, IngestPipeline
from broll_factory.pipeline.matcher import (
    group_cues_into_windows,
    match_cues,
    parse_srt,
)
from broll_factory.search.embedder import (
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


class _Context:
    def __init__(
        self,
        resolved_settings: Settings,
        resolved_repo: AssetRepository,
        resolved_engine: SemanticSearchEngine,
        resolved_pipeline: IngestPipeline,
    ) -> None:
        self.settings = resolved_settings
        self.repo = resolved_repo
        self.search_engine = resolved_engine
        self.pipeline = resolved_pipeline


def configure_mcp(
    settings: Settings | None = None,
    repo: AssetRepository | None = None,
    search_engine: SemanticSearchEngine | None = None,
    pipeline: IngestPipeline | None = None,
    embedder: Embedder | None = None,
) -> _Context:
    """Configura as dependências globais usadas pelas tools (injeção de teste)."""
    globals()["settings"] = settings
    globals()["repo"] = repo
    globals()["search_engine"] = search_engine
    globals()["pipeline"] = pipeline
    globals()["embedder"] = embedder
    return _resolve_context()


def _resolve_context() -> _Context:
    global settings, repo, search_engine, pipeline, embedder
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
    settings = resolved_settings
    repo = resolved_repo
    search_engine = resolved_engine
    pipeline = resolved_pipeline
    embedder = resolved_embedder
    return _Context(resolved_settings, resolved_repo, resolved_engine, resolved_pipeline)


def _asset_to_dict(asset: Any) -> dict[str, object]:
    if isinstance(asset, dict):
        return {
            "id": asset.get("id", asset.get("asset_id")),
            "file_path": str(asset.get("file_path", "")),
            "duration_sec": float(asset.get("duration_sec", 0) or 0),
            "has_alpha": bool(asset.get("has_alpha", False)),
            "tags": list(asset.get("tags") or []),
            "status": asset.get("status"),
            "title": asset.get("title", ""),
            "use_count": asset.get("use_count", 0),
            "last_used_at": str(asset["last_used_at"]) if asset.get("last_used_at") else None,
        }
    if isinstance(asset, AssetRecord):
        return {
            "id": asset.id,
            "file_path": str(asset.file_path),
            "duration_sec": float(asset.duration_sec),
            "has_alpha": bool(asset.has_alpha),
            "tags": list(asset.tags),
            "status": asset.status,
            "title": asset.title,
            "use_count": int(asset.use_count),
            "last_used_at": asset.last_used_at.isoformat() if asset.last_used_at else None,
        }
    return {
        "id": getattr(asset, "id", getattr(asset, "asset_id", None)),
        "file_path": str(getattr(asset, "file_path", "")),
        "duration_sec": float(getattr(asset, "duration_sec", 0) or 0),
        "has_alpha": bool(getattr(asset, "has_alpha", False)),
        "tags": list(getattr(asset, "tags", []) or []),
        "status": getattr(asset, "status", None),
        "title": getattr(asset, "title", ""),
        "use_count": getattr(asset, "use_count", 0),
        "last_used_at": str(getattr(asset, "last_used_at", "") or "") or None,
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


mcp = FastMCP("broll-factory")


@mcp.tool()  # type: ignore[untyped-decorator]
def search_broll(
    query: str,
    tags: list[str] | None = None,
    prefer_tags: list[str] | None = None,
    min_score: float | None = None,
    limit: int = 5,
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
    )
    results: list[dict[str, object]] = []
    for hit in list(hits):
        mapped = _hit_to_dict(hit)
        if mapped is not None:
            results.append(mapped)
    return results


@mcp.tool()  # type: ignore[untyped-decorator]
def match_script_brolls(
    srt_content: str,
    min_score: float | None = None,
    min_window_sec: float = 2.0,
    max_window_sec: float = 8.0,
    allow_intra_video_reuse: bool = False,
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
    return plan.model_dump(mode="json")


@mcp.tool()  # type: ignore[untyped-decorator]
def mark_broll_used(asset_id: int) -> dict[str, object]:
    """Marca um B-roll como usado agora (anti-repetição)."""
    context = _resolve_context()
    record = context.repo.mark_used(int(asset_id))
    return _asset_to_dict(record)


@mcp.tool()  # type: ignore[untyped-decorator]
def ingest_urls(
    urls: list[str],
    extra_tags: list[str] | None = None,
    alpha: bool = False,
) -> dict[str, object]:
    """Ingere URLs (X, YouTube/Facebook, sites) para o inbox via pipeline."""
    context = _resolve_context()
    report = context.pipeline.ingest_urls_batch(
        list(urls), extra_tags=list(extra_tags or []), alpha=bool(alpha)
    )
    return _report_to_dict(report)


@mcp.tool()  # type: ignore[untyped-decorator]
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


def run_mcp_server(settings: Settings | None = None) -> None:
    """Inicia o servidor MCP em stdio."""
    configure_mcp(settings=settings)
    mcp.run(transport="stdio")


# Compatibilidade: alguns chamadores usam o nome ``settings`` para a função.
run_server = run_mcp_server

__all__ = [
    "configure_mcp",
    "ingest_urls",
    "list_entities",
    "match_script_brolls",
    "mark_broll_used",
    "mcp",
    "repo",
    "run_mcp_server",
    "search_broll",
    "search_engine",
    "settings",
]
