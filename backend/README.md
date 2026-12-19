# EventOps AI — Backend

FastAPI backend powering the EventOps AI intelligence layer.

## Phase 0 Scope

- Application factory (`app/main.py`)
- Environment-based settings with Pydantic validation (`app/core/config.py`)
- Structured JSON/console logging (`app/core/logging.py`)
- Centralized exception handlers (`app/core/exceptions.py`)
- Health check endpoint (`GET /health`)
- Pytest unit tests for health and configuration

## Planned Modules (Added Incrementally)

| Module | Phase | Purpose |
|---|---|---|
| `app/database/` | Phase 1 & 5 | Neon PostgreSQL read-only connection, models, repositories |
| `app/rag/` | Phase 2–4 | Ingestion, chunking, embeddings, Pinecone store, BM25, RRF, reranking, generation, evaluation |
| `app/intelligence/` | Phase 5 | Query routing, predefined parameterized SQL tools, response builder |
| `app/alerts/` | Phase 6 | Capacity threshold rules, alert engine, deduplication, scheduler, repository |

## Local Setup

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Testing & Linting

```bash
pytest
ruff check .
```
