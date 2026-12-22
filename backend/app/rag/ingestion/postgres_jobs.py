"""Durable upload queue with expiring leases for worker recovery."""

import uuid

from psycopg.rows import dict_row

from app.core.config import Settings
from app.core.state_store import PostgresStateStore
from app.rag.ingestion.jobs import UploadJob, UploadJobStatus

_JOB_FIELDS = "job_id,filename,file_size_bytes,status,chunks_created,error,created_at,updated_at"


class PostgresUploadQueue:
    def __init__(self, settings: Settings) -> None:
        self._store = PostgresStateStore(settings, "upload-queue")
        self.namespace = settings.active_vector_namespace

    @staticmethod
    def _job(row: dict) -> UploadJob:
        return UploadJob(
            job_id=row["job_id"],
            filename=row["filename"],
            file_size_bytes=row["file_size_bytes"],
            status=UploadJobStatus(row["status"]),
            chunks_created=row["chunks_created"],
            error=row["error"],
            created_at=row["created_at"].isoformat(),
            updated_at=row["updated_at"].isoformat(),
        )

    def enqueue(self, filename: str, content: bytes) -> UploadJob:
        job_id = f"job-{uuid.uuid4().hex}"
        with self._store.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "INSERT INTO saarthi_upload_jobs "
                "(namespace,job_id,filename,file_size_bytes,content) "
                "VALUES (%s,%s,%s,%s,%s) RETURNING job_id,filename,file_size_bytes,status,"
                "chunks_created,error,created_at,updated_at",
                (self.namespace, job_id, filename, len(content), content),
            )
            return self._job(cur.fetchone())

    def get(self, job_id: str) -> UploadJob | None:
        with self._store.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT {_JOB_FIELDS} FROM saarthi_upload_jobs WHERE namespace=%s AND job_id=%s",
                (self.namespace, job_id),
            )
            row = cur.fetchone()
        return self._job(row) if row else None

    def list_recent(self) -> list[UploadJob]:
        with self._store.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT {_JOB_FIELDS} FROM saarthi_upload_jobs WHERE namespace=%s "
                "ORDER BY created_at DESC LIMIT 50",
                (self.namespace,),
            )
            return [self._job(row) for row in cur.fetchall()]

    def claim(self) -> tuple[UploadJob, bytes] | None:
        with self._store.connect() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "WITH next AS (SELECT job_id FROM saarthi_upload_jobs WHERE namespace=%s "
                "AND (status='queued' OR (status='indexing' AND lease_until < now())) "
                "ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1) "
                "UPDATE saarthi_upload_jobs j SET status='indexing', updated_at=now(), "
                "lease_until=now()+interval '30 minutes' FROM next "
                "WHERE j.namespace=%s AND j.job_id=next.job_id RETURNING j.*",
                (self.namespace, self.namespace),
            )
            row = cur.fetchone()
        return (self._job(row), bytes(row["content"])) if row else None

    def finish(self, job_id: str, *, chunks: int = 0, error: str | None = None) -> None:
        with self._store.connect() as conn:
            conn.execute(
                "UPDATE saarthi_upload_jobs SET status=%s,chunks_created=%s,error=%s,content=NULL,"
                "lease_until=NULL,updated_at=now() WHERE namespace=%s AND job_id=%s",
                ("failed" if error else "completed", chunks, error, self.namespace, job_id),
            )
