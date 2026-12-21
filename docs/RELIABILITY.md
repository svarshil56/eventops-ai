# Reliability & Failure Handling

```mermaid
flowchart LR
    UI["Frontend (15s AbortController Timeout)"] --> API["FastAPI Threadpool Routes"]
    API --> Retry["retry_with_backoff (3x, Exp. Backoff)"]
    Retry --> PC["Qdrant Vector Store (default)"]
    API --> Emb["Gemini Embedder (default)"]
    API --> Store["LocalChunkStore (JSON)"]
```

## Implemented Safeguards

1. **Non-blocking route execution:** Sync RAG routes (`rag_health`, `ingest_documents`, `search_documents`) use standard `def` handlers so FastAPI dispatches them to its worker threadpool instead of blocking the asyncio event loop.
2. **Bounded retries with exponential backoff:** `backend/app/core/retry.py` retries transient network/timeout failures in provider calls, including Qdrant and Gemini adapters. Defaults are `EXTERNAL_RETRY_ATTEMPTS=3` and `EXTERNAL_RETRY_BASE_DELAY_SECONDS=0.5`; non-retryable validation/auth errors fail immediately.
3. **Frontend request timeout:** `frontend/src/services/rag.ts` cancels stalled requests after `15s` via `AbortController` and surfaces a clear timeout message.
4. **Upsert-first safe replacement:** Ingestion always upserts new vectors before marking or pruning obsolete chunk IDs, preventing data loss on mid-run failures.
5. **Separated health checks:**
   - `GET /health` reports process liveness (always fast, no external calls).
   - Operator-authenticated `GET /api/rag/health` probes embedder and selected vector-store readiness. Its `pinecone_configured` / `pinecone_available` field names are legacy API names, even when Qdrant is selected.
6. **Graceful degradation:** RAG requests return structured `503 Service Unavailable` when required embedding, vector-store, or LLM services are unavailable rather than crashing the process.

## Known Limitations

- No circuit breaker yet (deferred until live traffic patterns are observed).
- Operator-authenticated `GET /api/system/status` reports configuration flags rather than probing every provider. Use the dedicated health/verification routes for actual readiness.
- The database executor opens a read-only transaction per query and retries transient failures; it does not use a connection pool.
- Alert records are in-memory, and the application does not start the monitoring scheduler automatically.
