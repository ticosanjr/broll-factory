"""Fila assíncrona de ingestão com progresso rastreável por job."""

from __future__ import annotations

import inspect
import shutil
import tempfile
import threading
import uuid
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, Field

from broll_factory.cancellation import OperationCancelledError, check_cancelled
from broll_factory.db import RecipeRecord, normalize_tag
from broll_factory.extractors.news_meta import extract_news_metadata_from_url
from broll_factory.extractors.web import WebCaptureResult, WebSessionConfig
from broll_factory.logging_utils import log_event
from broll_factory.media.ffmpeg import FitMode, VideoLookEffect, VideoTransitionEffect
from broll_factory.pipeline.ingest import (
    IngestPipeline,
    UrlGroupItem,
    classify_url,
    group_urls_for_ingest,
    should_dedup_by_anchor,
)
from broll_factory.pipeline.recipes import (
    IngestRecipe,
    apply_recipe_to_ingest_kwargs,
    resolve_recipe,
)
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.pipeline.tagging import infer_smart_tags
from broll_factory.render.cards import render_card
from broll_factory.render.renderer import (
    RenderOptions,
    SiteRenderConfig,
    reuse_render_browser,
)
from broll_factory.render.styles_config import resolve_aspect_dimensions

JobStatus = Literal[
    "queued", "running", "cancelling", "cancelled", "completed", "failed"
]
JobKind = Literal["ingest_urls", "slice_entity", "ingest_sfx_folder"]


class JobRecord(BaseModel):
    """Estado de um job de ingestão (snapshot thread-safe)."""

    job_id: str
    kind: JobKind
    status: JobStatus
    total: int
    completed: int = 0
    progress_pct: float = 0.0
    created_ids: list[int] = Field(default_factory=list)
    errors: list[tuple[str, str, str]] = Field(default_factory=list)
    created_at: datetime
    finished_at: datetime | None = None
    current_item: str = ""
    current_stage: str = ""
    reused_ids: list[int] = Field(default_factory=list)
    skipped_count: int = 0
    started_at: datetime | None = None
    elapsed_sec: float = 0.0
    eta_sec: float | None = None
    cancel_requested: bool = False
    group_counts: dict[str, int] = Field(default_factory=dict)


def _take_pipeline_reused_ids(pipeline: object) -> list[int]:
    """Lê os IDs reutilizados da última ingestão (defensivo p/ fakes de teste)."""
    accessor = getattr(pipeline, "last_reused_ids", None)
    try:
        if callable(accessor):
            values: object = accessor()
        elif isinstance(accessor, (list, tuple)):
            values = list(accessor)
        else:
            return []
    except Exception:
        return []
    if not isinstance(values, (list, tuple)):
        return []
    return [int(value) for value in values]


def _accepts_keyword(fn: object, keyword: str) -> bool:
    """Detecta suporte ao kwarg opcional sem quebrar fakes legados."""
    try:
        signature = inspect.signature(cast(Any, fn))
    except (TypeError, ValueError):
        return False
    if keyword in signature.parameters:
        return True
    return any(
        parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in signature.parameters.values()
    )


def _item_dedup_key(
    item: UrlGroupItem, dedup_by_anchor: bool
) -> tuple[str, str, str]:
    anchored = bool(dedup_by_anchor and item.kind == "website" and item.anchor_key)
    return (
        item.kind,
        item.canonical_url,
        item.anchor_key if anchored else "",
    )


