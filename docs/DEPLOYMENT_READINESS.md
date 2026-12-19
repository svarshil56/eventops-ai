# Deployment Readiness Checklist

## Required Environment Variables

| Variable | Service | Required For |
|---|---|---|
| `APP_ENV`, `CORS_ORIGINS` | Backend | All environments (`production` enforces `RAG_ADMIN_API_KEY`) |
| `RAG_ADMIN_API_KEY` | Backend | Protecting `POST /api/rag/ingest` |
| `RAG_ALLOWED_INGEST_ROOT`, `RAG_MAX_FILE_SIZE_MB` | Backend | File ingestion guardrails |
| `DATABASE_URL` | Neon PostgreSQL | Phase 1+ read-only schema & SQL metrics |
| `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE` | Pinecone | Phase 2+ dense retrieval |
| `EMBEDDING_MODEL_NAME`, `EMBEDDING_NORMALIZE` | Embeddings | Phase 2+ (`requirements-rag.txt`) |
| `NEXT_PUBLIC_API_URL` | Frontend | Browser-reachable backend URL |

## Pre-Deployment Blockers (Must Complete First)

1. Provision read-only Neon PostgreSQL role and validate live schema (`docs/DATABASE_SCHEMA.md`).
2. Provision Pinecone index explicitly via `scripts/ingestion/provision_pinecone.py`.
3. Collect, inspect, and ingest real event rulebooks/FAQs (`data/documents/`).
4. Add organiser authentication and rate limiting before exposing `/api/rag/search` publicly.
5. Verify HTTPS, production `CORS_ORIGINS`, and Docker networking (browser-reachable `NEXT_PUBLIC_API_URL`).
6. Complete Phases 3–6 (hybrid retrieval + measured eval, grounded LLM answers, SQL tools, capacity alerts).
