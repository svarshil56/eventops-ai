# Deployment Guide

This repository contains a FastAPI backend and Next.js frontend. Deployment requires provider credentials and environment-specific configuration; local demo mode is not a production substitute.

## Runtime services

1. **Backend:** FastAPI (`backend/Dockerfile`), typically port `8000`.
2. **Frontend:** Next.js (`frontend/Dockerfile`), typically port `3000`.
3. **Neon PostgreSQL:** Existing platform database, accessed through a read-only role.
4. **Qdrant:** Primary vector store; use an existing collection whose dimensions match the configured embedder.
5. **Gemini:** Preferred embedding and answer-generation provider. Hugging Face and Pinecone remain optional adapters.

No alert-table migration is currently required or applied: alerts are held in process memory. The proposal in [ALERT_DATABASE_SCHEMA.md](ALERT_DATABASE_SCHEMA.md) is not production state.

## Deployment sequence

1. Configure a read-only `DATABASE_URL`, Qdrant credentials, `GEMINI_API_KEY`, and the collection/embedding settings. See [CREDENTIAL_ONBOARDING.md](CREDENTIAL_ONBOARDING.md).
2. Configure and verify Clerk for the frontend and backend (`NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`, `CLERK_AUTH_ENABLED`, `CLERK_JWKS_URL`, and authorized parties). Clerk is disabled by default.
3. Set production `CORS_ORIGINS`, `RAG_ADMIN_API_KEY`, and `ALERT_ADMIN_API_KEY`; keep all secrets in the hosting platform's secret manager.
4. Set `NEXT_PUBLIC_API_URL` to a browser-reachable HTTPS backend URL.
5. Inspect current external integrations with `scripts/verify_neon.py` and `scripts/verify_qdrant.py`. The aggregate `scripts/verify_integrations.py` still checks legacy Pinecone/ST/Hugging Face providers and does not verify the current Qdrant/Gemini combination.
6. Ingest approved documents using the Qdrant-specific workflow in [RAG_PIPELINE.md](RAG_PIPELINE.md). Review the special RuleBook-folder script's local-store and payload behavior before running it.
7. Check public `GET /health`; use an authenticated Clerk operator (`admin` or `org:admin`) for `GET /api/system/status`, `GET /api/rag/health`, and `GET /api/alerts/health`. These endpoints provide different levels of liveness/configuration/readiness.

## Production limitations to resolve

- The live database has no authoritative event capacity field. Live capacity utilisation and alerts cannot be enabled from registration counts alone.
- Alert records are in-memory and are lost on process restart; do not rely on them as a durable notification system.
- Enforce authentication and rate limiting at the application or gateway before public exposure. The API's local-development auth bypass is not appropriate for production.
