# Async Processing Architecture

- `POST /api/rag/upload` saves the sanitized file, creates a tracked `UploadJob`, returns `202 Accepted` immediately, and dispatches `_process_upload_job` via FastAPI `BackgroundTasks` (no Redis or Celery).
- Job states are exposed via `GET /api/rag/uploads/{job_id}`. Standard uploads currently transition from `queued` to `extracting`, then `indexing`, then `completed` / `failed`; demo uploads also report a `chunking` stage.
- In `DEMO_MODE=true`, uploaded documents are indexed into the isolated in-memory vector store and BM25 index is rebuilt so they become immediately searchable.
- **Durability limitation:** `UploadJobStore` is single-process in-memory; jobs do **not** survive server restarts. Durable multi-replica deployments should persist jobs in PostgreSQL.
