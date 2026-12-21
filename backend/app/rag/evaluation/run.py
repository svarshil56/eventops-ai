"""Reproducible RAG retrieval evaluation CLI (`python -m app.rag.evaluation.run`).

Loads a JSONL evaluation dataset, executes the selected retrieval strategy
(`bm25`, `dense`, `hybrid`, or `hybrid_rerank`), evaluates answerable and
unanswerable questions separately, and saves structured JSON output.

Never treats `illustrative_only: true` rows as verified benchmark ground truth.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.rag.evaluation.metrics import (
    hit_rate_at_k,
    mean_reciprocal_rank,
    precision_at_k,
    recall_at_k,
)
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25_retriever import BM25Retriever
from app.rag.retrieval.hybrid_retriever import HybridRetriever
from app.rag.service import _resolve_repo_path, build_dense_retriever
from app.rag.vector_store.base import VectorStoreError
from app.rag.vector_store.chunk_store import LocalChunkStore

REQUIRED_FIELDS = {"question_id", "question", "answerable"}


@dataclass(frozen=True)
class EvaluationRecord:
    """Validated record from an evaluation JSONL dataset."""

    question_id: str
    question: str
    expected_answer: str | None
    relevant_document_ids: list[str]
    relevant_chunk_ids: list[str]
    relevant_page_numbers: list[int]
    event_id: str | None
    answerable: bool
    category: str = "general"
    illustrative_only: bool = False


def load_evaluation_dataset(
    path: Path,
    *,
    exclude_illustrative: bool = True,
) -> tuple[list[EvaluationRecord], list[str]]:
    """Load and validate evaluation records from a JSONL file.

    Returns (valid_records, errors). Malformed lines are reported cleanly instead
    of crashing or silently altering benchmark counts.
    """
    if not path.exists():
        return [], [f"Dataset file not found: {path}"]

    records: list[EvaluationRecord] = []
    errors: list[str] = []

    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Line {line_no}: invalid JSON ({exc.msg})")
            continue

        if not isinstance(obj, dict):
            errors.append(f"Line {line_no}: expected JSON object")
            continue

        missing = REQUIRED_FIELDS - set(obj.keys())
        if missing:
            errors.append(f"Line {line_no}: missing required fields {sorted(missing)}")
            continue

        if not isinstance(obj["question"], str) or not obj["question"].strip():
            errors.append(f"Line {line_no}: 'question' must be a non-empty string")
            continue

        is_illustrative = bool(obj.get("illustrative_only", False))
        if exclude_illustrative and is_illustrative:
            continue

        records.append(
            EvaluationRecord(
                question_id=str(obj["question_id"]),
                question=obj["question"].strip(),
                expected_answer=obj.get("expected_answer"),
                relevant_document_ids=list(obj.get("relevant_document_ids") or []),
                relevant_chunk_ids=list(obj.get("relevant_chunk_ids") or []),
                relevant_page_numbers=list(obj.get("relevant_page_numbers") or []),
                event_id=obj.get("event_id"),
                answerable=bool(obj["answerable"]),
                category=str(obj.get("category", "general")),
                illustrative_only=is_illustrative,
            )
        )
    return records, errors


def evaluate_retriever(
    records: list[EvaluationRecord],
    retriever: Any,
    *,
    strategy: str,
    top_k: int = 5,
    config_details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run `retriever.search()` across evaluation records and compute aggregate metrics."""
    answerable_rows: list[dict[str, Any]] = []
    unanswerable_rows: list[dict[str, Any]] = []
    mrr_inputs: list[tuple[list[str], set[str]]] = []
    recalls: list[float] = []
    precisions: list[float] = []
    hits: list[float] = []
    latencies: list[float] = []

    for rec in records:
        started = time.perf_counter()
        results = retriever.search(rec.question, top_k=top_k, event_id=rec.event_id)
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        latencies.append(latency_ms)

        retrieved_ids = [r.chunk_id for r in results]
        relevant_set = set(rec.relevant_chunk_ids)

        entry = {
            "question_id": rec.question_id,
            "category": rec.category,
            "answerable": rec.answerable,
            "retrieved_chunk_ids": retrieved_ids,
            "relevant_chunk_ids": rec.relevant_chunk_ids,
            "top_score": results[0].score if results else None,
            "latency_ms": latency_ms,
        }

        if rec.answerable and relevant_set:
            r_k = recall_at_k(retrieved_ids, relevant_set, top_k)
            p_k = precision_at_k(retrieved_ids, relevant_set, top_k)
            h_k = hit_rate_at_k(retrieved_ids, relevant_set, top_k)
            recalls.append(r_k)
            precisions.append(p_k)
            hits.append(h_k)
            mrr_inputs.append((retrieved_ids, relevant_set))
            entry.update({f"recall@{top_k}": r_k, f"precision@{top_k}": p_k, f"hit@{top_k}": h_k})
            answerable_rows.append(entry)
        elif not rec.answerable:
            unanswerable_rows.append(entry)

    n_ans = len(answerable_rows)
    return {
        "strategy": strategy,
        "top_k": top_k,
        "benchmark_valid": n_ans > 0,
        "config": config_details or {},
        "counts": {
            "total_records": len(records),
            "evaluated_answerable": n_ans,
            "evaluated_unanswerable": len(unanswerable_rows),
        },
        "metrics": (
            {
                f"recall@{top_k}": round(sum(recalls) / n_ans, 4),
                f"precision@{top_k}": round(sum(precisions) / n_ans, 4),
                f"hit_rate@{top_k}": round(sum(hits) / n_ans, 4),
                "mrr": round(mean_reciprocal_rank(mrr_inputs), 4),
                "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            }
            if n_ans > 0
            else None
        ),
        "answerable_results": answerable_rows,
        "unanswerable_results": unanswerable_rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.rag.evaluation.run",
        description="Evaluate SAARTHI retrieval strategies on a labelled JSONL dataset.",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/evaluation/questions.jsonl"),
        help="Path to evaluation JSONL dataset.",
    )
    parser.add_argument(
        "--strategy",
        choices=["bm25", "dense", "hybrid", "hybrid_rerank"],
        default="bm25",
        help="Retrieval strategy to evaluate.",
    )
    parser.add_argument("--top-k", type=int, default=5, help="Top-K cutoff for metrics.")
    parser.add_argument("--out", type=Path, help="Optional path to save JSON evaluation report.")
    args = parser.parse_args(argv)

    records, errors = load_evaluation_dataset(args.dataset, exclude_illustrative=True)
    if errors:
        for err in errors:
            print(f"Dataset error: {err}", file=sys.stderr)
        return 1

    if not records:
        print(
            "No verified evaluation records found (illustrative_only rows are excluded). "
            "No benchmark scores generated.",
            file=sys.stderr,
        )
        return 2

    settings = get_settings()
    chunk_store = LocalChunkStore(_resolve_repo_path(settings.rag_chunk_store_path))
    bm25 = BM25Retriever.from_chunk_store(chunk_store, default_top_k=args.top_k)

    try:
        if args.strategy == "bm25":
            retriever: Any = bm25
            config_info: dict[str, Any] = {"strategy": "bm25", "source": "LocalChunkStore"}
        elif args.strategy == "dense":
            retriever = build_dense_retriever(settings)
            config_info = {
                "strategy": "dense",
                "embedding_model": settings.embedding_model_name,
                "namespace": settings.active_vector_namespace,
            }
        else:
            dense = build_dense_retriever(settings)
            reranker = (
                CrossEncoderReranker(model_name=settings.rag_reranker_model_name, enabled=True)
                if args.strategy == "hybrid_rerank"
                else None
            )
            retriever = HybridRetriever(
                dense_retriever=dense,
                bm25_retriever=bm25,
                reranker=reranker,
                rrf_k=settings.rag_rrf_k,
                candidate_pool_size=settings.rag_candidate_pool_size,
                default_top_k=args.top_k,
            )
            config_info = {
                "strategy": args.strategy,
                "embedding_model": settings.embedding_model_name,
                "rrf_k": settings.rag_rrf_k,
                "candidate_pool_size": settings.rag_candidate_pool_size,
                "reranker_model": settings.rag_reranker_model_name
                if args.strategy == "hybrid_rerank"
                else None,
            }
    except VectorStoreError as exc:
        print(f"Cannot run strategy '{args.strategy}': {exc}", file=sys.stderr)
        return 2

    report = evaluate_retriever(
        records,
        retriever,
        strategy=args.strategy,
        top_k=args.top_k,
        config_details=config_info,
    )
    rendered = json.dumps(report, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Saved evaluation report to {args.out}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
