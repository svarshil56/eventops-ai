# Credential Onboarding Guide

Configure credentials in your local `.env` (gitignored). Never commit or log secrets.

| Variable | Required? | Provider | Permissions | Rotation |
|---|---|---|---|---|
| `DATABASE_URL` | Required for SQL/Alerts | Neon PostgreSQL | **SELECT-only** on existing platform tables | Rotate in Neon Console; update `.env` |
| `PINECONE_API_KEY` | Required for live RAG | Pinecone | Index read/write | Rotate in Pinecone Console |
| `PINECONE_INDEX_NAME` | Required for live RAG | Pinecone | Existing serverless index | N/A |
| `PINECONE_NAMESPACE` | Optional (`eventops-dev`) | Pinecone | Namespace isolation | N/A |
| `HF_TOKEN` | Required for live LLM | Hugging Face | Read / Inference API | Rotate in HF Settings |
| `LLM_MODEL_NAME` | Optional | Hugging Face | Model access | N/A |
| `RAG_ADMIN_API_KEY` | Required outside `dev` | EventOps AI | Protects `POST /api/rag/ingest` | Regenerate secret |
| `ALERT_ADMIN_API_KEY` | Required outside `dev` | EventOps AI | Protects `POST /api/alerts/evaluate` | Regenerate secret |
