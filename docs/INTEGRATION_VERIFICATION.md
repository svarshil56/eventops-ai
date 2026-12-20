# Integration Verification Workflow

Run all non-destructive integration checks at once:

```bash
python scripts/verify_integrations.py
```

This executes `verify_neon.py`, `verify_pinecone.py`, `verify_embeddings.py`, and `verify_llm.py`, and writes a secret-free summary table to `reports/integration_verification_report.md`.

## Status Taxonomy
- **`NOT_CONFIGURED`** — Credential or optional dependency missing (`PENDING`).
- **`CONFIGURED_NOT_VERIFIED`** — Dependencies passed individually; full live smoke test still needed.
- **`CONNECTED`** — Authenticated successfully.
- **`OPERATIONAL`** — Verified end-to-end check passed.
- **`DEGRADED`** — Partial failure or mismatch (e.g., index dimension mismatch).
- **`FAILED`** — Auth, permission, timeout, or connectivity failure.
