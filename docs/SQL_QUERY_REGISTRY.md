# SQL Query Registry (Phase 5)

> All entries in `backend/app/intelligence/query_registry.py` currently carry `schema_validated = False` until verified against the live Neon PostgreSQL schema via `scripts/database/inspect_schema.py`.

| `QueryName` | Purpose | Params | Validated |
|---|---|---|---|
| `event_overview` | Non-PII event metadata (ID, name, date, venue, capacity) | None | No |
| `event_registration_count` | Registration count for one named event | `event_name` | No |
| `registrations_across_events` | Registration counts across all events | None | No |
| `event_capacity_utilisation` | `(count / NULLIF(capacity, 0)) * 100` | optional `event_name` | No |
| `highest_registration_event` | Top event by registration count | None | No |
| `event_schedule_and_venue` | Event date, start/end times, and venue | optional `event_name` | No |
