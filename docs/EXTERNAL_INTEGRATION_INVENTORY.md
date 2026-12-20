# External Integration Inventory

| Service | Required Env Vars | SDK / Package | Default Model / Config | Access Mode |
|---|---|---|---|---|
| **Neon PostgreSQL** | `DATABASE_URL` | `psycopg[binary]>=3.2.0` | `statement_timeout=5000ms`, `max_rows=100` | **Read-only** for platform tables |
| **Pinecone** | `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE` | `pinecone>=5.4.0` (`requirements-rag.txt`) | Cosine metric, dynamic dim matching embedder | Read/write in EventOps namespace only |
| **Sentence Transformers** | `EMBEDDING_MODEL_NAME`, `EMBEDDING_NORMALIZE` | `sentence-transformers>=3.3.0` (`requirements-rag.txt`) | `all-MiniLM-L6-v2` (384D) | Local CPU inference |
| **Hugging Face LLM** | `HF_TOKEN`, `LLM_MODEL_NAME` | `httpx` (HF Router API) | `mistralai/Mistral-7B-Instruct-v0.3` | Outbound HTTPS, synthetic/non-PII only |
| **Cross-Encoder (Optional)** | `RAG_RERANKER_ENABLED`, `RAG_RERANKER_MODEL_NAME` | `sentence-transformers` | `ms-marco-MiniLM-L-6-v2` (CPU) | Disabled by default |
