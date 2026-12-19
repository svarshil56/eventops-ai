"""Retrieval evaluation metrics: Recall@K, Precision@K, and Mean Reciprocal Rank."""

from __future__ import annotations

from collections.abc import Sequence


def recall_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    """Fraction of relevant chunk IDs appearing in the top-K retrieved results.

    Returns 0.0 if `relevant_ids` is empty or `k <= 0`.
    """
    if k <= 0 or not relevant_ids:
        return 0.0
    top_k = list(dict.fromkeys(retrieved_ids[:k]))
    hits = sum(1 for chunk_id in top_k if chunk_id in relevant_ids)
    return hits / len(relevant_ids)


def precision_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    """Fraction of the top-K retrieved results that are relevant.

    Returns 0.0 if `k <= 0` or `retrieved_ids` is empty.
    """
    if k <= 0 or not retrieved_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    hits = sum(1 for chunk_id in top_k if chunk_id in relevant_ids)
    return hits / k


def reciprocal_rank(retrieved_ids: Sequence[str], relevant_ids: set[str]) -> float:
    """Reciprocal rank (1/rank) of the first relevant item, or 0.0 if none found."""
    if not relevant_ids:
        return 0.0
    for index, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in relevant_ids:
            return 1.0 / index
    return 0.0


def mean_reciprocal_rank(
    queries: Sequence[tuple[Sequence[str], set[str]]],
) -> float:
    """Compute Mean Reciprocal Rank (MRR) across a sequence of (retrieved, relevant) pairs."""
    if not queries:
        return 0.0
    total = sum(reciprocal_rank(retrieved, relevant) for retrieved, relevant in queries)
    return total / len(queries)


def hit_rate_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int) -> float:
    """Return 1.0 if at least one relevant chunk appears in top-K, else 0.0."""
    if k <= 0 or not relevant_ids:
        return 0.0
    return 1.0 if any(cid in relevant_ids for cid in retrieved_ids[:k]) else 0.0
