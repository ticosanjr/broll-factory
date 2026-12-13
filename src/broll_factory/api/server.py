"""API local FastAPI: assets, busca, ingestão, mídia e UI de aprovação."""

from __future__ import annotations

import asyncio
import contextlib
import mimetypes
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from broll_factory import __version__
from broll_factory.config import Settings
from broll_factory.db import (
    AssetNotFoundError,
    AssetRecord,
    AssetRepository,
    AssetStatus,
    DuplicateAssetError,
)
from broll_factory.pipeline.ingest import BatchIngestReport, IngestPipeline
from broll_factory.search.embedder import (
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
)

_STATIC_INDEX = Path(__file__).parent / "static" / "index.html"


class TagsUpdate(BaseModel):
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str
    tags: list[str] | None = None
    limit: int = 10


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

    @app.get("/", include_in_schema=False)
    async def root() -> FileResponse:
        return FileResponse(str(_STATIC_INDEX), media_type="text/html")

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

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
        try:
            return resolved_engine.search(
                body.query, tags=body.tags, limit=body.limit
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
    "SearchRequest",
    "TagsUpdate",
    "create_app",
]
