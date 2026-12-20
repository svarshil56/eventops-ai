"""Strict citation verification preventing hallucinated chunk IDs or page numbers."""

from __future__ import annotations

from dataclasses import dataclass

from app.rag.models import RetrievalResult


@dataclass(frozen=True)
class Citation:
    """Verified citation mapped strictly to a chunk retrieved for the current query."""

    document_id: str
    document_name: str
    chunk_id: str
    page_number: int | None
    page_end: int | None
    event_id: str | None
    source_reference: str
    excerpt: str | None = None


@dataclass(frozen=True)
class CitationValidationResult:
    """Outcome of validating model-emitted chunk IDs against retrieved evidence."""

    valid_citations: list[Citation]
    invalid_chunk_ids: list[str]


def validate_citations(
    cited_chunk_ids: list[str],
    retrieved_chunks: list[RetrievalResult],
) -> CitationValidationResult:
    """Validate cited IDs against retrieved chunks and build grounded Citation records.

    - Drops any chunk_id not present in `retrieved_chunks` (records it in `invalid_chunk_ids`).
    - Deduplicates valid citations preserving order.
    - Never fabricates page numbers (`page_number` is `None` if <= 0).
    """
    evidence_map = {chunk.chunk_id: chunk for chunk in retrieved_chunks}
    valid_citations: list[Citation] = []
    invalid_ids: list[str] = []
    seen_valid: set[str] = set()

    for raw_id in cited_chunk_ids:
        cid = str(raw_id).strip()
        if not cid:
            continue
        chunk = evidence_map.get(cid)
        if chunk is None:
            if cid not in invalid_ids:
                invalid_ids.append(cid)
            continue
        if cid in seen_valid:
            continue
        seen_valid.add(cid)
        excerpt_raw = (chunk.text or "").strip().replace("\r\n", "\n")
        excerpt = (
            excerpt_raw[:420].rstrip() + "…" if len(excerpt_raw) > 420 else excerpt_raw
        ) or None
        valid_citations.append(
            Citation(
                document_id=chunk.document_id,
                document_name=chunk.document_name,
                chunk_id=chunk.chunk_id,
                page_number=chunk.page_number if chunk.page_number > 0 else None,
                page_end=chunk.page_end if chunk.page_end > 0 else None,
                event_id=chunk.event_id,
                source_reference=chunk.source_reference,
                excerpt=excerpt,
            )
        )

    return CitationValidationResult(
        valid_citations=valid_citations,
        invalid_chunk_ids=invalid_ids,
    )
