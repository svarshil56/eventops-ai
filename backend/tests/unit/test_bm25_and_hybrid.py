"""Unit tests for BM25 lexical retrieval, RRF fusion, CrossEncoder, and HybridRetriever."""

from __future__ import annotations

import pytest

from app.rag.models import RetrievalResult
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25_retriever import BM25Retriever
from app.rag.retrieval.hybrid_retriever import HybridRetriever
from app.rag.retrieval.rrf import reciprocal_rank_fusion

SAMPLE_RECORDS = [
    {
        "chunk_id": "doc1::chunk-0000",
        "document_id": "doc1",
        "document_name": "event_a_rules.pdf",
        "document_type": "rulebook",
        "page_number": 2,
        "page_end": 2,
        "chunk_index": 0,
        "text": "Maximum team size for Event A is four participants. Carry college ID.",
        "source_reference": "rulebooks/event_a_rules.pdf",
        "event_id": "evt-a",
        "event_name": "Event A",
    },
    {
        "chunk_id": "doc2::chunk-0000",
        "document_id": "doc2",
        "document_name": "campus_faq.md",
        "document_type": "faq",
        "page_number": 1,
        "page_end": 1,
        "chunk_index": 0,
        "text": "Campus entry gate closes at 10 PM. Show QR pass at the main gate.",
        "source_reference": "faqs/campus_faq.md",
        "event_id": "evt-b",
        "event_name": "Event B",
    },
    {
        "chunk_id": "doc3::chunk-0000",
        "document_id": "doc3",
        "document_name": "event_b_rules.pdf",
        "document_type": "rulebook",
        "page_number": 4,
        "page_end": 4,
        "chunk_index": 0,
        "text": "Registration fee is non-refundable. Team registration closes Friday.",
        "source_reference": "rulebooks/event_b_rules.pdf",
        "event_id": "evt-b",
        "event_name": "Event B",
    },
]


def _make_dense_result(chunk_id: str, score: float, text: str) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id=chunk_id.split("::")[0],
        document_name="mock.pdf",
        document_type="rulebook",
        page_number=1,
        page_end=1,
        chunk_index=0,
        score=score,
        text=text,
        source_reference="rulebooks/mock.pdf",
        retrieval_method="dense",
        sources=["dense"],
    )


def test_bm25_ranking_filters_and_empty_handling() -> None:
    bm25 = BM25Retriever(SAMPLE_RECORDS)
    assert bm25.search("") == []
    assert BM25Retriever([]).search("team size") == []

    hits = bm25.search("maximum team size Event A")
    assert len(hits) >= 1
    assert hits[0].chunk_id == "doc1::chunk-0000"
    assert hits[0].retrieval_method == "bm25"
    assert hits[0].sources == ["bm25"]
    assert hits[0].bm25_rank == 1

    # Event filter isolates evt-b
    evt_b_hits = bm25.search("team", event_id="evt-b")
    assert len(evt_b_hits) == 1
    assert evt_b_hits[0].chunk_id == "doc3::chunk-0000"

    # Document-type filter isolates faq
    faq_hits = bm25.search("gate pass", document_type="faq")
    assert len(faq_hits) == 1
    assert faq_hits[0].chunk_id == "doc2::chunk-0000"


def test_rrf_fuses_deduplicates_and_tracks_provenance() -> None:
    dense = [
        _make_dense_result("c1", 0.9, "chunk one"),
        _make_dense_result("c2", 0.8, "chunk two"),
        _make_dense_result("c2", 0.7, "duplicate ignored"),
    ]
    bm25 = [
        _make_dense_result("c2", 12.0, "chunk two"),
        _make_dense_result("c3", 9.0, "chunk three"),
    ]
    fused = reciprocal_rank_fusion(dense_results=dense, bm25_results=bm25, rrf_k=60)
    ids = [r.chunk_id for r in fused]
    assert ids[0] == "c2"  # boosted because it appears in BOTH dense and bm25
    assert len(ids) == len(set(ids)) == 3
    assert fused[0].sources == ["dense", "bm25"]
    assert fused[0].dense_rank == 2
    assert fused[0].bm25_rank == 1
    assert fused[0].fusion_rank == 1
    assert fused[0].fusion_score == pytest.approx((1 / 62) + (1 / 61))


def test_rrf_rejects_invalid_k() -> None:
    with pytest.raises(ValueError, match="rrf_k"):
        reciprocal_rank_fusion(dense_results=[], bm25_results=[], rrf_k=0)


def test_cross_encoder_reranks_and_falls_back_gracefully() -> None:
    candidates = [
        _make_dense_result("c1", 0.5, "less relevant"),
        _make_dense_result("c2", 0.4, "most relevant"),
    ]

    # Disabled reranker preserves RRF order.
    disabled = CrossEncoderReranker(enabled=False)
    assert [c.chunk_id for c in disabled.rerank("q", candidates, top_k=2)] == ["c1", "c2"]

    # Mocked cross-encoder reorders candidates.
    class _FakeCE:
        def predict(self, pairs: list[tuple[str, str]]) -> list[float]:
            return [0.1, 0.95]

    reranker = CrossEncoderReranker(enabled=True)
    reranker._model = _FakeCE()  # noqa: SLF001
    reranked = reranker.rerank("q", candidates, top_k=2)
    assert reranked[0].chunk_id == "c2"
    assert reranked[0].rerank_score == pytest.approx(0.95)
    assert reranked[0].rerank_rank == 1

    # Scoring failure falls back cleanly to RRF order.
    class _BrokenCE:
        def predict(self, _pairs: list[tuple[str, str]]) -> list[float]:
            raise RuntimeError("inference crash")

    broken = CrossEncoderReranker(enabled=True)
    broken._model = _BrokenCE()  # noqa: SLF001
    fallback = broken.rerank("q", candidates, top_k=2)
    assert [c.chunk_id for c in fallback] == ["c1", "c2"]


def test_hybrid_retriever_combines_dense_bm25_and_reranker() -> None:
    class _MockDense:
        def search(self, _q: str, **_kw) -> list[RetrievalResult]:
            return [
                _make_dense_result("doc2::chunk-0000", 0.85, SAMPLE_RECORDS[1]["text"]),
                _make_dense_result("doc1::chunk-0000", 0.80, SAMPLE_RECORDS[0]["text"]),
            ]

    bm25 = BM25Retriever(SAMPLE_RECORDS)
    hybrid = HybridRetriever(
        dense_retriever=_MockDense(),
        bm25_retriever=bm25,
        reranker=CrossEncoderReranker(enabled=False),
        rrf_k=60,
        candidate_pool_size=10,
        default_top_k=2,
    )
    results = hybrid.search("maximum team size Event A")
    assert len(results) == 2
    assert results[0].retrieval_method == "hybrid"
    assert "dense" in results[0].sources
