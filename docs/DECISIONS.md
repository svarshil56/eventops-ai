# Architectural Decision Records (ADRs)

## ADR-001: Separate Intelligence Layer Over Existing Platform
- **Status:** Accepted
- **Decision:** EventOps AI will not rebuild event CRUD or participant registration workflows. It operates as a separate read-only intelligence layer over the existing Neon PostgreSQL database, with dedicated tables only for EventOps AI state (e.g., alerts).
- **Rationale:** Minimizes duplication, avoids risking live platform integrity, and keeps MVP focused.

## ADR-002: Pinecone Exclusively for Vector Storage (No pgvector)
- **Status:** Superseded by ADR-009
- **Decision:** Originally selected Pinecone for document embeddings and dense similarity search, isolated behind `backend/app/rag/vector_store/`.
- **Rationale:** Keeps vector workloads decoupled from the transactional Neon database and enforces a single vector database.

## ADR-003: Predefined Parameterized SQL Only
- **Status:** Accepted
- **Decision:** Operational metrics are served exclusively via predefined, parameterized, read-only SQL functions. Unrestricted LLM-generated SQL is prohibited.
- **Rationale:** Prevents SQL injection, schema hallucination, accidental mutation, and fabricated counts.

## ADR-004: Simple Scheduled Python Worker for Alerts
- **Status:** Accepted
- **Decision:** Start with a lightweight Python scheduler rather than Celery/Redis.
- **Rationale:** Only one deterministic alert category exists in the MVP; avoids premature infrastructure complexity.

## ADR-005: Incremental RAG Implementation & Evaluation
- **Status:** Accepted
- **Decision:** Build the RAG pipeline incrementally (Dense baseline → BM25 → RRF → metadata filtering → cross-encoder reranking) and benchmark every stage against a manually validated 30–40 question evaluation set.
- **Rationale:** Ensures every retrieval improvement is measured empirically rather than assumed.

## ADR-006: Fail-Soft Startup During Phase 0
- **Status:** Accepted
- **Decision:** Environment variables for external services (Neon, Pinecone, Hugging Face) are optional in Phase 0 and will become strictly validated as each corresponding phase is enabled.
- **Rationale:** Allows running, testing, and verifying the application foundation cleanly without premature external dependencies.

## ADR-007: Sentence Transformers (`all-MiniLM-L6-v2`) + Isolated Pinecone Adapter
- **Status:** Accepted
- **Decision:** Use `sentence-transformers/all-MiniLM-L6-v2` (384D, L2-normalized cosine) for the Phase 2 dense retrieval baseline, store full chunk text in `LocalChunkStore`, and isolate Pinecone behind a `VectorStore` protocol with an explicit provisioning script.
- **Rationale:** Delivers a fast, reproducible, low-cost dense baseline while keeping unit tests fast and credential-free via `InMemoryVectorStore`. Explicit provisioning prevents accidental destructive index operations on startup.

## ADR-008: Pure-Python Okapi BM25 + RRF + Optional CPU Cross-Encoder
- **Status:** Accepted
- **Decision:** Implement deterministic Okapi BM25 directly over `LocalChunkStore` records (no extra search database), fuse rankings with Reciprocal Rank Fusion (`rrf_k=60`), and gate cross-encoder reranking (`cross-encoder/ms-marco-MiniLM-L-6-v2` on CPU) behind `RAG_RERANKER_ENABLED` with graceful fallback to RRF order.
- **Rationale:** Avoids extra infrastructure while adding exact lexical matching, scale-independent rank fusion, and optional high-precision reranking with full ranking explainability.

## ADR-009: Qdrant as Primary Vector Store (Pinecone Optional Legacy)
- **Status:** Accepted
- **Decision:** Use **Qdrant** (`qdrant-client`) as the primary vector database (`VECTOR_STORE_PROVIDER=qdrant`) via `backend/app/rag/vector_store/qdrant_store.py`, keeping `PineconeVectorStore` as an optional legacy adapter behind the same `VectorStore` protocol.
- **Rationale:** Deterministic UUIDv5 point IDs preserve logical `chunk_id` metadata, payload `_namespace` filtering isolates environments in a single collection, and Qdrant supports both Qdrant Cloud and local self-hosted deployments.

## ADR-010: Clerk Authentication for Frontend & Backend
- **Status:** Accepted
- **Decision:** Use **Clerk** (`@clerk/nextjs` middleware + `<ClerkProvider>` on the frontend, `PyJWT` RS256 JWKS verification in `backend/app/core/auth.py`) to protect organiser UI routes and API endpoints, while keeping explicit Demo Mode (`DEMO_MODE=true`) bypassable offline.
- **Rationale:** Prevents unauthorized access and misuse of RAG, SQL intelligence, upload, and alert endpoints without building custom password/session storage.

## ADR-011: LangChain for RAG with Qdrant
- **Status:** Noted / Planned
- **Decision:** Use **LangChain** to orchestrate the RAG pipeline together with **Qdrant** (`langchain-qdrant`), while keeping SQL intelligence strictly parameterized/read-only (no unrestricted LLM SQL agents).
- **Notes:** Recorded per product owner direction — adopt incrementally when live Qdrant credentials are configured, preserving existing citation validation, abstention rules, and evaluation metrics.

## ADR-012: Gemini Embedding Model (Removing Pinecone)
- **Status:** Noted / Planned
- **Decision:** Use **Google Gemini embeddings** (replacing the earlier Sentence Transformers `all-MiniLM-L6-v2` default) with **Qdrant** as the sole vector store, and remove Pinecone configuration from `.env` / `.env.example`.
- **Notes:** Ensure the Qdrant collection vector dimension matches the chosen Gemini embedding model output dimension before ingesting rulebooks.


