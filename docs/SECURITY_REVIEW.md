# Security Controls and Deployment Risks

This is an implementation-oriented checklist, not a penetration-test certification.

## Controls present in the code

| Area | Current control |
|---|---|
| Secret handling | Settings use Pydantic `SecretStr`; safe summaries omit secret values. `.env` and local data are ignored by Git. |
| CORS | Explicit origins, methods, and headers are configured in `backend/app/main.py`. |
| Clerk authentication | RS256 JWT verification is implemented. It is **disabled by default**; protected API routes allow a local-dev identity unless Clerk is enabled. Demo mode has an explicit bypass. |
| Admin workflows | Directory ingestion and manual alert evaluation check admin keys according to environment; uploads also enforce an admin key outside development/demo. |
| Path and upload safety | Ingestion is constrained to `RAG_ALLOWED_INGEST_ROOT`; supported upload types are PDF/TXT/MD, with a default 25 MB size limit and sanitized filenames. |
| Request validation | Pydantic bounds constrain query length and retrieval parameters. |
| Database access | Operational SQL is allowlisted, parameterized, guarded as `SELECT`/`WITH` only, and executed in a read-only transaction with a timeout and row limit. |
| Error/log handling | Request IDs are logged; exception responses are sanitized. Application logs should not contain secrets or full document text. |
| Vector payloads | The shared ingestion pipeline stores source metadata in Qdrant and full chunk text in the local chunk store. The specialized `ingest_rulebook_folder.py` writes chunk text into Qdrant payloads. |

## Data handling considerations

- The knowledge base and some event documents contain names and organizer/member contact details. Full document text is sent to the configured embedding/LLM provider when those operations run; ingest only material approved for that provider and deployment.
- The Qdrant payload for the specialized RuleBook-folder script contains full chunk text. Restrict collection access and account for that text when setting retention or sharing the collection.
- The standard ingestion path keeps text in `data/processed/chunks_store.json`, which needs appropriate filesystem permissions and backup/retention handling.
- SQL intelligence is intentionally limited to operational aggregates and event metadata; it must not be expanded to expose participant contact fields without a separate privacy review.

## Risks to address before public production exposure

1. Enable and verify Clerk for the frontend and backend. The default local-development configuration does not authenticate protected routes.
2. Add gateway/application rate limits and abuse monitoring.
3. Use a least-privilege read-only Neon role and verify provider access boundaries.
4. Protect Qdrant and local chunk-store access; do not treat document payloads as non-sensitive merely because they are not attendee registration rows.
5. Alerts and upload jobs are process-local and are lost on restart; do not rely on them as durable records.
6. The current schema has no event capacity source, so no live capacity alerts can be trusted or generated.

The proposed alert schema in [ALERT_DATABASE_SCHEMA.md](ALERT_DATABASE_SCHEMA.md) is not applied. Do not execute it without explicit approval.
