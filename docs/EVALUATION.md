# RAG Evaluation Methodology

> **Status:** `FOUNDATION READY — NO BENCHMARK SCORES RECORDED YET`

Formal benchmark execution requires a manually verified 30–40 question dataset in
[data/evaluation/questions.jsonl](../data/evaluation/questions.jsonl) grounded in real event
rulebooks and FAQs. No benchmark scores are reported yet.

## Implemented Metrics (`backend/app/rag/evaluation/metrics.py`)

- **Recall@K** — Fraction of relevant `chunk_id`s retrieved within the top K results.
- **Precision@K** — Fraction of the top K retrieved slots occupied by relevant `chunk_id`s.
- **Mean Reciprocal Rank (MRR)** — Average of `1 / rank` of the first relevant chunk across all answerable queries.

## Implemented Retrieval Strategies

The evaluation runner accepts these strategies for comparison on the same labelled dataset:

1. `dense` — configured embedding model + selected vector store
2. `bm25` — local lexical retrieval
3. `hybrid` — dense + BM25 + RRF
4. `hybrid_rerank` — hybrid retrieval with optional cross-encoder reranking

## Generation Metrics

Generation metrics are also implemented in `backend/app/rag/evaluation/generation_metrics.py`:
- Citation accuracy and completeness
- Abstention accuracy
- Unsupported claim rate (invalid citations removed relative to citation attempts)

The framework exists, but no real benchmark scores are published until the dataset contains manually verified ground truth.
