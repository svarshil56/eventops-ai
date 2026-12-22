# Registration Metrics Specification

> **Status:** `HISTORICAL LIVE NEON COUNT SNAPSHOT; QUERY DEFINITIONS RETAINED`
>
> The counts below were collected from Neon using read-only, aggregate/metadata queries and are not a live dashboard. Recheck current data before using them operationally. Query logic and schema-validation flags are maintained in `backend/app/intelligence/query_registry.py`.
> - `public.users`: **4,285** active users
> - `public.pass_purchases`: **4,279** confirmed & verified (`gold`: 2,454, `silver`: 1,825)
> - `public.user_event_registrations`: **31,192** rows (**2,618** distinct participants; **31,189** match numeric `event.event_id`, **3** orphan `"iclash"` rows)
> - `public.event_registrations`: **0** rows (causes `public.v_event_registration_summary` to return `0` for all 38 events)
> - `public.team` / `public.team_members`: **0** / **0** rows
>
> **Important:** Do **not** equate users (4,285), pass purchases (4,279), unique event registrants (2,618),
> and total event registration mappings (31,192). They measure distinct concepts.

## Validated Metrics

### 1. Registration Count per Event (`public.user_event_registrations`)
- **Definition:** Count of rows in `public.user_event_registrations` linked to each active event (`COALESCE(e.is_deleted, false) = false`).
- **Source tables:** `public.event e` LEFT JOIN `public.user_event_registrations r ON r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id`.
- **Calculation logic:** `COUNT(r.id)` grouped by `e.event_id, e.event_name`.
- **Filters:** Exclude soft-deleted events (`is_deleted = true`) for active dashboards; trim trailing whitespace in `event_name`.
- **Verified top events:**
  - Treasure Hunt (`26`): **2,143**
  - i.Quiz (`7`): **1,854**
  - i.Ganith (`19`): **1,770**
  - i.Clash (`2`): **1,764** (+ 3 orphan `"iclash"` rows not matched by numeric join)
  - Catch The Flag (`9`): **1,719**
  - i.Prompt (`1`): **1,704**
- **Validated:** **Yes** (numeric join matches 31,189 / 31,192 rows).

### 2. Event Capacity Utilisation (**UNRESOLVED — NO CAPACITY COLUMN**)
- **Definition:** `(registration_count / capacity) * 100`.
- **Status:** **NOT VALIDATED / BLOCKED ON SOURCE DATA.**
- **Finding:** Neither `public.event` nor `public.event.custom_config` JSONB stores an event registration capacity or seat limit (only `minimumTeamSize` and `maximumTeamSize` exist).
- **Safe behavior:** SQL returns `NULL::integer AS capacity` and `NULL::numeric AS utilisation_pct`. The alert engine skips events with missing capacity and never fabricates thresholds or alerts.

### 3. Registration Count Across Active Events
- **Definition:** Per-event registration counts ordered descending across all 27 active events.
- **Limitation:** The sum across events is **not** equal to unique participants because one participant registers for an average of ~11.9 events (31,192 mappings / 2,618 distinct emails).
- **Validated:** **Yes.**

### 4. Pass Purchases vs. Event Registrations
- **Definition:** Confirmed, verified pass purchases from `public.pass_purchases` / `public.v_pass_analytics`.
- **Snapshot counts:** `4,279` total (`gold`: 2,454, `silver`: 1,825; 0 pending, 0 cancelled) at the time of the prior read-only check.
- **Rule:** Never substitute `pass_purchases` for per-event registration counts.
- **Validated:** **Yes.**

### 5. Registration Counts Grouped by Event Date
- **Definition:** Active events and registration counts grouped by `event_date::date`.
- **Limitation:** The historical [database schema snapshot](DATABASE_SCHEMA.md) records date anomalies, including `i.Quiz` `event_date` (`10-25`) disagreeing with `event_start_at` (`10-24`), and several events with inverted `event_end_at < event_start_at`.
- **Validated:** **Partially** (date anomalies documented).

## Business Question Checklist

| Question | Verified Answer |
|---|---|
| What constitutes an active registration? | Rows in `public.user_event_registrations` (`event_registrations` is empty). |
| Are pass purchases equal to event registrations? | **No** (4,279 passes vs. 31,192 event mappings across 2,618 unique emails). |
| Can one participant register for multiple events? | **Yes** (~11.9 events per distinct registrant on average). |
| Are cancelled/refunded passes present? | None in the captured snapshot (`0` pending, `0` cancelled in `v_pass_analytics`). |
| How are team registrations counted? | `public.team` and `public.team_members` are both empty (0 rows). |
| Is event capacity stored explicitly? | **No.** Must be provided externally or added to SAARTHI config before live capacity alerts can fire. |
