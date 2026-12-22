# Product Validation Status

This is a current implementation summary, not a claim that every external service is connected or that a fresh full-suite run passed. Use [TESTING_STRATEGY.md](TESTING_STRATEGY.md) and [INTEGRATION_VERIFICATION.md](INTEGRATION_VERIFICATION.md) for reproducible checks.

| Area | Current status | Important boundary |
|---|---|---|
| Document loading, chunking, and ingestion | Implemented and covered by backend tests | Live ingestion requires configured providers and approved documents. |
| Embeddings and vector storage | Gemini embeddings + Qdrant are the configured defaults | Sentence Transformers and Pinecone remain optional legacy adapters. |
| Dense/hybrid retrieval | Dense search and hybrid BM25/RRF retrieval implemented | Cross-encoder reranking is optional and disabled by default. |
| Answer generation | Grounded answer generator supports Gemini by default and optional Hugging Face | Citations are validated against retrieved chunks; no verified generation benchmark scores are published. |
| SQL intelligence | Allowlisted, parameterized, read-only Neon queries | Five of six registered queries are marked schema-validated; capacity is unresolved. |
| Alerts | Alert rules, lifecycle, repository, and separate worker exist | Durable state requires `STATE_DATABASE_URL` and the application-state migration; live capacity is unavailable. |
| Orchestration | Unified assistant routes questions across SQL, documents, and alerts | Provider failures are reported through response warnings/status. |
| Authentication | Clerk frontend/backend support exists | Disabled by default for local development; enable before public deployment. |
| Frontend | Overview, chat, knowledge, intelligence, alerts, and status routes exist | Run current typecheck, lint, and build commands; prior build reports are historical. |
| Evaluation | Retrieval/generation metrics and runners exist | Current dataset has seven illustrative rows and no verified ground truth; no benchmark scores are valid yet. |

The prior local RAG smoke test indexed 48 RuleBook chunks and 13 knowledge-base chunks in Qdrant (61 points total). Treat that as a last-verified local snapshot; rerun Qdrant and retrieval checks after corpus changes.
