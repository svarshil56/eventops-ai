"""Unit tests for retrieval evaluation metrics (Recall@K, Precision@K, MRR)."""

import pytest

from app.rag.evaluation.metrics import (
    mean_reciprocal_rank,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


def test_recall_at_k() -> None:
    retrieved = ["c1", "c2", "c3", "c4", "c5"]
    relevant = {"c2", "c4", "c9"}
    assert recall_at_k(retrieved, relevant, k=3) == pytest.approx(1 / 3)
    assert recall_at_k(retrieved, relevant, k=5) == pytest.approx(2 / 3)
    assert recall_at_k(retrieved, set(), k=5) == 0.0
    assert recall_at_k(retrieved, relevant, k=0) == 0.0


def test_precision_at_k() -> None:
    retrieved = ["c1", "c2", "c3", "c4"]
    relevant = {"c2", "c4"}
    assert precision_at_k(retrieved, relevant, k=2) == pytest.approx(0.5)
    assert precision_at_k(retrieved, relevant, k=4) == pytest.approx(0.5)
    assert precision_at_k([], relevant, k=5) == 0.0


def test_reciprocal_rank_and_mrr() -> None:
    assert reciprocal_rank(["a", "b", "c"], {"b"}) == pytest.approx(0.5)
    assert reciprocal_rank(["a", "b", "c"], {"z"}) == 0.0
    mrr = mean_reciprocal_rank(
        [
            (["a", "b", "c"], {"a"}),  # 1.0
            (["a", "b", "c"], {"b"}),  # 0.5
            (["a", "b", "c"], {"z"}),  # 0.0
        ]
    )
    assert mrr == pytest.approx((1.0 + 0.5 + 0.0) / 3)
    assert mean_reciprocal_rank([]) == 0.0
