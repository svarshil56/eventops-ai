# SQL Query Registry

The allowlist is defined in `backend/app/intelligence/query_registry.py`. Each query is parameterized and executed through `NeonReadOnlyExecutor`, which accepts only a single `SELECT`/`WITH` statement inside a read-only transaction.

| `QueryName` | Purpose | Parameters | Schema validated |
|---|---|---|---|
| `event_overview` | Active event ID/name/date/venue; capacity is returned as `NULL` | None | Yes |
| `event_registration_count` | Registration mapping count for one named active event | `event_name` (required) | Yes |
| `registrations_across_events` | Registration mapping counts across active events | None | Yes |
| `event_capacity_utilisation` | Registration counts plus capacity/utilisation fields | Optional `event_name` | **No** — both capacity and utilisation are `NULL` until an authoritative source exists |
| `highest_registration_event` | Active event ranked by registration mapping count | None | Yes |
| `event_schedule_and_venue` | Active event dates, start/end timestamps, and venue | Optional `event_name` | Yes |

Five of six query templates are marked `schema_validated=True` based on a prior read-only live schema check. The capacity query intentionally remains false and does not compute a percentage. Re-run [schema inspection](../scripts/database/inspect_schema.py) after platform schema changes.

Registration counts represent rows in `public.user_event_registrations`; they are not unique people, pass purchases, or confirmed payment counts. See [REGISTRATION_METRICS.md](REGISTRATION_METRICS.md).
