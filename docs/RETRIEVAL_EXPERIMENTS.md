# Retrieval Experiments Log

> **Status:** `PENDING VERIFIED EVALUATION DATASET & LIVE PINECONE CREDENTIALS`

No benchmark numbers are fabricated or populated below. Run `python -m app.rag.evaluation.run`
once real event documents are ingested and `data/evaluation/questions.jsonl` contains manually
verified ground-truth records.

| Strategy | Recall@5 | Precision@5 | Hit Rate@5 | MRR | Avg Latency (ms) | Status |
|---|---|---|---|---|---|---|
| A. Dense only (`all-MiniLM-L6-v2`) | — | — | — | — | — | Pending live Pinecone + verified labels |
| B. BM25 only (Okapi BM25) | — | — | — | — | — | Pending real docs + verified labels |
| C. Dense + BM25 + RRF (`k=60`) | — | — | — | — | — | Pending live Pinecone + verified labels |
| D. Dense + BM25 + RRF + Cross-Encoder | — | — | — | — | — | Pending live Pinecone + verified labels |
