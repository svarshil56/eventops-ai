# Registration Metrics Specification

> **Status:** `PENDING LIVE SCHEMA VALIDATION`
>
> Historical observations (not guaranteed current values and **not** yet re-verified against live Neon):
> `users` (~4,285 active), `pass_purchases` (~4,279 confirmed), `user_event_registrations` (~31,192 mappings),
> `event_registrations` (previously empty), `team` (previously empty).
> Do **not** equate users, pass purchases, event registrations, unique participants, and team registrations.
>
> All SQL files in `scripts/database/` and `backend/app/intelligence/query_registry.py` are currently
> **unvalidated templates** (`schema_validated = False`).

## Metrics Under Investigation

### 1. Registration Count per Event (`scripts/database/registrations_per_event.sql`)
- **Definition:** Count of confirmed registrations associated with each event.
- **Source tables:** _Pending inspection (`<events_table>`, `<registrations_table>`)_
- **Calculation logic:** `COUNT(r.<reg_id_col>)` grouped by event.
- **Filters to validate:** Confirmed status value; exclusion of cancelled/refunded/failed rows; deduplication rules.
- **Potential limitations:** Team registrations may represent 1 team row or N member rows; pass purchases may be stored separately.
- **Validated:** **No** — awaiting live Neon schema and data verification.

### 2. Event Capacity Utilisation (`scripts/database/capacity_utilisation.sql`)
- **Definition:** `(confirmed_registrations / capacity) * 100`, rounded to 2 decimals.
- **Source tables:** _Pending inspection (`<events_table>`, `<registrations_table>`)_
- **Calculation logic:** `ROUND((COUNT(r.<reg_id_col>)::numeric / NULLIF(e.<capacity_col>, 0)) * 100, 2)`
- **Filters to validate:** Confirmed registration definition; handling of `NULL` or `0` capacity; over-capacity / waitlists (> 100%).
- **Potential limitations:** Events without an explicit capacity cannot produce a meaningful percentage.
- **Validated:** **No** — awaiting live Neon schema and data verification.

### 3. Registration Count Across Events
- **Definition:** Comparative total confirmed registrations across all events (or active events only).
- **Source tables:** _Pending inspection_
- **Calculation logic:** Derived from `registrations_per_event.sql`, optionally filtered by `is_active`.
- **Filters to validate:** Whether a single participant can register for multiple events (affects unique-participant vs. total-registration sums).
- **Potential limitations:** Sum of per-event registrations is **not** equal to unique participants if multi-event registration is allowed.
- **Validated:** **No** — awaiting live Neon schema and data verification.

### 4. Registration Counts Grouped by Event Date (`scripts/database/registrations_by_date.sql`)
- **Definition:** Number of events and confirmed registrations grouped by event date.
- **Source tables:** _Pending inspection_
- **Calculation logic:** `COUNT(DISTINCT e.<event_id_col>)` and `COUNT(r.<reg_id_col>)` grouped by `event_date`.
- **Filters to validate:** Timezone conversion (UTC vs. local event timezone) and multi-day events.
- **Potential limitations:** Multi-day events may double-count unless anchored to a canonical start date.
- **Validated:** **No** — awaiting live Neon schema and data verification.

## Critical Business Question Checklist

Before marking any metric as validated, confirm against live schema/data:

1. What constitutes a **confirmed** registration?
2. Are **pass purchases** equivalent to event registrations?
3. Can one participant register for **multiple events**?
4. Are **duplicate** registrations possible (and is there a unique constraint)?
5. How are **cancelled or refunded** purchases represented?
6. How are **team registrations** counted (per team vs. per participant)?
7. Is **event capacity** stored explicitly on the events table or derived elsewhere?
