"""Thread-safe in-memory upload job tracker (single-process, non-durable across restarts)."""

from __future__ import annotations

import re
import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path


class UploadJobStatus(StrEnum):
    """Real backend processing stages exposed to clients via polling."""

    QUEUED = "queued"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    INDEXING = "indexing"
    COMPLETED = "completed"
    FAILED = "failed"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def sanitize_upload_filename(raw_name: str | None) -> str:
    """Strip directory components and unsafe characters to prevent path traversal."""
    base = Path(raw_name or "").name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip(" .")
    return cleaned or "uploaded_document"


@dataclass
class UploadJob:
    """Tracked async ingestion job created by POST /api/rag/upload."""

    job_id: str
    filename: str
    file_size_bytes: int
    status: UploadJobStatus = UploadJobStatus.QUEUED
    chunks_created: int = 0
    error: str | None = None
    created_at: str = field(default_factory=_now_iso)
    updated_at: str = field(default_factory=_now_iso)


class UploadJobStore:
    """Single-process job registry. Does NOT survive server restarts."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, UploadJob] = {}

    def create(self, filename: str, file_size_bytes: int) -> UploadJob:
        job = UploadJob(
            job_id=f"job-{uuid.uuid4().hex[:12]}",
            filename=filename,
            file_size_bytes=file_size_bytes,
        )
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get(self, job_id: str) -> UploadJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_recent(self, limit: int = 50) -> list[UploadJob]:
        with self._lock:
            items = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
            return items[:limit]

    def update(
        self,
        job_id: str,
        *,
        status: UploadJobStatus,
        chunks_created: int | None = None,
        error: str | None = None,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = status
            if chunks_created is not None:
                job.chunks_created = chunks_created
            if error is not None:
                job.error = error
            job.updated_at = _now_iso()


_store = UploadJobStore()


def get_upload_job_store() -> UploadJobStore:
    return _store
