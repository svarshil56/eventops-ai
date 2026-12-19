# API Contract (Current Implementation)

All endpoints emit `X-Request-ID` in response headers for correlation with structured JSON logs.

## `GET /health`
- **Auth:** None (public liveness check)
- **Response (`200 OK`):**
  ```json
  {
    "status": "ok",
    "service": "EventOps AI",
    "version": "0.1.0",
    "environment": "development",
    "timestamp": "2026-12-20T00:00:00Z",
    "phase": "phase-0-foundation"
  }
  ```

## `GET /api/rag/health`
- **Auth:** None (exposes no secrets or credentials)
- **Response (`200 OK`):** `embedding_model`, `embedding_available`, `pinecone_configured`, `pinecone_available`, `namespace`, `chunk_size_tokens`, `chunk_overlap_tokens`, `ready`.
- Distinguishes application liveness (`GET /health`) from external dependency readiness (`ready`).

## `POST /api/rag/ingest`
- **Auth:** `X-Admin-API-Key` header required when `RAG_ADMIN_API_KEY` is set, or always outside `APP_ENV=development`.
- **Request:** `input_dir` (must resolve inside `RAG_ALLOWED_INGEST_ROOT`), optional `event_id`, optional `event_name`, `force` (`bool`).
- **Responses:**
  - `200 OK` — `RagIngestResponse` (`documents_processed`, `documents_ingested`, `documents_skipped`, `documents_failed`, `chunks_generated`, `vectors_upserted`, per-document `results`)
  - `400 Bad Request` — Invalid path / path traversal / missing directory
  - `403 Forbidden` — Missing or invalid admin API key
  - `503 Service Unavailable` — Embedding model or Pinecone unavailable

## `POST /api/rag/search`
- **Auth:** None (MVP; add organiser auth before public launch)
- **Request:** `query` (`1..2000` chars), optional `top_k` (`1..50`), optional `event_id` (max `128`), optional `document_type` (max `64`).
- **Responses:**
  - `200 OK` — `RagSearchResponse` (`query`, `top_k`, `results[]` with citations & similarity scores)
  - `422 Unprocessable Entity` — Validation error
  - `503 Service Unavailable` — Embedding model or Pinecone unavailable

## Not Yet Implemented
- LLM-synthesized answer endpoint (Phase 4)
- Live SQL intelligence endpoints (Phase 5)
- Proactive capacity alert endpoints (Phase 6)
