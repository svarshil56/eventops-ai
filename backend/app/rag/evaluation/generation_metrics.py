"""Generation-stage evaluation metrics (separate from retrieval metrics)."""

from __future__ import annotations


def citation_accuracy(valid_cited_ids: list[str], expected_chunk_ids: set[str]) -> float:
    """Fraction of emitted valid citations that belong to verified expected chunks."""
    if not valid_cited_ids:
        return 0.0
    hits = sum(1 for cid in valid_cited_ids if cid in expected_chunk_ids)
    return hits / len(valid_cited_ids)


def citation_completeness(valid_cited_ids: list[str], expected_chunk_ids: set[str]) -> float:
    """Fraction of verified expected chunks that were actually cited."""
    if not expected_chunk_ids:
        return 0.0
    cited_set = set(valid_cited_ids)
    hits = sum(1 for cid in expected_chunk_ids if cid in cited_set)
    return hits / len(expected_chunk_ids)


def abstention_accuracy(outcomes: list[tuple[bool, bool]]) -> float:
    """Fraction of (expected_abstain, actual_abstain) pairs classified accurately."""
    if not outcomes:
        return 0.0
    correct = sum(1 for expected, actual in outcomes if expected == actual)
    return correct / len(outcomes)


def unsupported_claim_rate(invalid_citation_counts: list[int], total_citations: list[int]) -> float:
    """Ratio of removed invalid citations across all citations attempted by the model."""
    denom = sum(total_citations)
    if denom <= 0:
        return 0.0
    return sum(invalid_citation_counts) / denom
