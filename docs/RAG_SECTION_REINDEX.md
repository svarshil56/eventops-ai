# Reindexing with section-aware embeddings

The ingestion pipeline now preserves section headings and page ranges. Embedding input includes the document, event and section names alongside the chunk text. Citations retain the extracted text. The chunk size setting remains a whitespace-based estimate.

Existing vectors do not change when the code is updated. The repository's `data/documents` directory currently contains no source documents. Restore the original rulebooks, schedules and festival documents before rebuilding. Keep the existing collection and local stores available until the replacement has been evaluated.

## Stage a replacement

From the `backend` directory in PowerShell, configure a separate collection and local stores for this shell. These settings override `.env` for the commands below.

```powershell
$env:VECTOR_STORE_PROVIDER = 'qdrant'
$env:QDRANT_COLLECTION_NAME = 'ifest_sections_v3_staging'
$env:QDRANT_NAMESPACE = 'ifest-sections-v3-staging'
$env:RAG_CHUNK_STORE_PATH = 'data/processed/sections-v3/chunks_store.json'
$env:RAG_INGEST_MANIFEST_PATH = 'data/processed/sections-v3/ingestion_manifest.json'
```

After restoring the files under `data/documents`, inspect extraction first.

```powershell
.\.venv\Scripts\python.exe -m app.rag.ingestion.cli --source ..\data\documents --dry-run
```

With the intended Qdrant credentials and embedding model configured, create the staging collection explicitly and ingest. This sends document text to the configured embedding service and writes staging vectors.

```powershell
@'
from app.core.config import get_settings
from app.rag.service import build_qdrant_store
s = get_settings()
build_qdrant_store(s, expected_dimension=s.embedding_dimension).ensure_collection(s.embedding_dimension)
'@ | .\.venv\Scripts\python.exe -
.\.venv\Scripts\python.exe -m app.rag.ingestion.cli --source ..\data\documents
```

Use a verified evaluation dataset with relevant document IDs to compare the old and new retrieval results. The evaluation CLI excludes illustrative-only rows. Check paraphrases, follow-ups, event names, and questions without supporting sources. Only point the running backend at the staged collection and both staged local paths after reviewing the results. Restart it with those settings. Preserve the old configuration for rollback.

```powershell
.\.venv\Scripts\python.exe -m app.rag.evaluation.run --dataset ..\data\evaluation\questions.jsonl --strategy hybrid
```
