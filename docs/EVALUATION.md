# RAG Evaluation Methodology

> **Status:** `FOUNDATION READY — NO BENCHMARK SCORES RECORDED YET`

Formal benchmark execution requires a manually verified 30–40 question dataset in
[data/evaluation/questions.jsonl](../data/evaluation/questions.jsonl) grounded in real event
rulebooks and FAQs. No benchmark scores are reported yet.

## Implemented Metrics (`backend/app/rag/evaluation/metrics.py`)

- **Recall@K** — Fraction of relevant `chunk_id`s retrieved within the top K results.
- **Precision@K** — Fraction of the top K retrieved slots occupied by relevant `chunk_id`s.
- **Mean Reciprocal Rank (MRR)** — Average of `1 / rank` of the first relevant chunk across all answerable queries.

## Planned Incremental Comparison (Phase 3+)

Every retrieval configuration will be evaluated on the exact same labelled dataset:

1. Dense retrieval baseline (Phase 2 — current implementation)
2. Dense + BM25 lexical retrieval
3. Dense + BM25 + Reciprocal Rank Fusion (RRF)
4. Hybrid retrieval + metadata filtering
5. Hybrid retrieval + cross-encoder reranking

## Future Generation Metrics (Phase 4)

Once LLM answer generation is introduced, also measure:
- Answer correctness
- Faithfulness (groundedness in retrieved context)
- Citation accuracy
- Correct abstention rate on unanswerable questions
