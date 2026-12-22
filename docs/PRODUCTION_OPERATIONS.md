# i.FEST SAARTHI Production Deployment

The production Compose file runs the standalone Next.js server, the FastAPI API and a separate durable worker. The default Compose file remains for development. Production requires an HTTPS reverse proxy or managed ingress in front of the loopback-bound ports.

## Prepare the environment

Create an untracked `.env.production` using `.env.production.example`. Set real values through your secret manager. Never commit this file. `DATABASE_URL` must use a read-only festival database role. `STATE_DATABASE_URL` must point to a separate application-owned database with access to the SAARTHI tables. Use TLS for remote database connections. The API and worker must share the same state database, vector collection and namespace.

Run `backend/migrations/001_application_state.sql` against the state database with a migration role before starting services. Grant the runtime role only the permissions required on the two tables. The worker stores pending uploads in the state database and removes the content after processing. Configure database backups, retention and access controls accordingly.

Set `SITE_URL` and `NEXT_PUBLIC_API_URL` to the public HTTPS origins. Configure a production Clerk instance and matching issuer, JWKS URL, authorized parties and keys. The frontend public values are embedded at build time. Set `CORS_ORIGINS` to the site origin and include it in `CLERK_AUTHORIZED_PARTIES`.

The API also requires separate `RAG_ADMIN_API_KEY` and `ALERT_ADMIN_API_KEY` values and a `METRICS_TOKEN`, each at least 32 characters. Configure the answer-generation provider credentials required by the selected model. These admin and metrics tokens are API-only; the worker does not need them.

Before contacting any services, run the offline configuration check from `backend`.

```powershell
.\.venv\Scripts\python.exe -m app.production_preflight ..\.env.production
```

The check rejects missing or placeholder values, test Clerk keys, non-HTTPS service URLs, PostgreSQL URLs without TLS, and staging namespaces. It does not verify credentials, connectivity or permissions. Use a separate hosted staging Blueprint and credentials for real-provider and sign-in checks as described in `docs/RENDER_DEPLOYMENT.md`.

## Stage and verify

Use a fresh Qdrant collection and `QDRANT_NAMESPACE` for each staged index. Create the collection with the configured embedding dimension, then ingest the original source documents. A new state database has no chunks until ingestion completes. The root `IFEST_2026_RAG_KNOWLEDGE_BASE.md` can be ingested if it is the intended source. Review source coverage before launch.

For example, after loading the staging settings into the environment and installing backend dependencies, run from `backend`.

```powershell
@'
from app.core.config import get_settings
from app.rag.service import build_qdrant_store
s = get_settings()
build_qdrant_store(s, expected_dimension=s.embedding_dimension).ensure_collection(s.embedding_dimension)
'@ | .\.venv\Scripts\python.exe -
\.\.venv\Scripts\python.exe -m app.rag.ingestion.cli --file ..\IFEST_2026_RAG_KNOWLEDGE_BASE.md --dry-run
\.\.venv\Scripts\python.exe -m app.rag.ingestion.cli --file ..\IFEST_2026_RAG_KNOWLEDGE_BASE.md
```

Ingestion sends document text to the configured embedding provider and writes the selected index. Stop the worker during manual CLI ingestion to avoid concurrent indexing. Evaluate retrieval against verified questions before switching traffic.

From the repository root, build and start the services after the migration and indexing are complete.

```powershell
docker compose --env-file .env.production -f docker-compose.production.yml build
docker compose --env-file .env.production -f docker-compose.production.yml up -d
docker compose --env-file .env.production -f docker-compose.production.yml ps
```

Set `SAARTHI_ENV_FILE=.env.production` in the environment file. Route the site and API HTTPS origins to ports 3000 and 8000. Configure trusted proxy addresses for Uvicorn, request body limits, distributed rate limiting and TLS at the ingress. Application rate limits are process-local and depend on the trusted client IP. Do not trust forwarded headers from arbitrary clients.

## Operate and roll back

`/health` reports process liveness. `/ready` checks the festival database, vector collection, state schema and indexed chunks. It does not verify a live Gemini generation or a Clerk sign-in. Verify sign-in, a grounded answer, a live aggregate query, upload completion and the worker heartbeat in staging. Set `METRICS_TOKEN` to enable `/metrics` with a bearer token. Scrape it over the private network and alert on 5xx/429 rates and latency. Collect structured API and worker logs and alert on worker failures and provider quotas through the hosting platform.

## Optional Docker monitoring overlay

For a Docker host, `docker-compose.monitoring.yml` provides Prometheus and Alertmanager with loopback-only management ports. Set `SAARTHI_METRICS_TOKEN_FILE` to a private file containing the exact backend `METRICS_TOKEN` and `SAARTHI_ALERT_WEBHOOK_URL_FILE` to a private file containing an approved HTTPS Alertmanager-compatible webhook URL. Supply these paths through the deployment environment. Keep both files outside the repository. Slack and email require an appropriate Alertmanager receiver configuration or a webhook adapter.

After selecting the host and configuring its secrets, combine the overlay with the production Compose file using the same project name. Verify target health and send a synthetic alert to the approved receiver before routing traffic. Configure ingress-level 429 telemetry separately because requests rejected at the gateway never reach the API. Management ports must remain private.

Keep the previous image versions, collection and namespace. Roll back by restoring the previous configuration and images, then verify readiness and a sample query. Test database restoration and the rollback procedure before public launch. Never reuse the staging namespace for unrelated documents.
