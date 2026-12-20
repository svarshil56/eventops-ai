# Async Processing Architecture

- `POST /api/rag/upload` saves the sanitized file, creates a tracked `UploadJob`, returns `202 Accepted` immediately, and dispatches `_process_upload_job` via FastAPI `BackgroundTasks` (no Redis or Celery).
- Real processing stages exposed via `GET /api/rag/uploads/{job_id}`: `queued` → `extracting` → `chunking` → `indexing` → `completed` / `failed`.
- In `DEMO_MODE=true`, uploaded documents are indexed into the isolated in-memory vector store and BM25 index is rebuilt so they become immediately searchable.
- **Durability limitation:** `UploadJobStore` is single-process in-memory; jobs do **not** survive server restarts. Durable multi-replica deployments should persist jobs in PostgreSQL.
