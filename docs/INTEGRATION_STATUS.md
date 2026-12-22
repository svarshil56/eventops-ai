# Integration Status

This describes the current implementation and known verification limits. External-service credentials can change; rerun the documented checks before treating an integration as operational.

| Component | Current implementation | Verification / limitation |
|---|---|---|
| FastAPI and configuration | Implemented | Validate locally with backend tests and Ruff. |
| Neon SQL intelligence | Read-only executor and parameterized query registry | Schema snapshot validates five of six registered queries; capacity is unvalidated because the event schema has no authoritative capacity field. Re-inspect before relying on live counts. |
| Qdrant | Default vector-store adapter | Local i.FEST ingestion and hybrid retrieval were smoke-tested in the previous session. `scripts/verify_qdrant.py` checks connectivity/collection metadata without modifying vectors. |
| Gemini embeddings and answer generation | Default provider adapters via REST | Previous session confirmed the configured i.FEST retrieval path. Recheck with `/api/rag/health` and a non-sensitive `/api/rag/ask` request before a new deployment. |
| Pinecone, Sentence Transformers, Hugging Face | Optional legacy/alternate adapters | The aggregate verifier still checks these older paths; they are not the current default stack. |
| Hybrid retrieval, citations, abstention | Implemented | Covered by backend tests; no verified relevance/correctness benchmark scores are published. |
| Alerts | Engine, lifecycle, durable state repository, and separate worker exist | Durable records require `STATE_DATABASE_URL` and the state migration; the worker must run. Live capacity remains unavailable because the festival schema has no authoritative capacity source. |
| Clerk | Frontend and backend support exists | Disabled by default for local development; enable and verify both sides before public deployment. |
| Frontend | Overview, chat, knowledge, intelligence, alerts, and status routes exist | Run current typecheck, lint, and build commands; historical frontend reports are not proof of the current worktree. |

For safe provider-specific checks, see [INTEGRATION_VERIFICATION.md](INTEGRATION_VERIFICATION.md). The committed/generated report in `reports/` is a dated historical snapshot.
