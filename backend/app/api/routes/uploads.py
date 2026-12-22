"""Async multipart document upload and job-status routes (no Redis/Celery required)."""

from __future__ import annotations

import logging
import secrets
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Header,
    HTTPException,
    UploadFile,
    status,
)
from psycopg import Error as DatabaseError
from pydantic import BaseModel

from app.api.dependencies import SettingsDep
from app.core.auth import CurrentUserDep, require_operator
from app.core.config import Settings
from app.rag.ingestion.jobs import (
    UploadJob,
    UploadJobStatus,
    get_upload_job_store,
    sanitize_upload_filename,
)
from app.rag.ingestion.loaders import SUPPORTED_EXTENSIONS, DocumentLoadError
from app.rag.ingestion.postgres_jobs import PostgresUploadQueue
from app.rag.service import build_ingestion_pipeline
from app.rag.vector_store.base import VectorStoreError

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/rag", tags=["rag-uploads"], dependencies=[Depends(require_operator)]
)


class UploadJobSchema(BaseModel):
    job_id: str
    filename: str
    file_size_bytes: int
    status: str
    chunks_created: int
    error: str | None = None
    created_at: str
    updated_at: str


def _to_schema(job: UploadJob) -> UploadJobSchema:
    return UploadJobSchema(
        job_id=job.job_id,
        filename=job.filename,
        file_size_bytes=job.file_size_bytes,
        status=job.status.value,
        chunks_created=job.chunks_created,
        error=job.error,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _verify_upload_access(settings: Settings, x_admin_api_key: str | None) -> None:
    if settings.demo_mode or settings.app_env == "development":
        return
    configured = settings.rag_admin_api_key.get_secret_value() if settings.rag_admin_api_key else ""
    if (
        not configured
        or not x_admin_api_key
        or not secrets.compare_digest(x_admin_api_key, configured)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing admin API key.",
        )


def _process_upload_job(
    job_id: str, file_path: Path, upload_root: Path, settings: Settings
) -> None:
    store = get_upload_job_store()
    try:
        store.update(job_id, status=UploadJobStatus.EXTRACTING)
        if settings.demo_mode:
            from app.demo.environment import DEMO_NAMESPACE, get_demo_environment
            from app.rag.chunking.fixed_chunker import FixedSizeChunker
            from app.rag.ingestion.pipeline import IngestionPipeline
            from app.rag.retrieval.bm25_retriever import BM25Retriever
            from app.rag.retrieval.dense_retriever import DenseRetriever
            from app.rag.retrieval.hybrid_retriever import HybridRetriever

            demo = get_demo_environment()
            store.update(job_id, status=UploadJobStatus.CHUNKING)
            pipeline = IngestionPipeline(
                chunker=FixedSizeChunker(chunk_size_tokens=200, overlap_tokens=30),
                embedder=demo.embedder,
                vector_store=demo.vector_store,
                chunk_store=demo.chunk_store,
                namespace=DEMO_NAMESPACE,
                manifest_path=demo.manifest_path,
            )
            store.update(job_id, status=UploadJobStatus.INDEXING)
            report = pipeline.ingest_file(file_path, input_root=upload_root, force=True)
            if report.documents_failed > 0:
                err = report.results[0].error or "Failed to ingest uploaded document."
                store.update(job_id, status=UploadJobStatus.FAILED, error=err)
                return

            # Rebuild in-memory BM25 index so dropped docs are immediately searchable.
            dense = DenseRetriever(
                embedder=demo.embedder,
                vector_store=demo.vector_store,
                chunk_store=demo.chunk_store,
                namespace=DEMO_NAMESPACE,
                default_top_k=5,
            )
            bm25 = BM25Retriever.from_chunk_store(demo.chunk_store, default_top_k=5)
            demo.retriever = HybridRetriever(
                dense_retriever=dense,
                bm25_retriever=bm25,
                reranker=None,
                rrf_k=60,
                candidate_pool_size=10,
                default_top_k=5,
            )
            store.update(
                job_id,
                status=UploadJobStatus.COMPLETED,
                chunks_created=report.chunks_generated,
            )
            return

        store.update(job_id, status=UploadJobStatus.INDEXING)
        pipeline = build_ingestion_pipeline(settings)
        report = pipeline.ingest_file(file_path, input_root=upload_root, force=True)
        if report.documents_failed > 0:
            err = report.results[0].error or "Failed to ingest document."
            store.update(job_id, status=UploadJobStatus.FAILED, error=err)
            return
        store.update(
            job_id,
            status=UploadJobStatus.COMPLETED,
            chunks_created=report.chunks_generated,
        )
    except (DocumentLoadError, VectorStoreError) as exc:
        logger.warning("Upload job %s failed: %s", job_id, exc)
        store.update(job_id, status=UploadJobStatus.FAILED, error=str(exc))
    except Exception as exc:  # noqa: BLE001 — record failure cleanly
        logger.exception("Unexpected error in upload job %s", job_id)
        store.update(job_id, status=UploadJobStatus.FAILED, error=type(exc).__name__)


@router.post(
    "/upload",
    response_model=UploadJobSchema,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload document and enqueue background ingestion",
)
async def upload_document(
    background_tasks: BackgroundTasks,
    settings: SettingsDep,
    _user: CurrentUserDep,
    file: Annotated[UploadFile, File()],
    x_admin_api_key: str | None = Header(default=None),
) -> UploadJobSchema:
    """Accept a single PDF/TXT/MD file safely and process it in the background."""
    _verify_upload_access(settings, x_admin_api_key)

    safe_name = sanitize_upload_filename(file.filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    max_bytes = settings.rag_max_file_size_mb * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.rag_max_file_size_mb} MB.",
        )

    if settings.state_database_url:
        try:
            return _to_schema(PostgresUploadQueue(settings).enqueue(safe_name, content))
        except DatabaseError as exc:
            raise HTTPException(status_code=503, detail="Upload queue unavailable.") from exc

    if settings.demo_mode:
        from app.demo.environment import get_demo_environment

        upload_root = get_demo_environment().state_dir / "uploads"
    else:
        upload_root = Path(settings.rag_allowed_ingest_root).resolve() / "uploads"
    upload_root.mkdir(parents=True, exist_ok=True)

    job = get_upload_job_store().create(filename=safe_name, file_size_bytes=len(content))
    target_path = (upload_root / f"{job.job_id}_{safe_name}").resolve()
    if not target_path.is_relative_to(upload_root.resolve()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid upload destination path.",
        )
    target_path.write_bytes(content)

    background_tasks.add_task(_process_upload_job, job.job_id, target_path, upload_root, settings)
    return _to_schema(job)


@router.get("/uploads", response_model=list[UploadJobSchema], summary="List recent upload jobs")
def list_uploads(_user: CurrentUserDep, settings: SettingsDep) -> list[UploadJobSchema]:
    if settings.state_database_url:
        try:
            return [_to_schema(j) for j in PostgresUploadQueue(settings).list_recent()]
        except DatabaseError as exc:
            raise HTTPException(status_code=503, detail="Upload queue unavailable.") from exc
    return [_to_schema(j) for j in get_upload_job_store().list_recent()]


@router.get(
    "/uploads/{job_id}",
    response_model=UploadJobSchema,
    summary="Inspect single upload job status",
)
def get_upload_status(job_id: str, _user: CurrentUserDep, settings: SettingsDep) -> UploadJobSchema:
    if settings.state_database_url:
        try:
            job = PostgresUploadQueue(settings).get(job_id)
        except DatabaseError as exc:
            raise HTTPException(status_code=503, detail="Upload queue unavailable.") from exc
    else:
        job = get_upload_job_store().get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload job not found.")
    return _to_schema(job)
