# Retrieval Experiments Log

> **Status:** `RETRIEVAL STRATEGIES IMPLEMENTED — PENDING VERIFIED EVALUATION DATASET`

No benchmark numbers are fabricated or populated below. Run `python -m app.rag.evaluation.run`
once approved documents are ingested and `data/evaluation/questions.jsonl` contains manually
verified ground-truth records. Qdrant is the default vector store and Gemini is the configured embedding provider.

| Strategy | Recall@5 | Precision@5 | Hit Rate@5 | MRR | Avg Latency (ms) | Status |
|---|---|---|---|---|---|---|
| A. Dense only (Gemini `gemini-embedding-001`) | — | — | — | — | — | Pending verified labels |
| B. BM25 only (Okapi BM25) | — | — | — | — | — | Pending real docs + verified labels |
| C. Qdrant dense + BM25 + RRF (`k=60`) | — | — | — | — | — | Pending verified labels |
| D. Hybrid + optional Cross-Encoder | — | — | — | — | — | Pending verified labels and enabled reranker |
