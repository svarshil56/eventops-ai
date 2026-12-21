# Production Migration Preview (SAARTHI-Owned Tables Only)

> **DO NOT EXECUTE AUTOMATICALLY.** Requires explicit approval after live Neon schema inspection.
>
> The current backend uses `InMemoryAlertRepository`; it does not depend on this schema. The proposal is not applied and does not provide production persistence until a separately reviewed migration and repository implementation are completed.

Existing event-management tables will **never** be altered or migrated.

Only the isolated `eventops_ai.alerts` schema documented in [ALERT_DATABASE_SCHEMA.md](ALERT_DATABASE_SCHEMA.md) is proposed for SAARTHI persistence:

- Schema: `eventops_ai`
- Table: `eventops_ai.alerts`
- Partial unique index: `uq_open_alert_dedup` on `(deduplication_key)` where `status IN ('ACTIVE', 'ACKNOWLEDGED')`
