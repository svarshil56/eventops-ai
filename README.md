# EventOps AI

**EventOps AI** is a production-oriented AI event intelligence layer built on top of an existing event-management platform and its live Neon PostgreSQL database.

It does **not** rebuild event CRUD, registrations, or volunteer management. Instead, it provides three focused MVP capabilities:

1. **Document-Grounded RAG** — Answer organiser questions from rulebooks, policies, guidelines, and FAQs with source citations and explicit abstention when information is unavailable.
2. **Live Database Intelligence** — Answer operational metric questions (registration counts, capacity utilisation, cross-event comparisons) via predefined, parameterized, read-only SQL queries.
3. **Proactive Registration Alerts** — Detect events approaching configured registration capacity thresholds deterministically, prevent duplicates, and persist alert history.

## Current Status

**Phase 2 — RAG Ingestion & Dense Retrieval** (implemented & offline-tested; live Neon, Pinecone, and source documents awaiting credentials/files).

See [docs/DATA_QUALITY_REPORT.md](docs/DATA_QUALITY_REPORT.md) for current integration readiness.

## Repository Structure

```text
eventops-ai/
├── frontend/          # Next.js (App Router) + TypeScript + Tailwind CSS
├── backend/           # Python + FastAPI + Pydantic
├── data/              # Local documents, processed artifacts, evaluation sets (gitignored)
├── scripts/           # Operational scripts for ingestion, DB inspection, evaluation
├── docs/              # Architecture, decisions, and development docs
├── .github/workflows/ # CI workflows
├── docker-compose.yml # Local multi-service container setup
├── .env.example       # Environment variable template
└── .gitignore
```

## Quick Start (Phase 0)

### 1. Environment Variables

```bash
cp .env.example .env
```

### 2. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify: `GET http://localhost:8000/health`

### 3. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open: `http://localhost:3000`

### 4. Document Ingestion CLI (Phase 2)

```bash
cd backend
# Dry run (extract & chunk only — no Pinecone credentials required):
python -m app.rag.ingestion.cli --source ../data/documents/ --dry-run

# Inspect ingestion manifest status:
python -m app.rag.ingestion.cli --status

# Live run (requires requirements-rag.txt and Pinecone env vars):
python -m app.rag.ingestion.cli --source ../data/documents/
```

### 5. Running Tests

```bash
# Backend lint & unit tests
cd backend
ruff check . ../scripts
pytest

# Frontend typecheck, lint & production build
cd frontend
npm run typecheck
npm run lint
npm run build
```

### 6. Docker Compose (Optional)

```bash
docker compose up --build
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [RAG Pipeline (Phase 2)](docs/RAG_PIPELINE.md)
- [Evaluation Methodology](docs/EVALUATION.md)
- [Database Schema (Phase 1)](docs/DATABASE_SCHEMA.md)
- [Registration Metrics (Phase 1)](docs/REGISTRATION_METRICS.md)
- [Data Quality Report (Phase 1)](docs/DATA_QUALITY_REPORT.md)
- [Development Workflow & Phases](docs/DEVELOPMENT.md)
- [Architectural Decisions (ADRs)](docs/DECISIONS.md)
- [Backend Guide](backend/README.md)
- [Frontend Guide](frontend/README.md)

### Optional Heavy RAG Dependencies

For live Sentence Transformers embeddings and Pinecone indexing:

```bash
pip install -r backend/requirements-rag.txt
```
