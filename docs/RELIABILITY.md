# Reliability & Failure Handling

```mermaid
flowchart LR
    UI["Frontend (15s AbortController Timeout)"] --> API["FastAPI Threadpool Routes"]
    API --> Retry["retry_with_backoff (3x, Exp. Backoff)"]
    Retry --> PC["Pinecone Vector Store"]
    API --> Emb["SentenceTransformerEmbedder (Lazy Load)"]
    API --> Store["LocalChunkStore (JSON)"]
```

## Implemented Safeguards

1. **Non-blocking route execution:** Sync RAG routes (`rag_health`, `ingest_documents`, `search_documents`) use standard `def` handlers so FastAPI dispatches them to its worker threadpool instead of blocking the asyncio event loop.
2. **Bounded retries with exponential backoff:** `backend/app/core/retry.py` retries transient `ConnectionError`/`TimeoutError` calls in `PineconeVectorStore.upsert()` and `query()` (configurable via `EXTERNAL_RETRY_ATTEMPTS=3`, `EXTERNAL_RETRY_BASE_DELAY_SECONDS=0.5`). Non-retryable validation/auth errors fail immediately.
3. **Frontend request timeout:** `frontend/src/services/rag.ts` cancels stalled requests after `15s` via `AbortController` and surfaces a clear timeout message.
4. **Upsert-first safe replacement:** Ingestion always upserts new vectors before marking or pruning obsolete chunk IDs, preventing data loss on mid-run failures.
5. **Separated health checks:**
   - `GET /health` reports process liveness (always fast, no external calls).
   - `GET /api/rag/health` reports embedding model and Pinecone readiness.
6. **Graceful degradation:** Missing Pinecone config or model unavailability returns structured `503 Service Unavailable` rather than crashing the process.

## Known Limitations

- No circuit breaker yet (deferred until live traffic patterns are observed).
- Live Neon retry/pool behavior will be tuned after real schema inspection in Phase 1 live verification.
