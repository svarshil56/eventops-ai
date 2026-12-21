# API Contract

All responses include an `X-Request-ID` header. Protected routes use the `CurrentUserDep` dependency: when Clerk is enabled they require a valid Bearer JWT; with Clerk unconfigured in local development they allow a local-dev identity. Demo mode explicitly bypasses Clerk. Configure authentication before exposing the service publicly.

## Health and status

| Method and path | Auth | Purpose |
|---|---|---|
| `GET /health` | None | Process liveness and service metadata. |
| `GET /api/system/status` | Operator | Reports configured/operational flags for backend, Neon, Qdrant, Gemini, Clerk, and the monitoring worker. These flags are primarily configuration checks, not a full external-service smoke test. |
| `GET /api/rag/health` | Operator | Probes the selected embedder and vector-store readiness. |
| `GET /api/alerts/health` | Operator | Reports alert subsystem configuration and last evaluation. |

`GET /health` returns `status`, `service`, `version`, `environment`, `timestamp`, and a legacy `phase` field whose schema default remains `phase-0-foundation`; that value is not a current maturity indicator. The system-status response contains service rows; it does not expose credentials. Operator routes require a verified `admin` or `org:admin` role in staging/production; local development and explicit demo mode follow the auth dependency's configured bypass.

## RAG

| Method and path | Auth | Purpose |
|---|---|---|
| `POST /api/rag/ingest` | Current user + admin key policy | Ingest supported files from a path inside `RAG_ALLOWED_INGEST_ROOT`. |
| `POST /api/rag/search` | Current user | Dense semantic search; accepts `query`, optional `top_k` (1–50), `event_id`, and `document_type`. |
| `POST /api/rag/ask` | Current user | Hybrid retrieval followed by grounded answer generation; accepts `question`, optional `top_k` (1–20), `event_id`, and `document_type`. |
| `POST /api/rag/upload` | Current user + upload admin-key policy | Accept one PDF/TXT/MD file and enqueue background ingestion; returns `202 Accepted`. |
| `GET /api/rag/uploads` | Current user | List recent upload jobs. |
| `GET /api/rag/uploads/{job_id}` | Current user | Read one upload job. |

`POST /api/rag/ingest` requires `RAG_ADMIN_API_KEY` when configured and always requires it outside `APP_ENV=development`. Uploads require that key outside development and demo. The upload allowlist is PDF/TXT/MD and the maximum size defaults to 25 MB.

`GET /api/rag/health` preserves the legacy response properties `pinecone_configured` and `pinecone_available`; they describe the selected vector store and may therefore describe Qdrant. Do not treat those names as a provider guarantee.

## Intelligence and unified assistant

| Method and path | Auth | Purpose |
|---|---|---|
| `POST /api/intelligence/query` | Operator | Route a query to allowlisted SQL, RAG, or both. |
| `POST /api/assistant/query` | Current user | Unified assistant; returns public festival answers, document-grounded answers, live SQL results, or a supported combination. |

General i.FEST overview questions may be answered by a small deterministic catalogue with links to official sources, without calling RAG or SQL. Detailed questions (including rules, leadership, committee, and senior/junior core directories) go through document retrieval; live counts and schedules use the SQL registry. SQL operations are selected from `backend/app/intelligence/query_registry.py` and executed as parameterized read-only queries. `schema_validated` is returned per operation. The capacity query currently returns `NULL` capacity/utilisation because the live event schema has no authoritative capacity source.

In development, the assistant response includes subsystem execution details and latency diagnostics. In staging/production, the route returns a reduced public response and omits those internal diagnostics.

## Alerts

| Method and path | Auth | Purpose |
|---|---|---|
| `GET /api/alerts` | Current user | List all alert records. |
| `GET /api/alerts/active` | Current user | List active alerts. |
| `GET /api/alerts/history` | Current user | List acknowledged/resolved alerts. |
| `PATCH /api/alerts/{alert_id}/acknowledge` | Current user | Acknowledge an alert. |
| `PATCH /api/alerts/{alert_id}/resolve` | Current user | Resolve an alert. |
| `POST /api/alerts/evaluate` | Current user + admin key policy | Trigger a capacity evaluation. |

Alert records are currently process-local in memory. Since capacity is unavailable in the live schema, a production evaluation skips events with missing capacity and creates no live capacity alerts. `ALERT_ADMIN_API_KEY` (or the configured RAG admin key) is required for manual evaluation outside development.

## Common errors and constraints

- `400` — invalid or out-of-root ingestion path, unsupported/empty upload.
- `401` — missing or invalid Clerk Bearer token when Clerk authentication is enabled.
- `403` — operator role is missing or the endpoint's admin-key policy is not satisfied.
- `413` — uploaded file exceeds the configured maximum.
- `422` — request schema validation failure.
- `503` — required RAG provider/vector store or database is unavailable.
- Alert lifecycle conflicts return `409`; missing alert IDs return `404`.
