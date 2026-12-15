"""Fila assíncrona de ingestão com progresso rastreável por job."""

from __future__ import annotations

import shutil
import tempfile
import threading
import uuid
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from broll_factory.db import normalize_tag
from broll_factory.extractors.web import WebCaptureResult, WebSessionConfig
from broll_factory.media.ffmpeg import FitMode
from broll_factory.pipeline.ingest import IngestPipeline, classify_url
from broll_factory.pipeline.sfx import SfxIngestPipeline
from broll_factory.render.renderer import SiteRenderConfig

JobStatus = Literal["queued", "running", "completed", "failed"]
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
            self._prune_history_locked()
        return record

    def _prune_history_locked(self) -> None:
        """Remove jobs finalizados mais antigos além de ``max_history`` (lock preso)."""
        while len(self._jobs) > self.max_history:
            oldest_finished = next(
                (
                    job_id
                    for job_id, job in self._jobs.items()
                    if job.status in ("completed", "failed")
                ),
                None,
            )
            if oldest_finished is None:
                return
            del self._jobs[oldest_finished]

    def _snapshot(self, record: JobRecord) -> JobRecord:
        with self._lock:
            current = self._jobs.get(record.job_id, record)
            return current.model_copy(deep=True)

    def _set_running(self, job_id: str) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is not None and current.status == "queued":
                current.status = "running"

    def _advance(
        self,
        job_id: str,
        *,
        created_ids: Sequence[int] = (),
        error: tuple[str, str, str] | None = None,
    ) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            current.completed += 1
            current.created_ids.extend(int(item) for item in created_ids)
            if error is not None:
                current.errors.append(error)
            current.progress_pct = (
                round((current.completed / current.total) * 100.0, 1)
                if current.total > 0
                else 100.0
            )

    def _finish(self, job_id: str, status: JobStatus) -> None:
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
            self._prune_history_locked()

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
    ) -> JobRecord:
        url_list = [str(url) for url in urls]
        if not url_list:
            raise ValueError("urls não pode ser vazia")
        validated_tags = [normalize_tag(tag) for tag in extra_tags]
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
    ) -> None:
        self._set_running(job_id)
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
        precapture_dir: Path | None = None
        precaptured: dict[str, WebCaptureResult | Exception] = {}
        try:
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
                    urls,
                    precapture_dir,
                    site_config=resolved_site_config,
                    web_session=resolved_session,
                )
        except Exception:
            precaptured = {}
        try:
            for url in urls:
                try:
                    precaptured_for_url: WebCaptureResult | Exception | None = None
                    try:
                        if classify_url(url) == "website":
                            precaptured_for_url = precaptured.get(url)
                    except ValueError:
                        precaptured_for_url = None
                    records = self.pipeline.ingest_url(
                        url,
                        extra_tags=extra_tags,
                        alpha=alpha,
                        include_ken_burns=include_ken_burns,
                        fit_mode=fit_mode,
                        site_config=resolved_site_config,
                        web_session=resolved_session,
                        slice_long_videos=bool(slice_long_videos),
                        clips_per_video=int(clips_per_video),
                        _precaptured=precaptured_for_url,
                    )
                    self._advance(
                        job_id,
                        created_ids=[int(record.id) for record in records],
                    )
                except Exception as exc:
                    self._advance(
                        job_id, error=(url, type(exc).__name__, str(exc))
                    )
        except Exception:
            self._finish(job_id, "failed")
            return
        finally:
            if precapture_dir is not None:
                shutil.rmtree(precapture_dir, ignore_errors=True)
        self._finish(job_id, "completed")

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
        self._set_running(job_id)
        try:
            records = self.pipeline.ingest_entity_video(
                url_or_path,
                entity_slug,
                max_clips=max_clips,
                auto_approve=auto_approve,
                fit_mode=fit_mode,
            )
            self._advance(
                job_id, created_ids=[int(record.id) for record in records]
            )
        except Exception as exc:
            self._advance(
                job_id,
                error=(url_or_path, type(exc).__name__, str(exc)),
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
        self._set_running(job_id)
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
                record = self.sfx_pipeline.ingest_file(
                    file_path,
                    extra_tags=extra_tags,
                    auto_approve=auto_approve,
                )
                self._advance(job_id, created_ids=[int(record.id)])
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
            return current.model_copy(deep=True) if current is not None else None

    def list_jobs(self, limit: int = 20) -> list[JobRecord]:
        if int(limit) < 0:
            raise ValueError("limit deve ser >= 0")
        with self._lock:
            jobs = list(self._jobs.values())
        jobs.reverse()
        return [job.model_copy(deep=True) for job in jobs[: int(limit)]]

    def shutdown(self, wait: bool = False) -> None:
        self._executor.shutdown(wait=bool(wait))


__all__ = [
    "JobKind",
    "JobManager",
    "JobRecord",
    "JobStatus",
]
