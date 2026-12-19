# Development Guide

## Prerequisites

- Python 3.11+ (tested on 3.13.12)
- Node.js 20+ and npm (tested on Node 22.14.0 / npm 11.6.2)
- Docker & Docker Compose (optional, for containerized development)

## Branch & Commit Discipline

Work proceeds phase by phase. Commit and push incrementally as logical units are completed and verified so the repository history reflects continuous engineering progress.

## Phase Checklist

- [x] **Phase 0** — Repository foundation, FastAPI health endpoint, Next.js shell, docs, CI, Docker Compose
- [~] **Phase 1** — Data preparation tooling, SQL templates, extraction scripts, and docs complete (live Neon inspection & real document extraction pending credentials/files)
- [~] **Phase 2** — Modular ingestion, chunking, embeddings, Pinecone adapter, dense retriever, and API complete (offline-tested; live Pinecone & model verification pending credentials)
- [ ] **Phase 3** — Evaluation suite + BM25 + RRF + metadata filters + reranking
- [ ] **Phase 4** — Grounded LLM generation, citations, abstention
- [ ] **Phase 5** — Live SQL tools & query routing
- [ ] **Phase 6** — Proactive registration capacity alerts
- [ ] **Phase 7** — Full frontend integration
- [ ] **Phase 8** — Final validation, security, performance, deployment

## Running Checks Locally

### Backend
```bash
cd backend
pytest
```

### Frontend
```bash
cd frontend
npm run lint
npm run build
```
