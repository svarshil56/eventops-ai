"""Minimal API routes for Phase 2 RAG ingestion, dense search, and health checks."""

from __future__ import annotations

import secrets
import time
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.api.dependencies import SettingsDep
from app.core.auth import CurrentUserDep, OperatorDep, require_operator
from app.rag.embeddings.base import EmbeddingError
from app.rag.generation.base import LLMProviderError
from app.rag.ingestion.loaders import DocumentLoadError
from app.rag.service import (
    build_answer_generator,
    build_dense_retriever,
    build_embedder,
    build_hybrid_retriever,
    build_ingestion_pipeline,
    build_vector_store,
)
from app.rag.vector_store.base import VectorStoreError
from app.schemas.rag import (
    CitationSchema,
    DocumentIngestionResultSchema,
    RagAskRequest,
    RagAskResponse,
    RagHealthResponse,
    RagIngestRequest,
    RagIngestResponse,
    RagSearchRequest,
    RagSearchResponse,
    RagSearchResultItem,
)

router = APIRouter(prefix="/api/rag", tags=["rag"], dependencies=[Depends(require_operator)])


def _verify_ingest_access(
    settings: SettingsDep,
    x_admin_api_key: str | None,
) -> None:
    configured_key = (
        settings.rag_admin_api_key.get_secret_value() if settings.rag_admin_api_key else ""
    )
    if configured_key:
        if not x_admin_api_key or not secrets.compare_digest(x_admin_api_key, configured_key):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing admin API key.",
            )
        return
    if settings.app_env != "development":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ingestion endpoint requires RAG_ADMIN_API_KEY outside development.",
        )


def _resolve_allowed_ingest_path(requested: str, allowed_root_str: str) -> Path:
    """Resolve an ingestion directory and reject paths escaping allowed_root."""
    allowed_root = Path(allowed_root_str).resolve()
    candidate = Path(requested).resolve()
    if not candidate.is_relative_to(allowed_root):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ingestion path must reside within the configured allowed documents root.",
        )
    return candidate


@router.get("/health", response_model=RagHealthResponse, summary="RAG component health check")
def rag_health(settings: SettingsDep, _user: OperatorDep) -> RagHealthResponse:
    """Report availability of the embedding model and active vector store without secrets."""
    embedder = build_embedder(settings)
    embedding_available = embedder.is_available()

    store_configured = settings.vector_store_configured
    store_available = False
    if store_configured:
        try:
            store = build_vector_store(settings)
            store_available = store.health_check()
        except VectorStoreError:
            store_available = False

    return RagHealthResponse(
        embedding_model=settings.embedding_model_name,
        embedding_available=embedding_available,
        pinecone_configured=store_configured,
        pinecone_available=store_available,
        namespace=settings.active_vector_namespace,
        chunk_size_tokens=settings.rag_chunk_size_tokens,
        chunk_overlap_tokens=settings.rag_chunk_overlap_tokens,
        ready=embedding_available and store_available,
    )


@router.post("/ingest", response_model=RagIngestResponse, summary="Ingest event documents")
def ingest_documents(
    payload: RagIngestRequest,
    settings: SettingsDep,
    _user: CurrentUserDep,
    x_admin_api_key: str | None = Header(default=None),
) -> RagIngestResponse:
    """Trigger idempotent document ingestion (protected admin/dev workflow)."""
    if settings.state_database_url:
        raise HTTPException(status_code=409, detail="Use the durable upload queue for ingestion.")
    _verify_ingest_access(settings, x_admin_api_key)
    safe_dir = _resolve_allowed_ingest_path(payload.input_dir, settings.rag_allowed_ingest_root)
    try:
        pipeline = build_ingestion_pipeline(settings)
        report = pipeline.ingest_directory(
            safe_dir,
            event_id=payload.event_id,
            event_name=payload.event_name,
            force=payload.force,
        )
    except DocumentLoadError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except (EmbeddingError, VectorStoreError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    return RagIngestResponse(
        documents_processed=report.documents_processed,
        documents_ingested=report.documents_ingested,
        documents_skipped=report.documents_skipped,
        documents_failed=report.documents_failed,
        chunks_generated=report.chunks_generated,
        vectors_upserted=report.vectors_upserted,
        results=[
            DocumentIngestionResultSchema(
                document_id=r.document_id,
                document_name=r.document_name,
                source_reference=r.source_reference,
                status=r.status,
                chunk_count=r.chunk_count,
                error=r.error,
            )
            for r in report.results
        ],
    )


@router.post("/search", response_model=RagSearchResponse, summary="Dense similarity search")
def search_documents(
    payload: RagSearchRequest,
    settings: SettingsDep,
    _user: CurrentUserDep,
) -> RagSearchResponse:
    """Return top-K semantically similar chunks without LLM answer generation."""
    top_k = payload.top_k if payload.top_k is not None else settings.rag_top_k
    try:
        retriever = build_dense_retriever(settings)
        matches = retriever.search(
            payload.query,
            top_k=top_k,
            event_id=payload.event_id,
            document_type=payload.document_type,
        )
    except (EmbeddingError, VectorStoreError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    return RagSearchResponse(
        query=payload.query,
        top_k=top_k,
        results=[
            RagSearchResultItem(
                chunk_id=m.chunk_id,
                document_id=m.document_id,
                document_name=m.document_name,
                document_type=m.document_type,
                page_number=m.page_number,
                page_end=m.page_end,
                chunk_index=m.chunk_index,
                score=m.score,
                text=m.text,
                source_reference=m.source_reference,
                event_id=m.event_id,
                event_name=m.event_name,
            )
            for m in matches
        ],
    )


@router.post("/ask", response_model=RagAskResponse, summary="Grounded RAG answer generation")
def ask_question(
    payload: RagAskRequest,
    settings: SettingsDep,
    _user: CurrentUserDep,
) -> RagAskResponse:
    """Retrieve evidence via hybrid RAG and generate a strictly cited answer."""
    top_k = payload.top_k if payload.top_k is not None else settings.rag_top_k
    retrieval_start = time.perf_counter()
    try:
        retriever = build_hybrid_retriever(settings)
        chunks = retriever.search(
            payload.question,
            top_k=top_k,
            event_id=payload.event_id,
            document_type=payload.document_type,
        )
        retrieval_latency_ms = round((time.perf_counter() - retrieval_start) * 1000, 2)
        generator = build_answer_generator(settings)
    except (EmbeddingError, VectorStoreError, LLMProviderError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    result = generator.generate_answer(payload.question, chunks)
    return RagAskResponse(
        question=payload.question,
        status=result.status.value,
        answer=result.answer,
        abstained=result.abstained,
        conflict_detected=result.conflict_detected,
        citations=[
            CitationSchema(
                document_id=c.document_id,
                document_name=c.document_name,
                chunk_id=c.chunk_id,
                page_number=c.page_number,
                page_end=c.page_end,
                event_id=c.event_id,
                source_reference=c.source_reference,
            )
            for c in result.citations
        ],
        invalid_citations_removed=result.invalid_citations_removed,
        prompt_version=result.prompt_version,
        model_name=result.model_name,
        retrieval_latency_ms=retrieval_latency_ms,
        generation_latency_ms=result.generation_latency_ms,
    )
