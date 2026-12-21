# Live Database Intelligence

The SQL intelligence path is implemented and uses a strict allowlist; it is not waiting on an initial schema inspection. Five registered queries are marked schema-validated from a prior read-only Neon schema check. Re-run the check before relying on live counts after platform changes.

```mermaid
flowchart LR
    Q["User Question"] --> R["Deterministic Query Router"]
    R -->|DATABASE| SQL["Allowlisted read-only SQL"]
    R -->|DOCUMENT| RAG["Hybrid RAG + grounded answer"]
    R -->|COMBINED| SQL
    R -->|COMBINED| RAG
    SQL --> RB["Response builder"]
    RAG --> RB
```

## Safeguards and current constraints

- Query names are drawn from `QueryName`; SQL templates use parameters and pass through the read-only SQL guard.
- The Neon executor sets a read-only transaction, statement timeout, and bounded result size.
- Operational query results include a retrieval timestamp, metric definition, and `schema_validated` flag.
- Registration metrics count rows in `public.user_event_registrations`; they do not represent unique participants or pass purchases.
- The capacity query returns `NULL` capacity and utilisation because the live event schema has no authoritative capacity source. Capacity alerts therefore cannot be computed from the current database.
- Combined SQL/RAG requests run the sources independently and return warnings when one subsystem fails.
- `scripts/verify_integrations.py` does not verify the current Qdrant/Gemini provider path; see [INTEGRATION_VERIFICATION.md](INTEGRATION_VERIFICATION.md).
