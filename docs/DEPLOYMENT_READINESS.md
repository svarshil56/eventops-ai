# Deployment Readiness

## Configuration

| Variable(s) | Service | Purpose |
|---|---|---|
| `APP_ENV`, `CORS_ORIGINS` | Backend | Runtime environment and allowed browser origins. |
| `DATABASE_URL` | Neon | Read-only access for allowlisted operational SQL. |
| `QDRANT_URL`, optional `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME`, `QDRANT_NAMESPACE` | Qdrant | Primary vector-store connection and collection. |
| `GEMINI_API_KEY`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_DIMENSION`, `LLM_MODEL_NAME` | Gemini | Embedding and answer-generation provider. |
| `RAG_ADMIN_API_KEY`, `ALERT_ADMIN_API_KEY` | Backend | Protect administrative ingestion/evaluation workflows. |
| `CLERK_AUTH_ENABLED`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES` | Backend | Enforce verified Clerk JWTs on protected APIs. |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY` | Frontend | Enable Clerk sign-in and protected UI routes. |
| `NEXT_PUBLIC_API_URL` | Frontend | Browser-reachable backend base URL. |

Use the root `.env.example` for the supported settings. Do not copy secret values into documentation or `NEXT_PUBLIC_*` variables.

## Before public deployment

1. Use a least-privilege read-only database role and confirm the parameterized query registry still matches the live schema.
2. Confirm Qdrant collection vector size and distance match the configured embedding model.
3. Enable Clerk on both the frontend and backend; verify protected routes reject unauthenticated requests. Authentication is disabled by default for local development.
4. Configure HTTPS, CORS, provider secrets, and gateway/application rate limits.
5. Run the current backend tests, Ruff, frontend typecheck, lint, and production build.
6. Smoke-test SQL and RAG with approved non-sensitive data; do not infer successful provider connectivity from configuration flags alone.

## Known blockers and limits

- `EVENT_CAPACITY_UTILISATION` is not schema-validated because no authoritative capacity source exists; it returns null capacity/utilisation.
- Alert records are stored in process memory, not Neon, and are lost on restart.
- The proposed schema in [ALERT_DATABASE_SCHEMA.md](ALERT_DATABASE_SCHEMA.md) is not applied. Do not run its migration without approval.
- `scripts/verify_integrations.py` checks legacy providers. Use `scripts/verify_qdrant.py` for Qdrant, and check Gemini through the live RAG endpoints.
