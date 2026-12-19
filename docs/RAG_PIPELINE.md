# RAG Pipeline Documentation (Phase 2)

> **Status:** `PHASE 2 IMPLEMENTATION COMPLETE (OFFLINE-TESTED) — AWAITING PINECONE CREDENTIALS & SOURCE DOCUMENTS FOR LIVE VERIFICATION`

## 1. Ingestion Architecture

```text
Original Documents (PDF / TXT / MD)
  -> Format Loaders (backend/app/rag/ingestion/loaders.py)
  -> Conservative Text Cleaning (backend/app/rag/ingestion/cleaner.py)
  -> Token-Aware Fixed-Size Chunker (backend/app/rag/chunking/fixed_chunker.py)
  -> Local Chunk Text Store (data/processed/chunks_store.json)
  -> Sentence Transformers Embedder (backend/app/rag/embeddings/)
  -> Idempotent Vector Upsert (backend/app/rag/vector_store/pinecone_store.py)
```

## 2. Supported Formats & Cleaning

- **Supported:** `.pdf` (page-bounded via `pypdf`), `.txt`, `.md` (supports form-feed page breaks).
- **Error Handling:** Validates file existence, type, and readability; logs and records corrupted/empty failures in `IngestionReport` rather than skipping silently.
- **Cleaning Strategy:** Normalizes line endings, collapses excess spaces/blank lines, joins simple PDF word-wrap hyphenation, and removes isolated `Page X of Y` footers while preserving headings, numbered lists, and section boundaries.

## 3. Chunking Configuration (Baseline)

| Setting | Env Variable | Default | Notes |
|---|---|---|---|
| Chunk size | `RAG_CHUNK_SIZE_TOKENS` | `500` | Experimental baseline (whitespace tokens) |
| Overlap | `RAG_CHUNK_OVERLAP_TOKENS` | `75` | Must be `>= 0` and `< chunk_size` |

- Preserves exact 1-based page ranges (`page_number` .. `page_end`) across page boundaries.
- Skips empty chunks and deduplicates identical chunk text within a document.
- Deterministic IDs: `<document_id>::chunk-<index>::<content_sig>`.

## 4. Embedding Model

- **Default Model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Dimension:** `384` (dynamically verified via `get_sentence_embedding_dimension()` during provisioning and upsert; never silently hardcoded in index creation).
- **Similarity Metric:** `cosine`
- **Normalization:** `normalize_embeddings=True` (L2-normalized).
- **Why Selected:** Fast, lightweight, well-established baseline with strong English semantic similarity and low memory footprint.
- **Limitations:** Shorter context window (~256 subword tokens internally) and weaker domain-specific lexical matching than hybrid BM25 + cross-encoder reranking (addressed in Phase 3).

## 5. Pinecone Configuration

- **Adapter:** `backend/app/rag/vector_store/pinecone_store.py` (strictly isolated behind the `VectorStore` protocol).
- **Provisioning:** Explicit only via `scripts/ingestion/provision_pinecone.py`. The app **never** creates, deletes, or recreates indexes on startup.
- **Namespace Strategy:** Configured via `PINECONE_NAMESPACE` (default: `eventops-dev`). Separate environments (e.g., `eventops-dev`, `eventops-staging`, `eventops-prod`) use distinct namespaces inside the index.
- **Metadata Stored:** `chunk_id`, `document_id`, `document_name`, `document_type`, `page_number`, `page_end`, `chunk_index`, `source_reference`, plus optional `event_id` and `event_name`. Full chunk text lives in `LocalChunkStore` (`data/processed/chunks_store.json`) to keep Pinecone metadata bounded and PII-free.
- **Idempotency & Safe Replacement:** `ingestion_manifest.json` records `document_id`, `document_name`, `content_hash`, `last_processed_at`, `ingestion_status`, `chunk_count`, `embedding_model`, `processing_version`, `chunk_ids`, and `obsolete_chunk_ids`.
  - Unchanged documents (matching hash, status `ingested`, same embedding model) are skipped.
  - Changed documents follow an **upsert-first** strategy: new vectors are upserted *before* any obsolete IDs are touched. Obsolete IDs are only deleted when `--prune-obsolete` (`prune_obsolete=True`) is explicitly passed; otherwise they are tracked in the manifest for safe later cleanup.
  - Failed ingestions preserve prior `chunk_ids` and record `error_category` (`extraction_error`, `empty_document`, `embedding_error`, `vector_store_error`).

## 5.1 Ingestion CLI

```bash
python -m app.rag.ingestion.cli --source data/documents/ --dry-run
python -m app.rag.ingestion.cli --status
python -m app.rag.ingestion.cli --file data/documents/rulebooks/event.pdf --reingest
python -m app.rag.ingestion.cli --source data/documents/ --prune-obsolete
```

## 6. Dense Retrieval API Endpoints

| Endpoint | Method | Purpose | Auth |
|---|---|---|---|
| `/api/rag/health` | `GET` | Check embedding model and Pinecone availability | Open (no secrets exposed) |
| `/api/rag/ingest` | `POST` | Trigger idempotent document ingestion | `X-Admin-API-Key` required if configured or outside `development` |
| `/api/rag/search` | `POST` | Return top-K dense similarity matches (`default K=5`) | Open |

## 7. Known Limitations

- Live Pinecone integration and live Sentence Transformers model download have **not** yet been verified (awaiting credentials and `requirements-rag.txt` install).
- No BM25, Reciprocal Rank Fusion, cross-encoder reranking, or LLM answer generation yet (planned for Phases 3–4).
- Baseline whitespace token counter approximates subword tokenization; Phase 3 evaluation will measure whether model-specific tokenization or chunk-size tuning improves Recall@5 and MRR.
