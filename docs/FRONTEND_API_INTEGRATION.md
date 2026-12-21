# Frontend API Integration

The current interactive route, `/chat`, calls `POST /api/assistant/query` through `frontend/src/services/assistant.ts`. Endpoint URLs and request timeouts are centralized in `frontend/src/lib/env.ts`, and the assistant client attaches a Clerk Bearer token when one is available.

Other API clients and page components remain in the repository:

- `health.ts` — backend, RAG, and alert health requests.
- `rag.ts` — document search, grounded ask, and intelligence queries.
- `alerts.ts` — alert list and lifecycle actions.
- `contexts/UploadManagerContext.tsx` — multipart uploads with progress, cancel/retry, and upload-job polling.

The current middleware redirects `/knowledge`, `/intelligence`, `/alerts`, and `/status` to `/`, so those pages and clients are not currently exposed in the frontend. The backend routes remain available to authenticated API clients. `GET /api/rag/documents` (an indexed-document catalog with chunk counts/timestamps) does not exist.
