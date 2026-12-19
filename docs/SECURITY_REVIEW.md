# Security Review

## 1. Controls Implemented

| Area | Control | Location |
|---|---|---|
| Secret handling | Typed with Pydantic `SecretStr`; never emitted in `safe_summary()`, `/health`, or JSON logs. `.env` and `data/` excluded via `.gitignore`. | `backend/app/core/config.py`, `.gitignore` |
| CORS | Explicit methods (`GET`, `POST`, `OPTIONS`) and headers (`Content-Type`, `X-Admin-API-Key`, `X-Request-ID`); origins loaded from `CORS_ORIGINS`. | `backend/app/main.py` |
| Admin endpoint protection | `POST /api/rag/ingest` verifies `X-Admin-API-Key` using constant-time `secrets.compare_digest()`. Rejected outside `development` if no key is configured. | `backend/app/api/routes/rag.py` |
| Path traversal prevention | Both `POST /api/rag/ingest` (`RAG_ALLOWED_INGEST_ROOT`) and `load_document()` resolve canonical paths and reject any escape via `is_relative_to()`. | `backend/app/api/routes/rag.py`, `loaders.py` |
| File size & type limits | Allowlist `{.pdf, .txt, .md}` and max file size (`RAG_MAX_FILE_SIZE_MB`, default `25` MB) checked before reading file contents. | `backend/app/rag/ingestion/loaders.py` |
| Request validation | Pydantic length/range limits (`query` max 2000 chars, `top_k` 1–50, `event_id` max 128 chars, `document_type` max 64 chars). | `backend/app/schemas/rag.py` |
| Error sanitization | Unhandled exceptions return a generic JSON payload without stack traces or internal details. | `backend/app/core/exceptions.py` |
| Read-only DB guardrail | `inspect_schema.py` opens `SET TRANSACTION READ ONLY;` and queries only `information_schema` and `pg_catalog`. Zero LLM-generated SQL. | `scripts/database/inspect_schema.py` |
| PII isolation | Pinecone metadata excludes participant PII and unbounded raw text. Logs emit counts/timings/request IDs only. | `backend/app/rag/models.py`, `logging.py` |

## 2. Remaining Risks & Limitations

1. **No user authentication yet on `/api/rag/search` or `/chat`:** Acceptable for local/MVP development; add organiser authentication (JWT/session) before public production exposure.
2. **No rate limiting:** Add reverse-proxy or gateway rate limits prior to internet-facing deployment.
3. **Local `LocalChunkStore`:** Stored on disk (`data/processed/chunks_store.json`); ensure filesystem permissions restrict access in production or migrate to a dedicated managed store when scaling horizontally.
4. **Live Neon DB role permissions:** Verify the actual Neon credential is strictly `SELECT`-only on existing platform tables once provided.
