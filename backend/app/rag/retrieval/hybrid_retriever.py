"""Hybrid retrieval pipeline: Dense + BM25 -> RRF -> optional Cross-Encoder rerank."""

from __future__ import annotations

import logging
import time
from typing import Protocol

from app.rag.models import RetrievalResult
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.rrf import reciprocal_rank_fusion

logger = logging.getLogger(__name__)


class _RetrieverProtocol(Protocol):
    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        event_id: str | None = None,
        document_type: str | None = None,
    ) -> list[RetrievalResult]: ...


class HybridRetriever:
    """Combines dense retrieval and BM25 using RRF and optional cross-encoder reranking."""

    def __init__(
        self,
        *,
        dense_retriever: _RetrieverProtocol,
        bm25_retriever: _RetrieverProtocol,
        reranker: CrossEncoderReranker | None = None,
        rrf_k: int = 60,
        candidate_pool_size: int = 20,
        default_top_k: int = 5,
    ) -> None:
        self._dense = dense_retriever
        self._bm25 = bm25_retriever
        self._reranker = reranker
        self._rrf_k = rrf_k
        self._candidate_pool_size = candidate_pool_size
        self._default_top_k = default_top_k

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        event_id: str | None = None,
        document_type: str | None = None,
    ) -> list[RetrievalResult]:
        """Run hybrid retrieval with full provenance and optional reranking."""
        k = top_k if top_k is not None else self._default_top_k
        pool_k = max(self._candidate_pool_size, k)

        started = time.perf_counter()
        dense_results = self._dense.search(
            query, top_k=pool_k, event_id=event_id, document_type=document_type
        )
        bm25_results = self._bm25.search(
            query, top_k=pool_k, event_id=event_id, document_type=document_type
        )

        fused = reciprocal_rank_fusion(
            dense_results=dense_results,
            bm25_results=bm25_results,
            rrf_k=self._rrf_k,
            top_k=pool_k,
        )

        final_results = (
            self._reranker.rerank(query, fused, top_k=k)
            if self._reranker is not None
            else fused[:k]
        )
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "Hybrid retrieval: dense=%d bm25=%d fused=%d returned=%d reranked=%s latency_ms=%.2f",
            len(dense_results),
            len(bm25_results),
            len(fused),
            len(final_results),
            self._reranker is not None and self._reranker.enabled,
            latency_ms,
        )
        return final_results
