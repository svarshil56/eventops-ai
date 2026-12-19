# Database Schema Documentation

> **Status:** `AWAITING LIVE NEON CREDENTIALS`
>
> No Neon PostgreSQL connection has been established yet. No table names, column names,
> foreign keys, or constraints in this document are assumed or fabricated.

## How to Populate This Document

Once read-only Neon credentials are added to your local `.env` as `DATABASE_URL`, run:

```bash
python scripts/database/inspect_schema.py \
  --out-json data/processed/schema.json \
  --out-md docs/DATABASE_SCHEMA_RAW.md
```

The inspector opens a `READ ONLY` transaction and queries **only** `information_schema`
and `pg_catalog`. It never reads table rows or participant personal information.

## Domains to Map After Live Inspection

| Domain | Status | Notes |
|---|---|---|
| Events | Pending inspection | IDs, names, active flag, dates, times, venues, capacity, descriptions, rulebook URLs |
| Event Categories | Pending inspection | Relationship to events |
| Registrations | Pending inspection | Confirmation status, event FK, team vs. individual representation |
| Pass Purchases | Pending inspection | Distinguish pass purchases from individual event registrations |
| Users | Pending inspection | Schema metadata only — never expose emails, phones, or passwords |
| Event Capacity | Pending inspection | Confirm whether capacity is explicit, nullable, or stored elsewhere |
| Event Schedules | Pending inspection | Check for multi-day or multi-slot structures |
| Existing Alerts / Audit | Pending inspection | Confirm if any prior alert/audit tables exist |

## Security Rules Enforced

- Read-only database credentials only for existing platform tables.
- No `INSERT`, `UPDATE`, `DELETE`, or DDL migrations on existing tables.
- No participant PII printed, logged, or committed to documentation.
- EventOps AI-owned tables (e.g., alerts) will be designed and approved separately in Phase 6.

## Schema Snapshot (To Be Completed)

- **Tables inspected:** _Pending live connection_
- **Primary & Foreign Keys:** _Pending live connection_
- **Constraints & Indexes:** _Pending live connection_
- **Data quality observations:** _Pending live connection_
- **Clarification items:** See [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md)
