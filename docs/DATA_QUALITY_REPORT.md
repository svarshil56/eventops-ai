# Data Quality Report (Phase 1)

> **Status:** `INITIALIZED — AWAITING LIVE CREDENTIALS AND SOURCE DOCUMENTS`

This report tracks verified observations only. No missing facts are assumed or fabricated.

## 1. Integration Readiness Status

| Integration / Asset | Status | Notes |
|---|---|---|
| Neon PostgreSQL (read-only) | Awaiting credentials | `DATABASE_URL` not yet provided locally |
| Schema inspection tooling | Ready (tested with mocks) | [inspect_schema.py](../scripts/database/inspect_schema.py) |
| Aggregate SQL templates | Ready (unvalidated) | `scripts/database/*.sql` |
| Event documents (`data/documents/`) | Awaiting source files | Folder structure and extractor ready |
| Document extraction tooling | Ready (tested with fixtures) | [extract_documents.py](../scripts/ingestion/extract_documents.py) |
| Rulebook URL checker | Ready (tested with mocks) | [check_urls.py](../scripts/ingestion/check_urls.py) |
| Pinecone Vector DB | Deferred (Phase 2) | Not initialized in Phase 1 |
| LLM / Embeddings | Deferred (Phases 2 & 4) | Not initialized in Phase 1 |

## 2. Database Observations

- **Missing values:** _Pending live Neon inspection._
- **Duplicate / inconsistent records:** _Pending live Neon inspection._
- **Event catalogue vs. DB inconsistencies:** _Pending live Neon inspection (and frontend catalogue comparison, if applicable)._
- **Registration relationship issues:** _Pending live Neon inspection._
- **Missing capacity values:** _Pending live Neon inspection._
- **Ambiguous business definitions:** See checklist in [REGISTRATION_METRICS.md](REGISTRATION_METRICS.md).

## 3. Document Observations

- **Total documents identified:** `0` (source documents not yet added to `data/documents/`).
- **Total accessible documents:** `0` (pending rulebook URL list and/or local files).
- **Total successfully extracted documents:** `0`.
- **Documents requiring manual intervention:** _Pending URL check (`check_urls.py`)._
- **Missing event associations:** _Pending document collection._
- **Incomplete or poor text extraction:** _Pending document collection._

## 4. Unresolved Questions for Clarification (When Available)

1. Are there read-only Neon PostgreSQL credentials ready for schema inspection and aggregate queries?
2. Which table/column defines a **confirmed** registration, and should pass purchases be counted separately from event registrations?
3. For team events, should capacity utilisation count **teams** or **individual participants**?
4. What timezone should be used when grouping events by date?
5. Are event rulebooks and guidelines publicly accessible PDFs, Google Drive links requiring permissions, or local files to be placed in `data/documents/`?
6. Is there a frontend event catalogue file/repo whose descriptions should be cross-checked against Neon?
