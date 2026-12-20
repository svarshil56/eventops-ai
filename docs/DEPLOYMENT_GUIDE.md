# Deployment Guide

> Do **not** deploy or apply production migrations until live credentials, real documents, and authentication/rate limiting are configured.

## Services Required
1. **Backend (FastAPI):** `backend/Dockerfile` — port `8000`.
2. **Frontend (Next.js):** `frontend/Dockerfile` — port `3000`.
3. **Neon PostgreSQL:** Existing platform DB (read-only role) + separate approved `eventops_ai.alerts` table.
4. **Pinecone Serverless Index:** Provisioned explicitly via `scripts/ingestion/provision_pinecone.py`.
5. **Hugging Face Inference API:** Configured via `HF_TOKEN` and `LLM_MODEL_NAME`.

## Recommended Sequence
1. Copy `.env.example` → `.env` and populate production credentials (use a **read-only** Neon role for operational queries).
2. Install heavy RAG deps in backend image/venv: `pip install -r backend/requirements-rag.txt`.
3. Run `python scripts/database/inspect_schema.py` and verify SQL registry mappings.
4. Provision Pinecone explicitly: `python scripts/ingestion/provision_pinecone.py`.
5. Ingest real documents: `python -m app.rag.ingestion.cli --source ../data/documents/`.
6. Configure production `CORS_ORIGINS`, `RAG_ADMIN_API_KEY`, `ALERT_ADMIN_API_KEY`, and organiser authentication/rate limiting at the API gateway.
7. Set browser-reachable `NEXT_PUBLIC_API_URL` for the Next.js frontend.
8. Verify liveness (`GET /health`) and readiness (`GET /api/system/status`, `GET /api/rag/health`, `GET /api/alerts/health`).
