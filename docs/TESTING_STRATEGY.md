# Testing Strategy

## Local checks

| Area | Command | External credentials |
|---|---|---|
| Backend tests | `cd backend; pytest` | No |
| Backend lint | `cd backend; ruff check . ..\scripts` | No |
| Frontend typecheck | `cd frontend; npm run typecheck` | No |
| Frontend lint | `cd frontend; npm run lint` | No |
| Frontend production build | `cd frontend; npm run build` | No |

Use the repository's existing test suites and current CI workflow; test counts are not fixed documentation because they change as coverage changes.

## Integration checks

- `python scripts/verify_neon.py` performs a read-only connectivity and schema-metadata check.
- `python scripts/verify_qdrant.py` checks the current vector-store connection and collection metadata without modifying it.
- `python scripts/verify_embeddings.py` tests Sentence Transformers only.
- `python scripts/verify_llm.py` tests Hugging Face Inference API only.
- `python scripts/verify_integrations.py` aggregates legacy Pinecone, Sentence Transformers, and Hugging Face checks with Neon; it does not verify Qdrant or Gemini.
- Gemini can be smoke-tested via `/api/rag/health` and a non-sensitive `/api/rag/ask` request against approved indexed content.

Integration checks should use non-sensitive test questions and approved source documents. Mocked tests validate code paths but do not prove external service connectivity or current data freshness.

## Evaluation

Retrieval and generation evaluation runners are available, but `data/evaluation/questions.jsonl` currently contains only illustrative examples. Do not report benchmark metrics until verified ground-truth labels are added.
