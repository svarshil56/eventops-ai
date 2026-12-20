# Manual Credential Setup Handoff

| Env Variable | Service | Obtained From | Used By | Safe Verification Command |
|---|---|---|---|---|
| `DATABASE_URL` | Neon PostgreSQL | Neon Console (create **read-only** role) | `inspect_schema.py`, SQL tools, alert engine | `python scripts/database/inspect_schema.py --out-json data/processed/schema.json` |
| `PINECONE_API_KEY` | Pinecone | Pinecone Console → API Keys | `PineconeVectorStore`, `provision_pinecone.py` | `GET /api/rag/health` |
| `PINECONE_INDEX_NAME` | Pinecone | Chosen index name (created explicitly) | `PineconeVectorStore`, `provision_pinecone.py` | `python scripts/ingestion/provision_pinecone.py` |
| `PINECONE_NAMESPACE` | Pinecone | Environment separation (`eventops-dev` / `eventops-prod`) | Ingestion & search | `GET /api/rag/health` |
| `HF_TOKEN` | Hugging Face | Hugging Face Settings → Access Tokens | `HuggingFaceInferenceProvider` | `POST /api/rag/ask` |
| `LLM_MODEL_NAME` | Hugging Face | Model ID (default: `mistralai/Mistral-7B-Instruct-v0.3`) | `HuggingFaceInferenceProvider` | `POST /api/rag/ask` |
| `RAG_ADMIN_API_KEY` | EventOps AI | Generate strong random secret | `POST /api/rag/ingest` | Verify `403` without header |
| `ALERT_ADMIN_API_KEY` | EventOps AI | Generate strong random secret | `POST /api/alerts/evaluate` | Verify `403` without header |
| `NEXT_PUBLIC_API_URL` | Frontend | Deployed backend URL (no secrets!) | Next.js browser fetches | Open `/` and check status panel |
