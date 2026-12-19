"""Evidence-based abstention rules and answer status classification."""

from __future__ import annotations

from enum import StrEnum

from app.rag.models import RetrievalResult


class AnswerStatus(StrEnum):
    """Explicit outcome states for grounded RAG answer generation."""

    ANSWERED = "ANSWERED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    GENERATION_FAILED = "GENERATION_FAILED"


def has_sufficient_evidence(
    chunks: list[RetrievalResult],
    *,
    min_chunks: int = 1,
    min_score: float = 0.0,
) -> bool:
    """Determine whether retrieved evidence meets configured minimum thresholds."""
    if len(chunks) < min_chunks:
        return False
    best_score = max(chunk.score for chunk in chunks)
    return best_score >= min_score


def classify_answer_status(
    *,
    model_abstained: bool,
    conflict_detected: bool,
    valid_citation_count: int,
) -> AnswerStatus:
    """Map validation outcome into an explicit, trustworthy AnswerStatus."""
    if model_abstained:
        return AnswerStatus.INSUFFICIENT_EVIDENCE
    if conflict_detected:
        return AnswerStatus.CONFLICTING_EVIDENCE
    if valid_citation_count == 0:
        # Never return an uncited factual answer as ANSWERED.
        return AnswerStatus.INSUFFICIENT_EVIDENCE
    return AnswerStatus.ANSWERED
