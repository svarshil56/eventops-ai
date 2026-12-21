# External Integration Inventory

| Service | Configuration | Runtime | Current role / access |
|---|---|---|---|
| **Neon PostgreSQL** | `DATABASE_URL`, `DB_STATEMENT_TIMEOUT_MS`, `DB_MAX_ROWS` | `psycopg` | Read-only allowlisted operational SQL. |
| **Qdrant** | `QDRANT_URL`, optional `QDRANT_API_KEY`, `QDRANT_COLLECTION_NAME`, `QDRANT_NAMESPACE` | `qdrant-client` | Default vector store; read/write to the configured collection and namespace. |
| **Gemini embeddings** | `GEMINI_API_KEY`, `EMBEDDING_PROVIDER=gemini`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_DIMENSION` | Gemini REST API via `httpx` | Default embeddings: `gemini-embedding-001`, 3072 dimensions. |
| **Gemini answer generation** | `GEMINI_API_KEY`, `LLM_MODEL_NAME`, `LLM_TEMPERATURE`, `LLM_MAX_OUTPUT_TOKENS`, `LLM_TIMEOUT_SECONDS` | Gemini REST API via `httpx` | Preferred grounded-answer provider. |
| **Hugging Face** | `HF_TOKEN`, `LLM_MODEL_NAME` | Hugging Face Inference API via `httpx` | Optional alternate LLM adapter; choose a supported model explicitly. |
| **Sentence Transformers** | `EMBEDDING_PROVIDER=sentence_transformers`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_NORMALIZE` | `sentence-transformers` from `requirements-rag.txt` | Optional local embedding adapter, not the configured default. |
| **Pinecone** | `VECTOR_STORE_PROVIDER=pinecone`, `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE` | `pinecone` from `requirements-rag.txt` | Optional legacy vector-store adapter. |
| **Cross-encoder reranker** | `RAG_RERANKER_ENABLED`, `RAG_RERANKER_MODEL_NAME` | `sentence-transformers` | Optional CPU reranker; disabled by default. |
| **Clerk** | Backend `CLERK_*`; frontend `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY` | `PyJWT` and `@clerk/nextjs` | Authentication is optional locally and must be explicitly enabled/configured for protected routes. |

`backend/requirements-rag.txt` installs the optional Sentence Transformers and Pinecone packages. Gemini REST adapters use the existing `httpx` dependency and need no separate Google SDK.

The aggregate `scripts/verify_integrations.py` still checks the legacy Pinecone, Sentence Transformers, and Hugging Face paths. Qdrant has a separate read-only check at `scripts/verify_qdrant.py`; see [INTEGRATION_VERIFICATION.md](INTEGRATION_VERIFICATION.md).
