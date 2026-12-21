# RAG Evaluation Framework

> **Status:** `FRAMEWORK IMPLEMENTED — NO REAL VERIFIED BENCHMARK SCORES YET`

## Dataset
Located at `data/evaluation/questions.jsonl` (gitignored).
Currently contains **7 clearly marked `illustrative_only: true` schema examples** covering:
`direct_policy`, `event_specific`, `registration_policy`, `multi_section`, `specific_page`, `unanswerable`, and `similar_wording`.

## Running Evaluation
```bash
cd backend
python -m app.rag.evaluation.run \
  --dataset ../data/evaluation/questions.jsonl \
  --strategy bm25 \
  --top-k 5 \
  --out ../data/evaluation/bm25_results.json
```

Supported strategies: `bm25`, `dense`, `hybrid`, `hybrid_rerank`. The live default vector-store/embedding path is Qdrant/Gemini; the test strategy and provider configuration must be chosen explicitly for a reproducible run.
Rows with `illustrative_only: true` are automatically excluded so fake scores cannot be produced.

## Metrics
- **Recall@K** — Fraction of relevant chunk IDs retrieved in top K.
- **Precision@K** — Fraction of top-K slots that are relevant.
- **Hit Rate@K** — `1.0` if at least one relevant chunk is in top K, else `0.0`.
- **Mean Reciprocal Rank (MRR)** — Average `1 / rank` of the first relevant chunk.
- **Average Latency (ms)** — Measured per-query retrieval wall-clock latency.
- **Answerable vs. Unanswerable** — Tracked and reported separately.
