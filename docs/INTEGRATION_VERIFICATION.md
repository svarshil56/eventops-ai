# Integration Verification

Run only checks for services configured in the local `.env`. These checks are intended to be read-only and do not provision resources.

## Current providers

```powershell
python scripts/verify_neon.py
python scripts/verify_qdrant.py
```

`verify_neon.py` checks connectivity, PostgreSQL version, and public schema metadata in a read-only transaction. `verify_qdrant.py` checks whether the configured collection exists and reports its point count/dimension without creating, deleting, or modifying vectors.

For registry-level schema confirmation, run `python scripts/database/inspect_schema.py` and compare the results with `backend/app/intelligence/query_registry.py`. Five registered queries are marked schema-validated; capacity utilisation is intentionally not validated because no authoritative capacity field exists.

## Legacy provider checks

- `python scripts/verify_embeddings.py` verifies Sentence Transformers only.
- `python scripts/verify_llm.py` verifies Hugging Face Inference API only.
- `python scripts/verify_pinecone.py` verifies the optional legacy Pinecone adapter.
- `python scripts/verify_integrations.py` aggregates those legacy checks with Neon; it does **not** check Qdrant or Gemini and its report must not be used as current Qdrant/Gemini readiness evidence.

Gemini is configured through `GEMINI_API_KEY`. An authenticated operator can check `GET /api/rag/health`, followed by a non-sensitive request to `POST /api/rag/ask` against approved indexed content. `GET /api/system/status` requires an operator identity in staging/production, reports configuration flags, and should not be treated as a full connectivity test.

## Status interpretation

- **Not configured:** required credentials or optional package are absent.
- **Configured:** settings are present; connectivity may still fail.
- **Operational:** a service-specific non-destructive check succeeded.
- **Degraded/failed:** the provider check reported a service, permission, or configuration problem.

Do not paste credentials or participant data into reports. The generated `reports/integration_verification_report.md` is produced by the legacy aggregate script and reflects only that run's provider checks.
