# Manual Credential Setup

Configure local values in `.env` from the root `.env.example`; use the deployment platform's secret manager in hosted environments. Never commit credential values.

| Variable(s) | Service | Obtain from | Safe verification |
|---|---|---|---|
| `DATABASE_URL` | Neon PostgreSQL | Neon Console; create a read-only role for the platform tables | `python scripts/database/inspect_schema.py` or `python scripts/verify_neon.py` |
| `QDRANT_URL`, `QDRANT_API_KEY` | Qdrant | Qdrant Cloud cluster credentials (API key may be omitted for local Qdrant) | `python scripts/verify_qdrant.py`; this check does not create, delete, or modify vectors |
| `QDRANT_COLLECTION_NAME`, `QDRANT_NAMESPACE` | Qdrant | Existing collection and environment namespace | As an operator, check `GET /api/rag/health`; collection vector dimension must match configured embeddings |
| `GEMINI_API_KEY` | Google Gemini | Google AI Studio / Google Cloud credential management | As an operator, check `GET /api/rag/health`, then try a non-sensitive indexed-document query through `POST /api/rag/ask` |
| `HF_TOKEN`, `LLM_MODEL_NAME` | Optional Hugging Face adapter | Hugging Face settings; select a model supported by the Inference API | `python scripts/verify_llm.py` checks Hugging Face only |
| `RAG_ADMIN_API_KEY` | SAARTHI | Generate a high-entropy secret | Verify protected ingestion behavior in a non-production environment |
| `ALERT_ADMIN_API_KEY` | SAARTHI | Generate a high-entropy secret | Verify `POST /api/alerts/evaluate` in a non-production environment |
| Clerk variables | Clerk | Clerk application dashboard | Sign in through the configured frontend and verify a protected API request |
| `NEXT_PUBLIC_API_URL` | Frontend | Deployed, browser-reachable backend URL | Load the frontend and check the assistant at `/chat`; use authenticated `GET /api/system/status` for operator diagnostics |

`scripts/verify_integrations.py` is a legacy aggregate check: it still tests Neon, Pinecone, Sentence Transformers, and Hugging Face, not the current Qdrant/Gemini provider combination. Use `scripts/verify_qdrant.py` for Qdrant. Do not treat the generated integration report as a current status until the relevant services have been checked.

See [CREDENTIAL_ONBOARDING.md](CREDENTIAL_ONBOARDING.md) for variable roles and [API_CONTRACT.md](API_CONTRACT.md) for endpoint authentication behavior.
