# Database Schema Documentation

> **Status:** `HISTORICAL LIVE NEON SCHEMA SNAPSHOT (READ-ONLY)`
>
> This file records a prior schema/count inspection; it is not a live database view. Re-run `scripts/database/inspect_schema.py` and verify the query registry before relying on counts or columns.
>
> Verified on **PostgreSQL 18.7** (`aarch64-unknown-linux-gnu`) using a `READ ONLY`
> transaction and aggregate/metadata-only queries. Zero participant PII was queried,
> printed, or stored. Zero mutations were executed.
>
> Full raw column/constraint dump: [DATABASE_SCHEMA_RAW.md](DATABASE_SCHEMA_RAW.md)
> (34 public tables/views).

## Domain Mapping Summary

| Domain | Authoritative Table / View | Row Count | Notes |
|---|---|---|---|
| Events | `public.event` | 38 total (27 active, 11 soft-deleted) | PK `event_id bigint`, name `event_name`, soft-delete `is_deleted` |
| Event Categories | `public.event_category` | 16 | Lookup table (`category_id` → `category_name`) |
| Registrations (Legacy/Unused) | `public.event_registrations` | **0** | FK to `public.event.event_id`, contains PII columns — **currently empty** |
| Registrations (Active Mappings) | `public.user_event_registrations` | **31,192** (2,618 distinct `user_email`) | `event_id` is `varchar` (no FK constraint); 31,189 match numeric `event.event_id`, 3 rows contain `"iclash"` |
| Pass Purchases | `public.pass_purchases` | **4,279** | All `status='confirmed'`, `verification_status='verified'` (`gold`: 2,454, `silver`: 1,825) |
| Teams | `public.team` / `public.team_members` | **0** / **0** | Both tables exist with FKs to `event`, currently empty |
| Users | `public.users` | **4,285** active | Schema metadata & count only — never expose emails, phones, or passwords |
| Event Capacity | **NOT PRESENT** | — | No `capacity` column exists on `public.event` or inside `custom_config` JSONB |
| Event Schedules | `public.event` (`event_date`, `event_start_at`, `event_end_at`) | — | Several timestamp anomalies documented below |
| Summary Views | `public.v_event_registration_summary`, `public.v_pass_analytics`, `public.v_pass_summary` | — | **Warning:** `v_event_registration_summary` returns `0` for all 38 events because it reads from empty `event_registrations` |

## Key Tables & Columns (Non-PII)

### `public.event` (BASE TABLE)
- **Primary Key:** `event_id bigint`
- **Foreign Key:** `category_id` → `public.event_category(category_id)` (nullable; `Open Box` event 45 is `NULL`)
- **Key Columns:** `event_name`, `category_id`, `event_date`, `venue`, `description`, `rulebook` (Google Drive URLs), `event_picture`, `event_start_at`, `event_end_at`, `is_registration_open`, `is_dau_free`, `is_team_paid_event`, `free_gold_passes`, `is_covered_by_pass`, `custom_config` (`jsonb`), `is_deleted`, `deleted_at`, `created_at`, `updated_at`.
- **`custom_config` JSONB keys (exhaustively inspected across all 38 rows):**
  - `isFunEvent`, `isRoboEvent`, `isTeamEvent`, `isTechnicalEvent`, `minimumTeamSize`, `maximumTeamSize`.
  - **No event capacity / seat limit key exists anywhere in `custom_config`.**

### `public.user_event_registrations` (BASE TABLE)
- **Primary Key:** `id integer`
- **Columns:** `user_email varchar` (PII — never expose), `event_id varchar` (**no FK constraint**).
- **Join rule to `public.event`:** `r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id`.
- **Orphan/slug rows:** 3 rows contain `event_id = 'iclash'` (corresponds to `event_id = 2`, `i.Clash`).

### `public.event_registrations` (BASE TABLE — Empty)
- **Primary Key:** `registration_id bigint`
- **Foreign Key:** `event_id` → `public.event(event_id)`
- **Current row count:** `0`. Causes `public.v_event_registration_summary` to report `0` for every event.

### `public.pass_purchases` (BASE TABLE)
- **Primary Key:** `id uuid`
- **Breakdown (`status`, `verification_status`, `allocation_source`):**
  - `confirmed / verified / verified_sheet`: **4,144**
  - `confirmed / verified / pr_sale`: **132**
  - `confirmed / verified / admin_grant`: **3**
- **View `v_pass_analytics`:** `gold`: 2,454 confirmed, `silver`: 1,825 confirmed (0 pending, 0 cancelled).

## Security Rules Enforced

- Read-only database connection (`SET TRANSACTION READ ONLY`) for all inspection and analytics queries.
- No `INSERT`, `UPDATE`, `DELETE`, or DDL migrations on existing tables.
- No participant PII printed, logged, or committed to documentation.
- Application-owned state is stored separately from existing platform tables using the dedicated state database and migration under `backend/migrations/`.

## Verified Data Quality Observations

This historical snapshot includes the known count and schema limitations. Re-run `scripts/database/inspect_schema.py` and the read-only integration checks before relying on it.
