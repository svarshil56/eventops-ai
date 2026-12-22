"""Allowlisted, parameterized SQL query registry (SAARTHI Phase 5).

Validated against live Neon PostgreSQL 18.7 (read-only, zero PII):
- Events table: `public.event` (PK `event_id bigint`, name `event_name`, soft-delete `is_deleted`)
- Active registrations table: `public.user_event_registrations` (`event_id varchar`, no FK;
  31,189 / 31,192 rows match numeric `event.event_id`; 3 orphan rows use slug `'iclash'`)
- `public.event_registrations` is empty (0 rows), so `v_event_registration_summary` returns 0.
- No top-level or JSONB `capacity` column exists on `public.event`; therefore
  `EVENT_CAPACITY_UTILISATION` remains `schema_validated=False` and returns NULL capacity.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class QueryName(StrEnum):
    """Strict allowlist of permitted operational database operations."""

    EVENT_OVERVIEW = "event_overview"
    EVENT_REGISTRATION_COUNT = "event_registration_count"
    REGISTRATIONS_ACROSS_EVENTS = "registrations_across_events"
    EVENT_CAPACITY_UTILISATION = "event_capacity_utilisation"
    HIGHEST_REGISTRATION_EVENT = "highest_registration_event"
    EVENT_SCHEDULE_AND_VENUE = "event_schedule_and_venue"
    TOTAL_REGISTERED_PARTICIPANTS = "total_registered_participants"


@dataclass(frozen=True)
class RegisteredQuery:
    """Metadata and parameterized SQL template for a single allowlisted query."""

    name: QueryName
    description: str
    sql_template: str
    expected_columns: tuple[str, ...]
    metric_definition: str
    schema_validated: bool = False
    requires_event_param: bool = False


QUERY_REGISTRY: dict[QueryName, RegisteredQuery] = {
    QueryName.TOTAL_REGISTERED_PARTICIPANTS: RegisteredQuery(
        name=QueryName.TOTAL_REGISTERED_PARTICIPANTS,
        description="Count distinct registered participant emails without returning personal data.",
        sql_template=(
            "SELECT COUNT(DISTINCT NULLIF(LOWER(TRIM(user_email)), '')) AS participant_count "
            "FROM public.user_event_registrations"
        ),
        expected_columns=("participant_count",),
        metric_definition=(
            "Distinct non-empty normalized email addresses in event registrations. "
            "This measures registered participants, not physical attendance."
        ),
        schema_validated=True,
    ),
    QueryName.EVENT_OVERVIEW: RegisteredQuery(
        name=QueryName.EVENT_OVERVIEW,
        description="List non-PII active event metadata (ID, name, date, venue, capacity=NULL).",
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, e.event_date, "
            "e.venue, NULL::integer AS capacity "
            "FROM public.event AS e "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "ORDER BY e.event_date ASC, TRIM(e.event_name) ASC"
        ),
        expected_columns=("event_id", "event_name", "event_date", "venue", "capacity"),
        metric_definition=(
            "Active catalogued events from public.event (is_deleted = false). "
            "capacity is NULL because no capacity column exists in the live schema."
        ),
        schema_validated=True,
    ),
    QueryName.EVENT_REGISTRATION_COUNT: RegisteredQuery(
        name=QueryName.EVENT_REGISTRATION_COUNT,
        description="Registration mapping count for a single named active event (no PII).",
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM public.event AS e "
            "LEFT JOIN public.user_event_registrations AS r "
            "ON r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "AND LOWER(TRIM(e.event_name)) = LOWER(TRIM(%(event_name)s)) "
            "GROUP BY e.event_id, TRIM(e.event_name)"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition=(
            "Count of rows in public.user_event_registrations matching numeric event.event_id "
            "(31,189 / 31,192 rows match; 3 orphan 'iclash' slug rows excluded). "
            "Distinct from pass_purchases (4,279) and unique users (4,285)."
        ),
        schema_validated=True,
        requires_event_param=True,
    ),
    QueryName.REGISTRATIONS_ACROSS_EVENTS: RegisteredQuery(
        name=QueryName.REGISTRATIONS_ACROSS_EVENTS,
        description="Registration counts grouped across all active events, highest first.",
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM public.event AS e "
            "LEFT JOIN public.user_event_registrations AS r "
            "ON r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "GROUP BY e.event_id, TRIM(e.event_name) "
            "ORDER BY registration_count DESC, TRIM(e.event_name) ASC"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition=(
            "Per-event registration row count from public.user_event_registrations. "
            "Not equal to unique participants (2,618) because multi-event registration is allowed."
        ),
        schema_validated=True,
    ),
    QueryName.EVENT_CAPACITY_UTILISATION: RegisteredQuery(
        name=QueryName.EVENT_CAPACITY_UTILISATION,
        description=(
            "Capacity utilisation (%) per event — returns NULL capacity/utilisation until "
            "an authoritative capacity source is added."
        ),
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, "
            "COUNT(r.id) AS registration_count, "
            "NULL::integer AS capacity, "
            "NULL::numeric AS utilisation_pct "
            "FROM public.event AS e "
            "LEFT JOIN public.user_event_registrations AS r "
            "ON r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "AND (%(event_name)s::text IS NULL OR "
            "LOWER(TRIM(e.event_name)) = LOWER(TRIM(%(event_name)s::text))) "
            "GROUP BY e.event_id, TRIM(e.event_name) "
            "ORDER BY registration_count DESC, TRIM(e.event_name) ASC"
        ),
        expected_columns=(
            "event_id",
            "event_name",
            "registration_count",
            "capacity",
            "utilisation_pct",
        ),
        metric_definition=(
            "UNRESOLVED: no event capacity column exists in public.event or custom_config JSONB "
            "(only minimumTeamSize/maximumTeamSize are stored)."
        ),
        schema_validated=False,
    ),
    QueryName.HIGHEST_REGISTRATION_EVENT: RegisteredQuery(
        name=QueryName.HIGHEST_REGISTRATION_EVENT,
        description="Identify the active event with the highest current registration count.",
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM public.event AS e "
            "LEFT JOIN public.user_event_registrations AS r "
            "ON r.event_id ~ '^[0-9]+$' AND r.event_id::bigint = e.event_id "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "GROUP BY e.event_id, TRIM(e.event_name) "
            "ORDER BY registration_count DESC, TRIM(e.event_name) ASC "
            "LIMIT 1"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition="Top active event ranked by public.user_event_registrations row count.",
        schema_validated=True,
    ),
    QueryName.EVENT_SCHEDULE_AND_VENUE: RegisteredQuery(
        name=QueryName.EVENT_SCHEDULE_AND_VENUE,
        description="Retrieve active event date, start/end timestamps, and venue (no PII).",
        sql_template=(
            "SELECT e.event_id, TRIM(e.event_name) AS event_name, e.event_date, "
            "e.event_start_at AS start_time, e.event_end_at AS end_time, e.venue "
            "FROM public.event AS e "
            "WHERE COALESCE(e.is_deleted, false) = false "
            "AND (%(event_name)s::text IS NULL OR "
            "LOWER(TRIM(e.event_name)) = LOWER(TRIM(%(event_name)s::text))) "
            "ORDER BY e.event_date ASC, TRIM(e.event_name) ASC"
        ),
        expected_columns=(
            "event_id",
            "event_name",
            "event_date",
            "start_time",
            "end_time",
            "venue",
        ),
        metric_definition=(
            "Canonical schedule and venue metadata from public.event "
            "(note: some events have inverted event_end_at < event_start_at; "
            "see docs/DATA_QUALITY_AND_LIMITATIONS.md)."
        ),
        schema_validated=True,
    ),
}


def get_registered_query(name: QueryName) -> RegisteredQuery:
    """Return an allowlisted RegisteredQuery or raise KeyError if unknown."""
    return QUERY_REGISTRY[name]
