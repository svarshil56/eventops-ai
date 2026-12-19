"""Unit tests for the Phase 3 RAG evaluation loader, metrics, and runner."""

from __future__ import annotations

import json
from pathlib import Path

from app.rag.evaluation.metrics import hit_rate_at_k
from app.rag.evaluation.run import evaluate_retriever, load_evaluation_dataset
from app.rag.retrieval.bm25_retriever import BM25Retriever


def test_hit_rate_at_k() -> None:
    assert hit_rate_at_k(["a", "b", "c"], {"b"}, k=2) == 1.0
    assert hit_rate_at_k(["a", "b", "c"], {"c"}, k=2) == 0.0
    assert hit_rate_at_k(["a", "b"], set(), k=2) == 0.0


def test_load_evaluation_dataset_reports_invalid_and_excludes_illustrative(
    tmp_path: Path,
) -> None:
    dataset = tmp_path / "questions.jsonl"
    dataset.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "question_id": "q1",
                        "question": "What is team size?",
                        "relevant_chunk_ids": ["c1"],
                        "answerable": True,
                    }
                ),
                json.dumps(
                    {
                        "question_id": "ex1",
                        "question": "[ILLUSTRATIVE] Example",
                        "answerable": True,
                        "illustrative_only": True,
                    }
                ),
                "{bad json",
                json.dumps({"question_id": "missing_q", "answerable": True}),
            ]
        ),
        encoding="utf-8",
    )

    records, errors = load_evaluation_dataset(dataset, exclude_illustrative=True)
    assert len(records) == 1
    assert records[0].question_id == "q1"
    assert len(errors) == 2


def test_evaluate_retriever_separates_answerable_and_unanswerable(tmp_path: Path) -> None:
    bm25 = BM25Retriever(
        [
            {
                "chunk_id": "c1",
                "document_id": "d1",
                "document_name": "rules.pdf",
                "document_type": "rulebook",
                "page_number": 1,
                "page_end": 1,
                "chunk_index": 0,
                "text": "Maximum team size is four members.",
                "source_reference": "rulebooks/rules.pdf",
                "event_id": "evt-a",
            }
        ]
    )
    dataset = tmp_path / "eval.jsonl"
    dataset.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "question_id": "q1",
                        "question": "maximum team size",
                        "relevant_chunk_ids": ["c1"],
                        "event_id": "evt-a",
                        "answerable": True,
                    }
                ),
                json.dumps(
                    {
                        "question_id": "q2",
                        "question": "flight refund policy",
                        "relevant_chunk_ids": [],
                        "answerable": False,
                    }
                ),
            ]
        ),
        encoding="utf-8",
    )

    records, errors = load_evaluation_dataset(dataset)
    assert errors == []

    report = evaluate_retriever(records, bm25, strategy="bm25", top_k=5)
    assert report["benchmark_valid"] is True
    assert report["counts"]["evaluated_answerable"] == 1
    assert report["counts"]["evaluated_unanswerable"] == 1
    assert report["metrics"]["recall@5"] == 1.0
    assert report["metrics"]["hit_rate@5"] == 1.0
    assert report["metrics"]["mrr"] == 1.0
