# Product Validation Report (EventOps AI)

> **Validation Mode:** Offline / Local Fixture & Mock Validation (`95/95` backend tests passed; frontend `typecheck`, `lint`, and `next build` passed). No live Neon, Pinecone, or Hugging Face credentials were available.

## 1. Component Audit Matrix

| # | Component | Classification | Notes |
|---|---|---|---|
| 1 | Document ingestion (`loaders.py`, `pipeline.py`, `cli.py`) | `COMPLETE AND TESTED` | Tested with TXT/MD/blank PDF/corrupt PDF/oversized/path traversal |
| 2 | Chunking (`fixed_chunker.py`) | `COMPLETE AND TESTED` | Token-aware, page-range preserving, deduplicated |
| 3 | Embedding generation (`sentence_transformer_embedder.py`) | `MOCKED ONLY` | Interface/dimension/error tests pass; live model download pending |
| 4 | Pinecone integration (`pinecone_store.py`, `provision_pinecone.py`) | `MOCKED ONLY` | Guardrails/retries tested via mocks; live index pending |
| 5 | Dense retrieval (`dense_retriever.py`) | `MOCKED ONLY` | Tested via `InMemoryVectorStore` |
| 6 | BM25 retrieval (`bm25_retriever.py`) | `COMPLETE AND TESTED` | Runs locally with zero external DB |
| 7 | Reciprocal Rank Fusion (`rrf.py`) | `COMPLETE AND TESTED` | Deduplication and rank provenance verified |
| 8 | Cross-encoder reranking (`cross_encoder.py`) | `MOCKED ONLY` | Mock scoring & graceful fallback verified; live CPU model pending |
| 9 | LLM answer generation (`answer_generator.py`, `huggingface_provider.py`) | `MOCKED ONLY` | `httpx.MockTransport` tested; live `HF_TOKEN` pending |
| 10 | Citation validation (`citations.py`) | `COMPLETE AND TESTED` | Strips hallucinated IDs, deduplicates, never fabricates pages |
| 11 | Abstention (`abstention.py`) | `COMPLETE AND TESTED` | Explicit `AnswerStatus` enum enforced |
| 12 | Live SQL intelligence (`sql_tools.py`, `query_registry.py`) | `IMPLEMENTED BUT NOT VERIFIED` | `schema_validated=False`; awaiting live Neon schema |
| 13 | Query routing (`query_router.py`, `intent_classifier.py`) | `COMPLETE AND TESTED` | Deterministic intent classification verified |
| 14 | Registration-capacity alerts (`engine.py`, `rules.py`, `repository.py`) | `COMPLETE AND TESTED` | Single alert type, deduplication, hysteresis, lifecycle tested in-memory |
| 15 | Monitoring worker (`scheduler.py`) | `COMPLETE AND TESTED` | Single-process overlap lock verified |
| 16 | Unified orchestration (`orchestrator.py`, `/api/assistant/query`) | `COMPLETE AND TESTED` | Scenarios A–I verified with mocks |
| 17 | Frontend (`/`, `/chat`, `/alerts`) | `IMPLEMENTED BUT NOT VERIFIED` | Builds & lints cleanly; live browser E2E pending backend + services |
| 18 | Conversation context (`resolve_context_event`) | `COMPLETE AND TESTED` | Bounded follow-up resolution verified |

## 2. Measured Local CPU Fixture Timings
Measured on Windows / Python 3.13.12 using synthetic in-memory fixtures (NOT live Neon/Pinecone/LLM latencies):
- Chunking (2 pages → 5 chunks, 500 tokens / 75 overlap): **`100.37 ms`**
- BM25 indexing (5 chunks): **`1.62 ms`**
- BM25 search (first call incl. logging init): **`39.31 ms`**
- RRF fusion: **`0.18 ms`**
- Alert evaluation (100 synthetic events): **`30.90 ms`**

## 3. Organiser Scenarios Validated (`test_product_scenarios.py`)
Scenarios **A through I** all passed offline: policy, live registrations, combined SQL+RAG, 85% capacity alert + deduplication, missing docs abstention, conflicting docs citing both sources, external RAG failure, DB failure preserving RAG, and ambiguous questions.
