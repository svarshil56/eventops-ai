"""Reproducible Okapi BM25 lexical retriever built directly from chunk records.

Zero external database or heavyweight dependencies required.
"""

from __future__ import annotations

import logging
import math
import re
import time
from collections import Counter
from typing import Any

from app.rag.models import RetrievalResult
from app.rag.vector_store.chunk_store import LocalChunkStore

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer for deterministic BM25 indexing."""
    return _TOKEN_RE.findall(text.lower())


def _metadata_aliases(rec: dict[str, Any]) -> list[str]:
    """Extract normalized tokens and dot/space-collapsed aliases from event/doc names."""
    aliases: list[str] = []
    for field in ("event_name", "document_name", "section_path"):
        raw = str(rec.get(field) or "").strip()
        if not raw:
            continue
        cleaned = (
            re.sub(r"\.(pdf|txt|md|docx?)$", "", raw.lower())
            if field == "document_name"
            else raw.lower()
        )
        parts = _TOKEN_RE.findall(cleaned)
        aliases.extend(parts)
        # Collapsed alias lets "iprompt" match "i.Prompt" and "robosoccer" match "Robo Soccer".
        collapsed = "".join(p for p in parts if not p.isdigit())
        if len(collapsed) >= 3:
            aliases.append(collapsed)
    return aliases


class BM25Retriever:
    """In-memory Okapi BM25 index rebuildable from `LocalChunkStore` records."""

    def __init__(
        self,
        records: list[dict[str, Any]],
        *,
        k1: float = 1.5,
        b: float = 0.75,
        default_top_k: int = 5,
    ) -> None:
        self._k1 = k1
        self._b = b
        self._default_top_k = default_top_k
        # Sort deterministically by chunk_id for reproducible index ordering.
        self._records: list[dict[str, Any]] = sorted(
            records, key=lambda r: str(r.get("chunk_id", ""))
        )
        self._term_freqs: list[Counter[str]] = []
        self._doc_lengths: list[int] = []
        self._doc_freqs: Counter[str] = Counter()

        for rec in self._records:
            tokens = tokenize(str(rec.get("text", "")))
            meta_tokens = _metadata_aliases(rec)
            # Include event/document metadata aliases (weighted 2x) so naming an event hits it.
            combined = tokens + meta_tokens + meta_tokens
            tf = Counter(combined)
            self._term_freqs.append(tf)
            self._doc_lengths.append(len(combined))
            for term in tf:
                self._doc_freqs[term] += 1

        self._num_docs = len(self._records)
        self._avg_dl = (
            sum(self._doc_lengths) / self._num_docs if self._num_docs > 0 else 0.0
        )

    @classmethod
    def from_chunk_store(
        cls,
        chunk_store: LocalChunkStore,
        *,
        k1: float = 1.5,
        b: float = 0.75,
        default_top_k: int = 5,
    ) -> BM25Retriever:
        """Rebuild a BM25Retriever reproducibly from a LocalChunkStore."""
        return cls(
            chunk_store.all_records(),
            k1=k1,
            b=b,
            default_top_k=default_top_k,
        )

    def _idf(self, term: str) -> float:
        df = self._doc_freqs.get(term, 0)
        return math.log(1.0 + (self._num_docs - df + 0.5) / (df + 0.5))

    def _score_doc(self, idx: int, query_terms: list[str]) -> float:
        if self._avg_dl == 0.0:
            return 0.0
        tf = self._term_freqs[idx]
        dl = self._doc_lengths[idx]
        score = 0.0
        for term in query_terms:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            idf = self._idf(term)
            denom = freq + self._k1 * (1.0 - self._b + self._b * (dl / self._avg_dl))
            score += idf * ((freq * (self._k1 + 1.0)) / denom)
        return score

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        event_id: str | None = None,
        document_type: str | None = None,
    ) -> list[RetrievalResult]:
        """Return top-K BM25 matches with optional event_id and document_type filters."""
        k = top_k if top_k is not None else self._default_top_k
        if k <= 0 or not query or not query.strip() or self._num_docs == 0:
            return []

        query_terms = tokenize(query)
        if not query_terms:
            return []

        started = time.perf_counter()
        scored: list[tuple[float, str, dict[str, Any]]] = []
        for idx, rec in enumerate(self._records):
            if event_id is not None and rec.get("event_id") != event_id:
                continue
            if document_type is not None and rec.get("document_type") != document_type:
                continue
            score = self._score_doc(idx, query_terms)
            if score > 0.0:
                scored.append((score, str(rec.get("chunk_id", "")), rec))

        # Deterministic sort: highest score first, then chunk_id ascending.
        scored.sort(key=lambda item: (-item[0], item[1]))
        top = scored[:k]

        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "BM25 retrieval: top_k=%d retrieved=%d event_id=%s doc_type=%s latency_ms=%.2f",
            k,
            len(top),
            event_id,
            document_type,
            latency_ms,
        )

        results: list[RetrievalResult] = []
        for rank, (score, chunk_id, rec) in enumerate(top, start=1):
            results.append(
                RetrievalResult(
                    chunk_id=chunk_id,
                    document_id=str(rec.get("document_id", "")),
                    document_name=str(rec.get("document_name", "")),
                    document_type=str(rec.get("document_type", "")),
                    page_number=int(rec.get("page_number", 0)),
                    page_end=int(rec.get("page_end", rec.get("page_number", 0))),
                    chunk_index=int(rec.get("chunk_index", 0)),
                    score=score,
                    text=str(rec.get("text", "")),
                    source_reference=str(rec.get("source_reference", "")),
                    event_id=rec.get("event_id"),
                    event_name=rec.get("event_name"),
                    section_path=rec.get("section_path"),
                    retrieval_method="bm25",
                    sources=["bm25"],
                    bm25_rank=rank,
                )
            )
        return results