class JobManager:
    """Executa ingestões em background com progresso por item."""

    def __init__(
        self,
        pipeline: IngestPipeline,
        sfx_pipeline: SfxIngestPipeline | None = None,
        max_workers: int = 2,
        max_history: int = 200,
    ) -> None:
        if isinstance(max_workers, bool) or not (1 <= int(max_workers) <= 4):
            raise ValueError("max_workers deve estar entre 1 e 4")
        if isinstance(max_history, bool) or int(max_history) < 1:
            raise ValueError("max_history deve ser >= 1")
        self.max_history = int(max_history)
        self.pipeline = pipeline
        self.sfx_pipeline = sfx_pipeline
        self._executor = ThreadPoolExecutor(
            max_workers=int(max_workers), thread_name_prefix="broll-jobs"
        )
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._cancel_events: dict[str, threading.Event] = {}

    # -- internos -----------------------------------------------------------

    def _new_job(self, kind: JobKind, total: int) -> JobRecord:
        record = JobRecord(
            job_id=uuid.uuid4().hex,
            kind=kind,
            status="queued",
            total=int(total),
            completed=0,
            progress_pct=0.0,
            created_at=datetime.now(UTC),
        )
        with self._lock:
            self._jobs[record.job_id] = record
            self._cancel_events[record.job_id] = threading.Event()
            self._prune_history_locked()
        return record

    def _cancel_event_for(self, job_id: str) -> threading.Event:
        with self._lock:
            return self._cancel_events.setdefault(job_id, threading.Event())

    def _prune_history_locked(self) -> None:
        """Remove jobs finalizados mais antigos além de ``max_history`` (lock preso)."""
        while len(self._jobs) > self.max_history:
            oldest_finished = next(
                (
                    job_id
                    for job_id, job in self._jobs.items()
                    if job.status in ("completed", "failed", "cancelled")
                ),
                None,
            )
            if oldest_finished is None:
                return
            del self._jobs[oldest_finished]
            self._cancel_events.pop(oldest_finished, None)

    def _snapshot_locked(self, current: JobRecord) -> JobRecord:
        """Cópia com ``elapsed_sec``/``eta_sec`` derivados (lock já preso)."""
        snap = current.model_copy(deep=True)
        if snap.started_at is not None:
            end = snap.finished_at or datetime.now(UTC)
            snap.elapsed_sec = max(0.0, (end - snap.started_at).total_seconds())
            if snap.completed > 0 and snap.status in ("running", "cancelling"):
                remaining = max(0, snap.total - snap.completed)
                snap.eta_sec = round(
                    snap.elapsed_sec / snap.completed * remaining, 1
                )
            else:
                snap.eta_sec = None
        return snap

    def _snapshot(self, record: JobRecord) -> JobRecord:
        with self._lock:
            current = self._jobs.get(record.job_id, record)
            return self._snapshot_locked(current)

    def _set_running(self, job_id: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None and current.status == "queued":
                current.status = "running"
                if current.started_at is None:
                    current.started_at = datetime.now(UTC)

    def _set_current(self, job_id: str, current_item: str, current_stage: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.current_item = str(current_item)
            current.current_stage = str(current_stage)

    def _set_group_counts(self, job_id: str, group_counts: dict[str, int]) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None:
                current.group_counts = dict(group_counts)

    def _advance(
        self,
        job_id: str,
        *,
        created_ids: Sequence[int] = (),
        reused_ids: Sequence[int] = (),
        error: tuple[str, str, str] | None = None,
        current_item: str = "",
        current_stage: str = "",
        skipped_count: int = 0,
    ) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.completed += 1
            current.created_ids.extend(int(item) for item in created_ids)
            current.reused_ids.extend(int(item) for item in reused_ids)
            current.skipped_count += int(skipped_count)
            if current_item:
                current.current_item = str(current_item)
            if current_stage:
                current.current_stage = str(current_stage)
            if error is not None:
                current.errors.append(error)
            current.progress_pct = (
                round((current.completed / current.total) * 100.0, 1)
                if current.total > 0
                else 100.0
            )

    def _finish(
        self,
        job_id: str,
        status: JobStatus,
        *,
        details: dict[str, object] | None = None,
    ) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.status = status
            current.finished_at = datetime.now(UTC)
            if current.total > 0:
                current.progress_pct = round(
                    (current.completed / current.total) * 100.0, 1
                )
            self._cancel_events.pop(job_id, None)
            self._prune_history_locked()
        log_by_status: dict[str, tuple[str, str]] = {
            "completed": ("INFO", "job_completed"),
            "failed": ("ERROR", "job_failed"),
            "cancelled": ("WARNING", "job_cancelled"),
        }
        log_spec = log_by_status.get(str(status))
        if log_spec is not None:
            log_event(
                log_spec[0],
                "jobs",
                log_spec[1],
                f"job {job_id} {status}",
                job_id=job_id,
                stage=str(status),
                details=details,
            )

    def _finish_cancelled(self, job_id: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None:
                current.current_stage = "cancelado"
                current.cancel_requested = True
        self._finish(job_id, "cancelled")

    def _custom_recipes(self) -> list[RecipeRecord]:
        repo_obj = getattr(self.pipeline, "repo", None)
        lister = getattr(repo_obj, "list_custom_recipes", None)
        if not callable(lister):
            return []
        return list(lister())

    @staticmethod
    def _recipe_slug_for_url(
        url: str,
        default_recipe: str | None,
        url_recipes: dict[str, str] | None,
    ) -> str | None:
        if url_recipes and url in url_recipes:
            return url_recipes[url]
        return default_recipe

    def _ingest_news_card_recipe(
        self,
        url: str,
        recipe: IngestRecipe,
        extra_tags: Sequence[str],
        cancel_event: threading.Event | None,
    ) -> list[Any]:
        check_cancelled(cancel_event, "news_card")
        metadata = extract_news_metadata_from_url(url)
        payload: dict[str, object] = {
            "source_name": metadata.source_name or metadata.domain,
            "headline": metadata.headline,
            "category": metadata.category,
            "published_at": metadata.published_at,
            "summary": metadata.summary,
            "key_points": list(metadata.key_points),
            "source_domain": metadata.domain,
            "image_data_uri": metadata.image_url,
            "alpha": False,
        }
        settings_obj = getattr(self.pipeline, "settings", None)
        if settings_obj is None:
            raise RuntimeError(
                "pipeline sem settings para executar receita site_news_card"
            )
        duration = float(cast(float, recipe.config.get("duration_sec", 5.0)))
        fps = int(cast(int, recipe.config.get("fps", 30)))
        aspect_preset = cast(
            Any, str(recipe.config.get("aspect_preset", "landscape_16_9"))
        )
        alpha = bool(recipe.config.get("alpha", False))
        width, height = resolve_aspect_dimensions(aspect_preset)
        tmp_root = Path(
            getattr(settings_obj, "tmp_dir", None)
            or (Path(settings_obj.data_dir) / "tmp")
        )
        tmp_root.mkdir(parents=True, exist_ok=True)
        work_dir = Path(
            tempfile.mkdtemp(prefix="news-card-", dir=str(tmp_root))
        )
        try:
            alpha_format = str(
                getattr(settings_obj, "default_alpha_format", "mov")
            )
            suffix = f".{alpha_format}" if alpha else ".mp4"
            temp_output = work_dir / f"news_card{suffix}"
            render_card(
                "news_brief",
                payload,
                temp_output,
                RenderOptions(
                    width=width,
                    height=height,
                    duration_sec=duration,
                    fps=fps,
                    alpha=alpha,
                    alpha_format=cast(Any, alpha_format),
                    encoder=getattr(settings_obj, "video_encoder", "auto"),
                ),
                aspect_preset=aspect_preset,
                wallpapers_dir=getattr(settings_obj, "wallpapers_dir", None),
            )
            uso_tag = "uso:alpha" if alpha else "uso:fullscreen"
            base_tags = list(
                dict.fromkeys(["tipo:news", uso_tag, *list(extra_tags)])
            )
            tags = list(
                dict.fromkeys(
                    [
                        *infer_smart_tags(
                            media_type="video",
                            title=metadata.headline,
                            description=metadata.summary,
                            source_url=url,
                            source_type="news_brief",
                            file_path=temp_output,
                            width=width,
                            height=height,
                            has_alpha=alpha,
                            duration_sec=duration,
                        ),
                        *base_tags,
                    ]
                )
            )
            registrar = getattr(self.pipeline, "_register_file", None)
            if not callable(registrar):
                raise RuntimeError(
                    "pipeline não suporta _register_file para recipe site_news_card"
                )
            record = cast(Any, registrar)(
                temp_file=temp_output,
                stem_hint="news_card",
                source_url=url,
                source_type="news_brief",
                title=metadata.headline or url,
                tags=tags,
            )
            return [record]
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    # -- submissões -----------------------------------------------------------

    def submit_ingest_urls(
        self,
        urls: Sequence[str],
        extra_tags: Sequence[str] = (),
        alpha: bool = False,
        include_ken_burns: bool = False,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        slice_long_videos: bool = False,
        clips_per_video: int = 5,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
        default_recipe: str | None = None,
        url_recipes: dict[str, str] | None = None,
    ) -> JobRecord:
        url_list = [str(url) for url in urls]
        if not url_list:
            raise ValueError("urls não pode ser vazia")
        validated_tags = [normalize_tag(tag) for tag in extra_tags]
        custom_recipes = self._custom_recipes()
        resolved_default = (
            str(default_recipe).strip() if default_recipe is not None else None
        )
        if resolved_default:
            resolve_recipe(resolved_default, custom_recipes)
        else:
            resolved_default = None
        cleaned_url_recipes: dict[str, str] = {}
        for raw_url, raw_slug in (url_recipes or {}).items():
            slug = str(raw_slug or "").strip()
            if not slug:
                continue
            resolve_recipe(slug, custom_recipes)
            cleaned_url_recipes[str(raw_url)] = slug
        record = self._new_job("ingest_urls", len(url_list))
        self._executor.submit(
            self._run_ingest_urls,
            record.job_id,
            url_list,
            validated_tags,
            bool(alpha),
            bool(include_ken_burns),
            fit_mode,
            site_config,
            bool(slice_long_videos),
            int(clips_per_video),
            look_effect,
            transition_effect,
            resolved_default,
            cleaned_url_recipes or None,
        )
        return self._snapshot(record)

    def _run_ingest_urls(
        self,
        job_id: str,
        urls: list[str],
        extra_tags: list[str],
        alpha: bool,
        include_ken_burns: bool,
        fit_mode: FitMode = "auto",
        site_config: SiteRenderConfig | None = None,
        slice_long_videos: bool = False,
        clips_per_video: int = 5,
        look_effect: VideoLookEffect = "none",
        transition_effect: VideoTransitionEffect = "none",
        default_recipe: str | None = None,
        url_recipes: dict[str, str] | None = None,
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        log_event(
            "INFO",
            "jobs",
            "job_started",
            f"job de ingestão iniciado ({len(urls)} urls)",
            job_id=job_id,
            stage="processando",
            details={"kind": "ingest_urls", "total": int(len(urls))},
        )
        resolved_site_config: SiteRenderConfig = (
            site_config
            if site_config is not None
            else SiteRenderConfig(
                duration_sec=float(
                    getattr(
                        getattr(self.pipeline, "settings", None),
                        "site_default_duration_sec",
                        10.0,
                    )
                )
            )
        )
        pipeline_settings = getattr(self.pipeline, "settings", None)
        resolved_session = (
            WebSessionConfig.from_settings(pipeline_settings)
            if pipeline_settings is not None
            else WebSessionConfig()
        )
        custom_recipes = self._custom_recipes()

        def _should_precapture_website(url_value: str) -> bool:
            slug = self._recipe_slug_for_url(
                url_value, default_recipe, url_recipes
            )
            if not slug:
                return True
            recipe = resolve_recipe(slug, custom_recipes)
            if recipe.config.get("news_card") or slug == "site_news_card":
                return False
            recipe_viewport = recipe.config.get("viewport_mode")
            return not (
                recipe_viewport is not None
                and str(recipe_viewport) != resolved_site_config.viewport_mode
            )

        plan = None
        items_by_index: dict[int, UrlGroupItem] = {}
        try:
            plan = group_urls_for_ingest(
                urls,
                repo=getattr(self.pipeline, "repo", None),
                site_config=resolved_site_config,
            )
            items_by_index = {
                item.index: item
                for bucket in plan.groups
                for item in bucket.items
            }
            self._set_group_counts(
                job_id,
                {
                    bucket.kind: int(bucket.total)
                    for bucket in plan.groups
                    if bucket.total > 0
                },
            )
        except Exception:
            plan = None
            items_by_index = {}
        if plan is not None:
            precapture_urls = [
                urls[item.index]
                for item in items_by_index.values()
                if item.action == "create"
                and item.kind == "website"
                and _should_precapture_website(urls[item.index])
            ]
        else:
            precapture_urls = [
                url for url in urls if _should_precapture_website(url)
            ]
        precapture_dir: Path | None = None
        precaptured: dict[str, WebCaptureResult | Exception] = {}
        try:
            check_cancelled(cancel_event, "job_precapture")
            tmp_root = Path(
                getattr(self.pipeline.settings, "tmp_dir", None)
                or (self.pipeline.settings.data_dir / "tmp")
            )
            tmp_root.mkdir(parents=True, exist_ok=True)
            precapture_dir = Path(
                tempfile.mkdtemp(prefix="jobs-precapture-", dir=str(tmp_root))
            )
            pre_capture_fn = getattr(self.pipeline, "pre_capture_websites", None)
            if callable(pre_capture_fn):
                precaptured = pre_capture_fn(
                    precapture_urls,
                    precapture_dir,
                    site_config=resolved_site_config,
                    web_session=resolved_session,
                    cancel_event=cancel_event,
                )
        except OperationCancelledError:
            self._finish_cancelled(job_id)
            return
        except Exception:
            precaptured = {}
        dedup_by_anchor = should_dedup_by_anchor(resolved_site_config)
        owner_asset_by_key: dict[tuple[str, str, str], int] = {}
        extracted_media_pages: set[str] = set()
        accepts_extracted_pages = _accepts_keyword(
            self.pipeline.ingest_url, "_extracted_media_pages"
        )
        cancelled = False
        try:
            with reuse_render_browser():
                for index, url in enumerate(urls):
                    item = items_by_index.get(index)
                    try:
                        check_cancelled(cancel_event, "job_item")
                        if (
                            item is not None
                            and item.action == "reuse_db"
                            and item.existing_asset_id is not None
                        ):
                            log_event(
                                "INFO",
                                "jobs",
                                "job_item_reused",
                                f"item reutilizado do banco: {url}",
                                job_id=job_id,
                                url=url,
                                canonical_url=item.canonical_url,
                                stage="reutilizado",
                                details={
                                    "asset_id": int(item.existing_asset_id),
                                    "reason": "reuse_db",
                                    "kind": item.kind,
                                    "dedup_mode": resolved_site_config.dedup_mode,
                                },
                            )
                            self._advance(
                                job_id,
                                reused_ids=[int(item.existing_asset_id)],
                                current_item=url,
                                current_stage="reutilizado",
                            )
                            continue
                        if item is not None and item.action == "dedup_batch":
                            owner_key = _item_dedup_key(item, dedup_by_anchor)
                            owner_id = owner_asset_by_key.get(
                                owner_key, item.existing_asset_id
                            )
                            log_event(
                                "INFO",
                                "jobs",
                                "job_item_deduped",
                                f"item deduplicado no lote: {url}",
                                job_id=job_id,
                                url=url,
                                canonical_url=item.canonical_url,
                                stage="reutilizado",
                                details={
                                    "asset_id": (
                                        int(owner_id) if owner_id is not None else None
                                    ),
                                    "reason": "dedup_batch",
                                    "dedup_mode": resolved_site_config.dedup_mode,
                                    "kind": item.kind,
                                },
                            )
                            self._advance(
                                job_id,
                                reused_ids=[int(owner_id)] if owner_id else [],
                                current_item=url,
                                current_stage="reutilizado",
                                skipped_count=1,
                            )
                            continue
                        self._set_current(job_id, url, "processando")
                        precaptured_for_url: WebCaptureResult | Exception | None = None
                        try:
                            if classify_url(url) == "website":
                                precaptured_for_url = precaptured.get(url)
                        except ValueError:
                            precaptured_for_url = None
                        recipe_slug = self._recipe_slug_for_url(
                            url, default_recipe, url_recipes
                        )
                        recipe_obj = (
                            resolve_recipe(recipe_slug, custom_recipes)
                            if recipe_slug
                            else None
                        )
                        if recipe_obj is not None and (
                            recipe_slug == "site_news_card"
                            or bool(recipe_obj.config.get("news_card"))
                        ):
                            records = self._ingest_news_card_recipe(
                                url, recipe_obj, extra_tags, cancel_event
                            )
                        elif recipe_obj is not None:
                            base_kwargs: dict[str, object] = {
                                "extra_tags": extra_tags,
                                "alpha": alpha,
                                "include_ken_burns": include_ken_burns,
                                "fit_mode": fit_mode,
                                "site_config": resolved_site_config,
                                "web_session": resolved_session,
                                "slice_long_videos": bool(slice_long_videos),
                                "clips_per_video": int(clips_per_video),
                                "cancel_event": cancel_event,
                                "look_effect": look_effect,
                                "transition_effect": transition_effect,
                                "_precaptured": precaptured_for_url,
                            }
                            applied = apply_recipe_to_ingest_kwargs(
                                recipe_obj,
                                base_kwargs,
                                resolved_site_config,
                                custom_recipes=custom_recipes,
                            )
                            if accepts_extracted_pages:
                                applied["_extracted_media_pages"] = (
                                    extracted_media_pages
                                )
                            records = cast(Any, self.pipeline.ingest_url)(
                                url, **applied
                            )
                        else:
                            ingest_kwargs: dict[str, object] = {
                                "extra_tags": extra_tags,
                                "alpha": alpha,
                                "include_ken_burns": include_ken_burns,
                                "fit_mode": fit_mode,
                                "site_config": resolved_site_config,
                                "web_session": resolved_session,
                                "slice_long_videos": bool(slice_long_videos),
                                "clips_per_video": int(clips_per_video),
                                "cancel_event": cancel_event,
                                "look_effect": look_effect,
                                "transition_effect": transition_effect,
                                "_precaptured": precaptured_for_url,
                            }
                            if accepts_extracted_pages:
                                ingest_kwargs["_extracted_media_pages"] = (
                                    extracted_media_pages
                                )
                            records = cast(Any, self.pipeline.ingest_url)(
                                url, **ingest_kwargs
                            )
                        reused_ids = _take_pipeline_reused_ids(self.pipeline)
                        reused_set = set(reused_ids)
                        created_ids = [
                            int(record.id)
                            for record in records
                            if int(record.id) not in reused_set
                        ]
                        if item is not None:
                            owner_candidate = (
                                created_ids[0]
                                if created_ids
                                else (
                                    reused_ids[0]
                                    if reused_ids
                                    else item.existing_asset_id
                                )
                            )
                            if owner_candidate:
                                owner_asset_by_key[
                                    _item_dedup_key(item, dedup_by_anchor)
                                ] = int(owner_candidate)
                        log_event(
                            "INFO",
                            "jobs",
                            "job_item_created",
                            f"item processado: {url}",
                            job_id=job_id,
                            url=url,
                            canonical_url=item.canonical_url if item is not None else None,
                            stage="processando",
                            details={
                                "created_ids": created_ids,
                                "reused_ids": reused_ids,
                                "kind": item.kind if item is not None else "",
                                "dedup_mode": resolved_site_config.dedup_mode,
                            },
                        )
                        self._advance(
                            job_id,
                            created_ids=created_ids,
                            reused_ids=reused_ids,
                            current_item=url,
                            current_stage="processando",
                        )
                    except OperationCancelledError:
                        raise
                    except Exception as exc:
                        log_event(
                            "ERROR",
                            "jobs",
                            "job_item_error",
                            f"erro no item {url}: {exc}",
                            job_id=job_id,
                            url=url,
                            canonical_url=(
                                item.canonical_url if item is not None else None
                            ),
                            stage="erro",
                            details={
                                "error_type": type(exc).__name__,
                                "error": str(exc),
                            },
                        )
                        self._advance(
                            job_id,
                            error=(url, type(exc).__name__, str(exc)),
                            current_item=url,
                            current_stage="erro",
                        )
        except OperationCancelledError:
            cancelled = True
        except Exception:
            self._finish(job_id, "failed")
            return
        finally:
            if precapture_dir is not None:
                shutil.rmtree(precapture_dir, ignore_errors=True)
        if cancelled:
            self._finish_cancelled(job_id)
            return
        completed_snapshot = self.get_job(job_id)
        finish_details: dict[str, object] = {
            "dedup_mode": resolved_site_config.dedup_mode,
        }
        if completed_snapshot is not None:
            finish_details.update(
                {
                    "created": len(completed_snapshot.created_ids),
                    "reused": len(completed_snapshot.reused_ids),
                    "skipped": int(completed_snapshot.skipped_count),
                    "errors": len(completed_snapshot.errors),
                }
            )
        self._finish(job_id, "completed", details=finish_details)

    def submit_slice_entity(
        self,
        url_or_path: str,
        entity_slug: str,
        max_clips: int = 30,
        auto_approve: bool = False,
        fit_mode: FitMode = "auto",
    ) -> JobRecord:
        normalize_tag(f"ent:{entity_slug}")
        record = self._new_job("slice_entity", 1)
        self._executor.submit(
            self._run_slice_entity,
            record.job_id,
            str(url_or_path),
            str(entity_slug),
            int(max_clips),
            bool(auto_approve),
            fit_mode,
        )
        return self._snapshot(record)

    def _run_slice_entity(
        self,
        job_id: str,
        url_or_path: str,
        entity_slug: str,
        max_clips: int,
        auto_approve: bool,
        fit_mode: FitMode = "auto",
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        log_event(
            "INFO",
            "jobs",
            "job_started",
            "job de fatiamento iniciado",
            job_id=job_id,
            stage="processando",
            details={"kind": "slice_entity", "total": 1},
        )
        self._set_current(job_id, str(url_or_path), "processando")
        try:
            records = self.pipeline.ingest_entity_video(
                url_or_path,
                entity_slug,
                max_clips=max_clips,
                auto_approve=auto_approve,
                fit_mode=fit_mode,
                cancel_event=cancel_event,
            )
            self._advance(
                job_id,
                created_ids=[int(record.id) for record in records],
                current_item=str(url_or_path),
                current_stage="processando",
            )
        except OperationCancelledError:
            self._finish_cancelled(job_id)
            return
        except Exception as exc:
            self._advance(
                job_id,
                error=(url_or_path, type(exc).__name__, str(exc)),
                current_item=str(url_or_path),
                current_stage="erro",
            )
            self._finish(job_id, "failed")
            return
        self._finish(job_id, "completed")

    def submit_ingest_sfx_folder(
        self,
        folder_path: str | Path,
        extra_tags: Sequence[str] = (),
        auto_approve: bool = False,
        recursive: bool = True,
    ) -> JobRecord:
        if self.sfx_pipeline is None:
            raise ValueError("sfx_pipeline não configurado no JobManager")
        folder = Path(folder_path)
        if not folder.exists():
            raise FileNotFoundError(f"pasta de SFX não encontrada: {folder}")
        if not folder.is_dir():
            raise NotADirectoryError(f"o caminho não é um diretório: {folder}")
        validated_tags = [normalize_tag(tag) for tag in extra_tags]
        from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS

        if recursive:
            candidates = sorted(folder.rglob("*"), key=lambda item: str(item))
        else:
            candidates = sorted(folder.iterdir(), key=lambda item: str(item))
        total = sum(
            1
            for candidate in candidates
            if candidate.is_file()
            and candidate.suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS
        )
        record = self._new_job("ingest_sfx_folder", max(1, total))
        self._executor.submit(
            self._run_ingest_sfx_folder,
            record.job_id,
            folder,
            validated_tags,
            bool(auto_approve),
            bool(recursive),
            int(total),
        )
        return self._snapshot(record)

    def _run_ingest_sfx_folder(
        self,
        job_id: str,
        folder: Path,
        extra_tags: list[str],
        auto_approve: bool,
        recursive: bool,
        total_files: int,
    ) -> None:
        cancel_event = self._cancel_event_for(job_id)
        try:
            check_cancelled(cancel_event, "job_start")
        except OperationCancelledError:
            self._finish(job_id, "cancelled")
            return
        self._set_running(job_id)
        running_snapshot = self.get_job(job_id)
        if running_snapshot is not None and running_snapshot.status == "cancelled":
            return
        assert self.sfx_pipeline is not None
        try:
            from broll_factory.media.audio import SUPPORTED_AUDIO_EXTENSIONS

            if recursive:
                candidates = sorted(folder.rglob("*"), key=lambda item: str(item))
            else:
                candidates = sorted(folder.iterdir(), key=lambda item: str(item))
            files = [
                candidate
                for candidate in candidates
                if candidate.is_file()
                and candidate.suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS
            ]
        except Exception as exc:
            self._advance(
                job_id, error=(str(folder), type(exc).__name__, str(exc))
            )
            self._finish(job_id, "failed")
            return
        if not files:
            with self._lock:
                current = self._jobs.get(job_id)
                if current is not None:
                    current.total = 0
                    current.completed = 0
                    current.progress_pct = 100.0
            self._finish(job_id, "completed")
            return
        _ = total_files  # contagem do submit; o loop avança por arquivo real
        for file_path in files:
            try:
                check_cancelled(cancel_event, "job_item")
                self._set_current(job_id, str(file_path), "processando")
                record = self.sfx_pipeline.ingest_file(
                    file_path,
                    extra_tags=extra_tags,
                    auto_approve=auto_approve,
                )
                self._advance(job_id, created_ids=[int(record.id)])
            except OperationCancelledError:
                self._finish_cancelled(job_id)
                return
            except Exception as exc:
                self._advance(
                    job_id,
                    error=(str(file_path), type(exc).__name__, str(exc)),
                )
        self._finish(job_id, "completed")

    # -- consulta / ciclo de vida -----------------------------------------------

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            current = self._jobs.get(str(job_id))
            if current is None:
                return None
            return self._snapshot_locked(current)

    def list_jobs(self, limit: int = 20) -> list[JobRecord]:
        if int(limit) < 0:
            raise ValueError("limit deve ser >= 0")
        with self._lock:
            jobs = list(self._jobs.values())
        jobs.reverse()
        return [self._snapshot(job) for job in jobs[: int(limit)]]

    def cancel_job(self, job_id: str) -> JobRecord | None:
        """Cancela um job (queued→cancelled imediato; running→cancelling cooperativo)."""
        resolved_id = str(job_id)
        with self._lock:
            current = self._jobs.get(resolved_id)
            if current is None:
                return None
            if current.status in ("completed", "failed", "cancelled"):
                return self._snapshot_locked(current)
            event = self._cancel_events.setdefault(resolved_id, threading.Event())
            event.set()
            current.cancel_requested = True
            immediate = current.status == "queued"
            if immediate:
                current.status = "cancelled"
                current.finished_at = datetime.now(UTC)
                current.current_stage = "cancelado"
            elif current.status == "running":
                current.status = "cancelling"
                current.current_stage = "cancelando"
            snapshot = self._snapshot_locked(current)
        log_event(
            "WARNING",
            "jobs",
            "job_cancelled" if immediate else "job_cancel_requested",
            f"cancelamento solicitado para o job {resolved_id}",
            job_id=resolved_id,
            stage="cancelado" if immediate else "cancelando",
        )
        return snapshot

    def shutdown(self, wait: bool = False) -> None:
        self._executor.shutdown(wait=bool(wait))


__all__ = [
    "JobKind",
    "JobManager",
    "JobRecord",
    "JobStatus",
]
