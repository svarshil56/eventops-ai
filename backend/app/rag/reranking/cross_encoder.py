"""Optional CPU-friendly Sentence Transformers CrossEncoder reranker."""

from __future__ import annotations

import logging
import time
from dataclasses import replace
from typing import Any

from app.rag.models import RetrievalResult

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Lazy-loaded cross-encoder reranker with graceful fallback to RRF ordering.

    Defaults to `cross-encoder/ms-marco-MiniLM-L-6-v2` on CPU so no GPU
    dependencies are required. Loaded once per instance to avoid repeated
    model initialization per request.
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        *,
        enabled: bool = True,
        device: str = "cpu",
    ) -> None:
        self._model_name = model_name
        self._enabled = enabled
        self._device = device
        self._model: Any = None
        self._load_failed = False

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def enabled(self) -> bool:
        return self._enabled

    def _load_model(self) -> Any | None:
        if not self._enabled or self._load_failed:
            return None
        if self._model is not None:
            return self._model
        try:
            from sentence_transformers import CrossEncoder
        except ImportError:
            logger.warning(
                "CrossEncoder unavailable (sentence-transformers not installed); "
                "falling back to RRF ranking."
            )
            self._load_failed = True
            return None
        try:
            logger.info("Loading cross-encoder '%s' on %s", self._model_name, self._device)
            self._model = CrossEncoder(self._model_name, device=self._device)
            return self._model
        except Exception as exc:  # noqa: BLE001 — graceful fallback to RRF ordering
            logger.warning(
                "Failed to load cross-encoder '%s': %s; falling back to RRF ranking.",
                self._model_name,
                exc,
            )
            self._load_failed = True
            return None

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        *,
        top_k: int,
    ) -> list[RetrievalResult]:
        """Rerank candidates for `query`; return top_k RRF candidates if unavailable."""
        if not candidates or top_k <= 0:
            return []
        model = self._load_model()
        if model is None:
            return candidates[:top_k]

        started = time.perf_counter()
        pairs = [(query, c.text) for c in candidates]
        try:
            raw_scores = model.predict(pairs)
            scored = [
                (float(score), idx, candidate)
                for idx, (score, candidate) in enumerate(
                    zip(raw_scores, candidates, strict=True)
                )
            ]
        except Exception as exc:  # noqa: BLE001 — graceful fallback to RRF ordering
            logger.warning("Cross-encoder scoring failed (%s); keeping RRF ranking.", exc)
            return candidates[:top_k]

        scored.sort(key=lambda item: (-item[0], item[1]))
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "Cross-encoder reranking complete: model='%s' candidates=%d top_k=%d latency_ms=%.2f",
            self._model_name,
            len(candidates),
            top_k,
            latency_ms,
        )

        reranked: list[RetrievalResult] = []
        for rank, (score, _idx, item) in enumerate(scored[:top_k], start=1):
            reranked.append(
                replace(
                    item,
                    score=score,
                    rerank_score=score,
                    rerank_rank=rank,
                )
            )
        return reranked
