# Upload Architecture

- **Frontend Queue (`UploadManagerContext.tsx`):** Root-mounted context preserving active uploads across route transitions, max concurrency `2`, duplicate-file key guard (`name:size:lastModified`), real byte-level `XMLHttpRequest` progress (`xhr.upload.onprogress`), real `xhr.abort()` cancellation, retry, and remove.
- **Persistent Activity Indicator (`ActivityIndicator.tsx`):** macOS-inspired header popover showing real upload progress, backend processing stages, and item controls.
- **Backend Endpoints (`backend/app/api/routes/uploads.py`):** `POST /api/rag/upload` (`202 Accepted`), `GET /api/rag/uploads`, `GET /api/rag/uploads/{job_id}`.
- **Job processing:** Standard uploads report `queued` → `extracting` → `indexing` → `completed` / `failed`; demo uploads also report a `chunking` stage. `UploadJobStore` is in-memory, so backend jobs do not survive a restart.
- **Note:** Client upload queue does not survive browser refreshes or closed tabs.
