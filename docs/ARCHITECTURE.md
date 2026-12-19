# EventOps AI — Architecture

## 1. System Overview

EventOps AI acts as a **decoupled intelligence layer** on top of an existing event-management platform. It keeps operational facts strictly grounded in **Neon PostgreSQL** and policy/rulebook knowledge strictly grounded in **Pinecone** (with an incremental hybrid RAG pipeline).

```mermaid
flowchart LR
    Organiser["Event Organiser"] --> FE["Frontend (Next.js + TS + Tailwind)"]
    FE -->|REST JSON| API["Backend API (FastAPI + Pydantic)"]

    API --> Router["Intelligence Query Router"]
    Router -->|Policy / FAQ| RAG["RAG Pipeline"]
    Router -->|Live Metrics| SQL["Predefined SQL Tools (Read-Only)"]

    RAG --> Embed["Sentence Transformers"]
    RAG --> Pinecone[("Pinecone Vector DB")]
    RAG --> BM25["BM25 + RRF + Reranker"]
    RAG --> LLM["Hosted LLM"]

    SQL --> Neon[("Neon PostgreSQL")]
    Alerts["Alert Engine & Scheduler"] --> Neon
    API --> Alerts
```

## 2. Core Boundaries & Principles

| Layer | Responsibility | Strict Boundary |
|---|---|---|
| **Frontend (`frontend/`)** | UI, chat experience, citations, live metrics display, alert center | Never talks directly to Neon, Pinecone, or LLM APIs. |
| **API (`backend/app/api/`)** | HTTP routing, request/response validation, dependency injection | Thin layer; delegates business logic to domain modules. |
| **Core (`backend/app/core/`)** | Settings validation, structured logging, typed exceptions | No business logic; secrets are never logged. |
| **Database (`backend/app/database/`)** | Neon PostgreSQL connection, models, repositories | Read-only access to existing operational tables; EventOps tables isolated. |
| **RAG (`backend/app/rag/`)** | Ingestion, chunking, embeddings, Pinecone store, retrieval, reranking, generation, evaluation | Pinecone isolated in `vector_store/`; no PII in vector metadata. |
| **Intelligence (`backend/app/intelligence/`)** | Query routing, predefined parameterized SQL tools, response assembly | Zero unrestricted LLM-generated SQL. Clear separation of SQL facts vs. doc context. |
| **Alerts (`backend/app/alerts/`)** | Deterministic capacity threshold checks, deduplication, persistence, scheduler | Simple Python worker initially; no Celery/Redis until justified. |

## 3. Dual Database Architecture

1. **Neon PostgreSQL** — Authoritative source of truth for events, registrations, capacities, and EventOps AI alert records. Existing platform tables are never modified.
2. **Pinecone** — Dedicated vector store exclusively for document chunk embeddings and minimal retrieval metadata (`document_id`, `document_name`, `event_id`, `document_type`, `page_number`, `chunk_id`).

## 4. Incremental Phase Roadmap

- **Phase 0**: Repository foundation (current)
- **Phase 1**: Schema inspection & document preparation
- **Phase 2**: Dense retrieval RAG baseline (Pinecone + Sentence Transformers)
- **Phase 3**: Evaluation dataset + BM25 + RRF + metadata filtering + cross-encoder reranking
- **Phase 4**: Grounded LLM generation, citations, and abstention
- **Phase 5**: Predefined read-only SQL tools + query router
- **Phase 6**: Proactive registration capacity alerts + scheduler
- **Phase 7**: Frontend integration (chat, citations, metrics, alerts)
- **Phase 8**: Integration testing, security review, performance, deployment prep
