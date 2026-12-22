"""Dense vector similarity retrieval baseline (Phase 2)."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.rag.embeddings.base import Embedder
from app.rag.models import RetrievalResult
from app.rag.vector_store.base import VectorStore
from app.rag.vector_store.chunk_store import LocalChunkStore

logger = logging.getLogger(__name__)


def build_metadata_filter(
    *,
    event_id: str | None = None,
    document_type: str | None = None,
) -> dict[str, Any] | None:
    """Build a Pinecone-compatible equality metadata filter."""
    filters: dict[str, Any] = {}
    if event_id:
        filters["event_id"] = {"$eq": event_id}
    if document_type:
        filters["document_type"] = {"$eq": document_type}
    return filters or None


class DenseRetriever:
    """Embeds a user query, searches the VectorStore, and hydrates full chunk text."""

    def __init__(
        self,
        *,
        embedder: Embedder,
        vector_store: VectorStore,
        chunk_store: LocalChunkStore,
        namespace: str,
        default_top_k: int = 5,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._chunk_store = chunk_store
        self._namespace = namespace
        self._default_top_k = default_top_k

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        event_id: str | None = None,
        document_type: str | None = None,
    ) -> list[RetrievalResult]:
        """Retrieve top-K semantically similar chunks with preserved source metadata."""
        k = top_k if top_k is not None else self._default_top_k
        started = time.perf_counter()
        query_vector = self._embedder.embed_query(query)
        metadata_filter = build_metadata_filter(event_id=event_id, document_type=document_type)

        matches = self._vector_store.query(
            query_vector,
            top_k=k,
            namespace=self._namespace,
            metadata_filter=metadata_filter,
        )
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "Dense retrieval: top_k=%d retrieved=%d event_id=%s doc_type=%s latency_ms=%.2f",
            k,
            len(matches),
            event_id,
            document_type,
            latency_ms,
        )

        results: list[RetrievalResult] = []
        hydrated = self._chunk_store.get_many([match.id for match in matches])
        for rank, match in enumerate(matches, start=1):
            stored = hydrated.get(match.id) or {}
            meta = match.metadata
            results.append(
                RetrievalResult(
                    chunk_id=match.id,
                    document_id=str(meta.get("document_id", stored.get("document_id", ""))),
                    document_name=str(meta.get("document_name", stored.get("document_name", ""))),
                    document_type=str(meta.get("document_type", stored.get("document_type", ""))),
                    page_number=int(meta.get("page_number", stored.get("page_number", 0))),
                    page_end=int(meta.get("page_end", stored.get("page_end", 0))),
                    chunk_index=int(meta.get("chunk_index", stored.get("chunk_index", 0))),
                    score=match.score,
                    text=str(stored.get("text", "")),
                    source_reference=str(
                        meta.get("source_reference", stored.get("source_reference", ""))
                    ),
                    event_id=meta.get("event_id", stored.get("event_id")),
                    event_name=meta.get("event_name", stored.get("event_name")),
                    section_path=meta.get("section_path", stored.get("section_path")),
                    retrieval_method="dense",
                    sources=["dense"],
                    dense_rank=rank,
                )
            )
        return results
