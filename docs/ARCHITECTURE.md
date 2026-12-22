# i.FEST SAARTHI Architecture

## System overview

i.FEST SAARTHI is an intelligence layer over the existing i.FEST event-management platform. It combines document-grounded answers, allowlisted live database queries, and registration-capacity alerts.

```mermaid
flowchart LR
    User["Organiser"] --> FE["Next.js 15 frontend"]
    FE --> API["FastAPI API"]
    API --> ORCH["Assistant orchestrator"]
    ORCH -->|Broad public overview| CATALOG["Curated source-linked facts"]
    ORCH -->|Detailed rules and event knowledge| RAG["Hybrid RAG"]
    ORCH -->|Live operational metrics| SQL["Allowlisted read-only SQL"]
    ORCH -->|Alert questions| ALERT["Alert engine"]
    RAG --> EMB["Gemini embeddings"]
    RAG --> QDRANT[("Qdrant")]
    RAG --> BM25["BM25 + RRF"]
    RAG -->     LLM["Gemini answer generation"]
    SQL --> NEON[("Neon PostgreSQL")]
    ALERT --> REPO["Application state (PostgreSQL / in-memory)"]
    WORKER["Separate worker"] --> ALERT
```

## Current components

| Layer | Responsibility | Boundary |
|---|---|---|
| `frontend/` | Public festival landing page and assistant chat | `/knowledge`, `/intelligence`, `/alerts`, and `/status` are redirected to `/` by middleware; their page components remain in source. |
| `backend/app/api/` | FastAPI routes, request validation, authentication dependencies | Delegates domain work to application services. |
| `backend/app/core/` | Settings, Clerk JWT verification, logging, retries, and exceptions | Secrets are represented as `SecretStr` and excluded from safe summaries. |
| `backend/app/database/` | Neon connection and read-only query execution | Operational queries run in read-only transactions. |
| `backend/app/intelligence/` | Deterministic routing and allowlisted SQL query registry | No unrestricted LLM-generated SQL. |
| `backend/app/rag/` | Loading, section-aware chunking, embeddings, hybrid retrieval, citations, abstention, and evaluation | Qdrant is the default vector store; Pinecone remains an optional adapter. |
| `backend/app/orchestration/` | Answers selected public overview questions from a curated source-linked catalogue, otherwise coordinates SQL, RAG, or alerts | Detailed member/rule questions remain document-grounded; subsystem failures are reported rather than silently changing sources. |
| `backend/app/alerts/` | Threshold evaluation, deduplication, and alert lifecycle | Uses the application-state database when configured; local/demo mode can use in-memory state. |

## Data stores and providers

- **Neon PostgreSQL** is the source for event metadata and registration mappings. SQL execution is read-only and uses predefined parameterized queries. Participant email addresses are not returned by the intelligence queries.
- **Qdrant** is the primary vector store. The configured collection defaults to `ifest_rulebooks`; the default namespace is `eventops-dev`. The application does not create or recreate an existing collection during startup.
- **Local chunk store** (`data/processed/chunks_store.json`) holds full text for the standard ingestion pipeline and supports BM25 retrieval. The RuleBook-folder ingestion utility also writes chunk text into Qdrant payloads.
- **Gemini** is the configured embedding and answer-generation provider. Sentence Transformers and Hugging Face adapters remain available as explicitly configured alternatives.
- **Application state** uses the dedicated `STATE_DATABASE_URL` database and `saarthi_state` table when configured. The festival database remains read-only. Local/demo mode may use in-memory repositories.

## Main request flows

- `POST /api/assistant/query` may answer a supported public overview directly; otherwise it classifies and coordinates RAG, SQL, or alerts.
- `POST /api/intelligence/query` routes directly across SQL and RAG.
- `POST /api/rag/search` returns retrieved chunks; `POST /api/rag/ask` generates a cited answer.
- `POST /api/rag/upload` accepts a document and indexes it in a background task.
- `/api/alerts/*` exposes alert health, history, lifecycle transitions, and manual evaluation.

## Known gaps

- The live event schema has no authoritative capacity field, so real capacity utilisation and alerts cannot be calculated.
- Durable alert state and upload jobs require the application-state migration and the separate worker; local/demo fallbacks are process-local.
- The generic ingestion CLI uses the configured vector store (Qdrant by default). The specialized RuleBook-folder script has separate chunk-store and Qdrant cleanup behavior documented in [RAG_PIPELINE.md](RAG_PIPELINE.md).
- LangChain integration is not part of the current runtime path.
