# Live Database Intelligence (Phase 5)

> **Status:** `ARCHITECTURE & SQL TOOLS IMPLEMENTED (MOCK-TESTED) — AWAITING LIVE NEON CREDENTIALS`

```mermaid
flowchart LR
    Q["User Question"] --> R["QueryRouter (Deterministic)"]
    R -->|DATABASE| SQL["SQLIntelligenceTools (Read-Only, Parameterized)"]
    R -->|DOCUMENT| RAG["Hybrid RAG + GroundedAnswerGenerator"]
    R -->|COMBINED| SQL
    R -->|COMBINED| RAG
    SQL --> RB["ResponseBuilder (Source Separation + Timestamp)"]
    RAG --> RB
```

## Safeguards
- Strict allowlist (`QueryName` enum in `query_registry.py`).
- Parameterized queries only (`%(event_name)s`).
- `assert_readonly_sql()` rejects mutations, DDL, and multi-statement queries.
- `NeonReadOnlyExecutor` enforces `SET TRANSACTION READ ONLY;`, `statement_timeout`, row limits, bounded retries, and `rollback()` on exit.
- No participant PII (emails, phones, passwords, names) returned by operational tools.
- Every SQL response includes `data_retrieved_at` UTC ISO timestamp and `schema_validated` status.
- Partial failures in combined SQL + RAG queries return the surviving source with explicit warnings.
