# RAG Pipeline

> **Current implementation:** Qdrant is the default vector store; Gemini is the configured embedding and answer-generation provider. Pinecone and its Sentence Transformers path remain optional adapters. A prior local i.FEST corpus was ingested and retrieval smoke-tested; re-ingest documents to apply the current section-aware chunker.

## 1. Ingestion Architecture

```text
Original Documents (PDF / TXT / MD)
  -> Format Loaders (backend/app/rag/ingestion/loaders.py)
  -> Conservative Text Cleaning (backend/app/rag/ingestion/cleaner.py)
  -> Section-Aware Chunker (backend/app/rag/chunking/section_chunker.py)
  -> Configured Embedder (Gemini by default; Sentence Transformers optional)
  -> Idempotent Vector Upsert (Qdrant by default; optional Pinecone adapter)
  -> Local Chunk Text Store (data/processed/chunks_store.json)
```

The standard API and `python -m app.rag.ingestion.cli` use `SectionAwareChunker`: headings and section paths are retained as embedding context, sentence boundaries are preferred, and overlap is kept within a section. The specialized `scripts/ingestion/ingest_rulebook_folder.py` remains a separate fixed-size, contextual-header pipeline.

## 2. Supported Formats & Cleaning

- **Supported:** `.pdf` (page-bounded via `pypdf`), `.txt`, `.md` (supports form-feed page breaks).
- **Error Handling:** Validates file existence, type, and readability; logs and records corrupted/empty failures in `IngestionReport` rather than skipping silently.
- **Cleaning Strategy:** Normalizes line endings, collapses excess spaces/blank lines, joins simple PDF word-wrap hyphenation, and removes isolated `Page X of Y` footers while preserving headings, numbered lists, and section boundaries.

## 3. Chunking Configuration (Baseline)

| Setting | Env Variable | Default | Notes |
|---|---|---|---|
| Chunk size | `RAG_CHUNK_SIZE_TOKENS` | `500` | Whitespace-token estimate in the shared pipeline |
| Overlap | `RAG_CHUNK_OVERLAP_TOKENS` | `75` | Must be `>= 0` and `< chunk_size` |

- Preserves exact 1-based page ranges (`page_number` .. `page_end`) across page boundaries and records the heading path in chunk metadata.
- Skips empty chunks and deduplicates identical chunk text within a document.
- Uses a whitespace-token budget rather than a model tokenizer; oversized sentences are split as a last resort.
- Deterministic IDs include the section path and chunk content.

## 4. Embedding Model

- **Configured provider:** `gemini` (`EMBEDDING_PROVIDER`), using `gemini-embedding-001` by default.
- **Dimension:** `3072` by default (`EMBEDDING_DIMENSION`); it must match the Qdrant collection.
- **Similarity metric:** Cosine; vectors are L2-normalized by default.
- **Optional alternate:** To use Sentence Transformers, explicitly set `EMBEDDING_PROVIDER=sentence_transformers` and set `EMBEDDING_MODEL_NAME` to a compatible model. Do not rely on implicit fallback with the default Gemini model name.

## 5. Vector stores

- **Primary adapter:** `backend/app/rag/vector_store/qdrant_store.py`, selected by `VECTOR_STORE_PROVIDER=qdrant` (the default).
- **Configuration:** `QDRANT_URL`, optional `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME` (default `ifest_rulebooks`), and `QDRANT_NAMESPACE` (default `eventops-dev`).
- **Collection safety:** The application verifies an existing collection and vector dimensions; it does not delete or recreate a collection on startup.
- **Namespace isolation:** Qdrant stores the namespace in a `_namespace` payload field and filters searches by it.
- **Payload:** The shared pipeline writes chunk identifiers and source metadata to Qdrant and keeps full text in `LocalChunkStore`. The specialized `scripts/ingestion/ingest_rulebook_folder.py` also writes text into Qdrant payloads; treat access to that collection accordingly.
- **Optional adapter:** `PineconeVectorStore` remains behind the same `VectorStore` protocol when `VECTOR_STORE_PROVIDER=pinecone` is explicitly selected. The generic CLI uses the configured store, Qdrant by default.
- **Idempotency & safe replacement:** The shared `IngestionPipeline` tracks hashes, chunk IDs, embedding model, processing version, and obsolete IDs in `ingestion_manifest.json`.
  - Unchanged documents (matching hash, status `ingested`, same embedding model) are skipped.
  - Changed documents follow an **upsert-first** strategy: new vectors are upserted *before* any obsolete IDs are touched. Obsolete IDs are only deleted when `--prune-obsolete` (`prune_obsolete=True`) is explicitly passed; otherwise they are tracked in the manifest for safe later cleanup.
  - Failed ingestions preserve prior `chunk_ids` and record an error category.

## 5.1 Current ingestion entry points

```bash
# Optional `data/documents/rulebooks/` PDFs; event metadata is inferred from filenames
python scripts/ingestion/ingest_ifest_qdrant.py

# Canonical local RuleBook/ folder; uses Gemini OCR for image-only PDFs
python scripts/ingestion/ingest_rulebook_folder.py
```

The repository's current local source PDFs are in the ignored `RuleBook/` directory; `data/documents/` currently contains no PDFs, so `ingest_ifest_qdrant.py` exits without indexing anything until that directory is populated.

The root `IFEST_2026_RAG_KNOWLEDGE_BASE.md` was previously ingested as 13 chunks through the shared pipeline. There is no knowledge-base-specific script; the generic `python -m app.rag.ingestion.cli --file ...` can process a file, but the root file is outside the default `RAG_ALLOWED_INGEST_ROOT` for API ingestion. Use only an approved path/configuration, especially because the document contains organizer/member contact details. Re-ingest after the chunker change so section boundaries are reflected in retrieval. Use `--prune-obsolete` only after confirming the manifest tracks the old chunk IDs; it cannot remove untracked points.

The RuleBook-folder script clears and rebuilds the local chunk store before ingestion. It upserts vectors but does not clear old Qdrant points; review this behavior before using it against a shared collection. For ordinary uploads, use `POST /api/rag/upload`; for controlled directory ingestion, use `POST /api/rag/ingest` with a path inside `RAG_ALLOWED_INGEST_ROOT`.

The shared pipeline combines dense Qdrant retrieval with in-memory BM25 using reciprocal-rank fusion. Cross-encoder reranking is optional and disabled by default.

## 6. RAG API Endpoints

| Endpoint | Method | Purpose | Auth |
|---|---|---|---|
| `/api/rag/health` | `GET` | Check embedding and active vector-store readiness | Operator; response field names `pinecone_configured` / `pinecone_available` are legacy names |
| `/api/rag/ingest` | `POST` | Ingest an allowed directory | Auth dependency plus admin-key policy |
| `/api/rag/search` | `POST` | Return dense top-K matches | Auth dependency |
| `/api/rag/ask` | `POST` | Return a grounded answer with validated citations/abstention | Auth dependency |
| `/api/rag/upload` | `POST` | Accept a file and schedule background indexing | Auth dependency; admin key required outside development/demo |
| `/api/rag/uploads` | `GET` | List recent upload jobs | Auth dependency |
| `/api/rag/uploads/{job_id}` | `GET` | Read upload job status | Auth dependency |

## 7. Known limitations

- Whitespace token counts are an estimate, not model tokenizer counts.
- Cross-encoder reranking is off by default; evaluation scores are not a substitute for checking retrieved evidence.
- The legacy health response still uses Pinecone-named fields even when Qdrant is active.
- API directory ingestion is restricted to `RAG_ALLOWED_INGEST_ROOT`; the local RuleBook script is a separate operator-run path.
