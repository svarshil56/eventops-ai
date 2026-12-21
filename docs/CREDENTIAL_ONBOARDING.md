# Credential Onboarding

Put local credentials in the gitignored `.env` file. Never commit secrets, include them in `NEXT_PUBLIC_*` variables, or paste them into logs/issues.

| Variable | Required for | Notes |
|---|---|---|
| `DATABASE_URL` | Live SQL intelligence | Use a read-only Neon role for existing platform tables. |
| `QDRANT_URL` | Live RAG | Qdrant is the default vector store. |
| `QDRANT_API_KEY` | Authenticated Qdrant deployments | Optional for a local unauthenticated Qdrant instance. |
| `QDRANT_COLLECTION_NAME` | Live RAG | Defaults to `ifest_rulebooks`; collection dimension must match the embedding dimension. |
| `QDRANT_NAMESPACE` | Live RAG | Defaults to `eventops-dev`. |
| `GEMINI_API_KEY` | Gemini embeddings and answer generation | Gemini is the configured provider. Protect this as a secret. |
| `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL_NAME`, `EMBEDDING_DIMENSION` | Embedding selection | Defaults are `gemini`, `gemini-embedding-001`, and 3072 dimensions. |
| `LLM_MODEL_NAME` | LLM selection | Gemini is used when `GEMINI_API_KEY` is set; otherwise set `HF_TOKEN` and a compatible Hugging Face model name. |
| `HF_TOKEN` | Optional Hugging Face LLM adapter | Legacy/alternate provider; not needed when Gemini is configured. |
| `RAG_ADMIN_API_KEY` | Protected directory ingestion and uploads | Ingestion requires it outside development; uploads require it outside development/demo. |
| `ALERT_ADMIN_API_KEY` | Manual alert evaluation | Required outside development; the RAG admin key is also accepted as a fallback. |
| `CLERK_AUTH_ENABLED`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES` | Backend Clerk verification | Clerk is disabled by default for local development. Staging/production fail closed if authentication is not configured; operator routes also require an `admin` or `org:admin` role. |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY` | Frontend Clerk integration | Configure both for authenticated frontend deployment; only the publishable key is public. |
| `NEXT_PUBLIC_API_URL` | Frontend | Browser-reachable backend URL; never put credentials in this value. |
| `CORS_ORIGINS` | Backend | Comma-separated allowed browser origins. |

`PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, and `PINECONE_NAMESPACE` are only needed if explicitly selecting the optional Pinecone adapter. The generic ingestion CLI uses the configured store, which is Qdrant by default.

For exact template values and defaults, see the root [.env.example](../.env.example). Rotate provider-issued keys in their provider consoles and update local/deployment secret stores; do not write secret values into this document.
