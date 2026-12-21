# Frontend Performance Report (Historical)

> Historical implementation/verification snapshot, not a current CI result. The Clerk `colorText` type error is fixed; current `npm run typecheck`, `npm run lint`, and `npm run build` pass. The upload/search routes described below remain in source but are redirected by current middleware; their runtime performance is not currently exposed or verified.

- **Non-blocking uploads:** File parsing, chunking, and indexing stay strictly on the backend; the browser streams raw file bytes asynchronously via `XMLHttpRequest`.
- **Non-blocking AI Assistant:** Immediate user message display, async `fetch` with `15s` `AbortController` timeout, independent loading indicator, and navigation remains responsive during generation.
- **No fake streaming or simulated progress:** Progress bars reflect real `xhr.upload.onprogress` bytes; backend stages reflect real polled job states (`2s` interval).
- **Verified checks:** `npm run typecheck`, `npm run lint`, clean `next build`, and backend `pytest` including `test_upload_jobs.py`.
