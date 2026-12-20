# Frontend Performance Report

- **Non-blocking uploads:** File parsing, chunking, and indexing stay strictly on the backend; the browser streams raw file bytes asynchronously via `XMLHttpRequest`.
- **Non-blocking AI Assistant:** Immediate user message display, async `fetch` with `15s` `AbortController` timeout, independent loading indicator, and navigation remains responsive during generation.
- **No fake streaming or simulated progress:** Progress bars reflect real `xhr.upload.onprogress` bytes; backend stages reflect real polled job states (`2s` interval).
- **Verified checks:** `npm run typecheck`, `npm run lint`, clean `next build`, and backend `pytest` including `test_upload_jobs.py`.
