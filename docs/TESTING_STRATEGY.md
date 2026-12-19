# Testing Strategy

## Test Categories

| Category | Status | External Credentials Required | Command |
|---|---|---|---|
| **Backend unit & mocked tests** | Active (48 tests) | No | `cd backend && pytest` |
| **Backend lint** | Active | No | `cd backend && ruff check . ../scripts` |
| **Frontend typecheck / lint / build** | Active | No | `cd frontend && npm run typecheck && npm run lint && npm run build` |
| **Real Neon schema inspection** | Ready, awaiting credentials | Yes (`DATABASE_URL`) | `python scripts/database/inspect_schema.py` |
| **Real Pinecone ingestion & search** | Ready, awaiting credentials | Yes (`PINECONE_API_KEY`, `PINECONE_INDEX_NAME`) | `python -m app.rag.ingestion.cli --source ../data/documents/` |

## What Unit Tests Cover

- Configuration validation and secret non-disclosure
- FastAPI health & RAG endpoints (status codes, validation, `403` auth, `400` path traversal, `503` unconfigured)
- Loaders (valid blank multi-page PDF, TXT/MD, corrupted PDF, missing file, unsupported extension, path traversal, oversized file)
- Text cleaner & token-aware fixed-size chunker (page ranges, overlap, empty/short docs)
- Mocked `SentenceTransformerEmbedder` (batching, query/doc consistency, empty rejection, dimension mismatch)
- Mocked `PineconeVectorStore` (credential guard, missing index, dimension mismatch, batch upsert, retry recovery, filter query, delete)
- Idempotent ingestion pipeline, dry-run CLI, upsert-first safe replacement, and stale-vector pruning
- Retrieval evaluation metrics (`Recall@K`, `Precision@K`, `MRR`)
- Read-only schema inspector and URL accessibility classifier

> Mocked tests verify code logic and contracts only — they do **not** replace live integration verification against real Neon PostgreSQL or Pinecone.
