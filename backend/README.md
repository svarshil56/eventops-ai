# i.FEST SAARTHI Backend

FastAPI service for event-document RAG, live read-only SQL intelligence, and alert workflows.

## Current components

- `app/api/` — health, RAG search/ask/ingestion/uploads, intelligence, assistant, and alert routes.
- `app/rag/` — ingestion, chunking, Gemini embeddings, Qdrant vector storage, BM25/RRF hybrid retrieval, citations, abstention, and evaluation.
- `app/intelligence/` — deterministic routing and parameterized SQL query registry.
- `app/database/` — read-only Neon PostgreSQL executor.
- `app/orchestration/` — a small source-linked public-festival catalogue plus unified query routing and response composition. Detailed rules and organizer/core-member directory questions route to document RAG.
- `app/rag/chunking/` — section-aware chunking is used by the shared ingestion service and generic CLI; re-ingest existing documents to apply changed chunk boundaries.
- `app/alerts/` — threshold rule, lifecycle, in-memory repository, and single-process scheduler implementation.
- `app/core/` — configuration, optional Clerk JWT verification, logging, retries, and exception handling.

Qdrant and Gemini are the configured RAG defaults. Pinecone, Sentence Transformers, and Hugging Face remain optional adapters. Alerts are not persisted to Neon; live capacity is unavailable until an authoritative capacity field/source exists.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Configure `.env` in the repository root for live providers. For a deterministic local experience without external services, run `scripts/start_demo.ps1` from the repository root.

## Validation

```powershell
pytest
ruff check . ..\scripts
```

See [../docs/API_CONTRACT.md](../docs/API_CONTRACT.md), [../docs/RAG_PIPELINE.md](../docs/RAG_PIPELINE.md), and [../docs/INTEGRATION_VERIFICATION.md](../docs/INTEGRATION_VERIFICATION.md) for API, ingestion, and integration details.
