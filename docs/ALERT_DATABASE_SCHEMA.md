# Proposed EventOps AI Alert Database Schema

> **Status:** `PROPOSED DESIGN — NOT APPLIED TO PRODUCTION NEON`

EventOps AI alerts MUST live in a dedicated EventOps AI-owned table or schema, separate from existing event-management tables.

```sql
CREATE SCHEMA IF NOT EXISTS eventops_ai;

CREATE TABLE IF NOT EXISTS eventops_ai.alerts (
    alert_id                   TEXT PRIMARY KEY,
    event_id                   TEXT NOT NULL,
    event_name                 TEXT NOT NULL,
    alert_type                 TEXT NOT NULL,
    threshold                  NUMERIC(5,2) NOT NULL,
    current_utilisation        NUMERIC(6,2) NOT NULL,
    current_registration_count INTEGER NOT NULL,
    capacity                   INTEGER NOT NULL,
    message                    TEXT NOT NULL,
    status                     TEXT NOT NULL CHECK (status IN ('ACTIVE', 'ACKNOWLEDGED', 'RESOLVED')),
    deduplication_key          TEXT NOT NULL,
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enforces at most one open alert per (event, rule) at the database level:
CREATE UNIQUE INDEX IF NOT EXISTS uq_open_alert_dedup
    ON eventops_ai.alerts (deduplication_key)
    WHERE status IN ('ACTIVE', 'ACKNOWLEDGED');
```

Do **not** execute this migration against production Neon without explicit approval.
