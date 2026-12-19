"""Reciprocal Rank Fusion (RRF) for combining independent retrieval rankings."""

from __future__ import annotations

from dataclasses import replace

from app.rag.models import RetrievalResult


def reciprocal_rank_fusion(
    *,
    dense_results: list[RetrievalResult],
    bm25_results: list[RetrievalResult],
    rrf_k: int = 60,
    top_k: int | None = None,
) -> list[RetrievalResult]:
    """Fuse dense and BM25 ranked lists using Reciprocal Rank Fusion.

    Never compares raw similarity scores from different systems directly.
    Instead computes:

        RRF_score(doc) = sum(1 / (rrf_k + rank_i))

    Deduplicates by `chunk_id` and preserves explainable provenance (`sources`,
    `dense_rank`, `bm25_rank`, `fusion_rank`, `fusion_score`).
    """
    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive.")

    combined: dict[str, RetrievalResult] = {}
    rrf_scores: dict[str, float] = {}
    dense_ranks: dict[str, int] = {}
    bm25_ranks: dict[str, int] = {}
    sources_map: dict[str, list[str]] = {}

    for rank, item in enumerate(dense_results, start=1):
        cid = item.chunk_id
        if cid not in dense_ranks:
            dense_ranks[cid] = rank
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (rrf_k + rank))
            sources_map.setdefault(cid, []).append("dense")
        if cid not in combined:
            combined[cid] = item

    for rank, item in enumerate(bm25_results, start=1):
        cid = item.chunk_id
        if cid not in bm25_ranks:
            bm25_ranks[cid] = rank
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (rrf_k + rank))
            sources_map.setdefault(cid, []).append("bm25")
        if cid not in combined:
            combined[cid] = item

    ordered_ids = sorted(
        combined.keys(),
        key=lambda cid: (-rrf_scores[cid], cid),
    )
    if top_k is not None:
        ordered_ids = ordered_ids[:top_k]

    fused: list[RetrievalResult] = []
    for fusion_rank, cid in enumerate(ordered_ids, start=1):
        base = combined[cid]
        fusion_score = rrf_scores[cid]
        fused.append(
            replace(
                base,
                score=fusion_score,
                retrieval_method="hybrid",
                sources=sources_map[cid],
                dense_rank=dense_ranks.get(cid),
                bm25_rank=bm25_ranks.get(cid),
                fusion_rank=fusion_rank,
                fusion_score=fusion_score,
            )
        )
    return fused
