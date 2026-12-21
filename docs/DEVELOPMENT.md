# Development Guide

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer and npm
- External credentials are optional for local demo mode. Live RAG needs Qdrant and a configured embedding/LLM provider; live SQL needs Neon.

## Local setup

Create a backend virtual environment, install the backend dependencies, then run FastAPI:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. To run with deterministic synthetic fixtures and no external services, use `.\scripts\start_demo.ps1` from the repository root.

## Validation commands

```powershell
cd backend
pytest
ruff check . ..\scripts
```

```powershell
cd frontend
npm run typecheck
npm run lint
npm run build
```

For read-only integration checks, see [INTEGRATION_VERIFICATION.md](INTEGRATION_VERIFICATION.md). `scripts/verify_integrations.py` still checks the legacy Pinecone, Sentence Transformers, and Hugging Face paths; use `scripts/verify_qdrant.py` separately for the current Qdrant configuration.

## Current implementation boundaries

- Qdrant is the default vector store; Gemini is the configured embedding and answer-generation provider.
- Neon queries use an allowlist of parameterized read-only SQL. Five registry queries are schema-validated; capacity remains unresolved.
- Alert records are in-memory and are not persisted across restarts. The live database has no authoritative event-capacity field, so live capacity alerts cannot be produced.
- `POST /api/rag/search` returns dense results; `POST /api/rag/ask` and document queries use hybrid retrieval and grounded answer generation.
- The current frontend exposes the public `/` landing page and `/chat`; `/overview` redirects to `/`, while `/knowledge`, `/intelligence`, `/alerts`, and `/status` are redirected to `/` by middleware. Their components and backend APIs remain in source. There is no indexed-document listing endpoint.
