"""Allowlisted, parameterized SQL query registry (EventOps AI Phase 5).

IMPORTANT: All templates below have `schema_validated=False` because live Neon
PostgreSQL credentials have not been provided yet. Replace table/column names
with verified identifiers after running `scripts/database/inspect_schema.py`.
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
    QueryName.EVENT_OVERVIEW: RegisteredQuery(
        name=QueryName.EVENT_OVERVIEW,
        description="List non-PII event metadata (ID, name, date, venue, capacity).",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, e.event_date, e.venue, e.capacity "
            "FROM events AS e "
            "ORDER BY e.event_date ASC, e.name ASC"
        ),
        expected_columns=("event_id", "event_name", "event_date", "venue", "capacity"),
        metric_definition="Catalogued events from the operational events table.",
        schema_validated=False,
    ),
    QueryName.EVENT_REGISTRATION_COUNT: RegisteredQuery(
        name=QueryName.EVENT_REGISTRATION_COUNT,
        description="Confirmed registration count for a single named event (aggregate, no PII).",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM events AS e "
            "LEFT JOIN user_event_registrations AS r ON r.event_id = e.id "
            "WHERE LOWER(e.name) = LOWER(%(event_name)s) "
            "GROUP BY e.id, e.name"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition=(
            "Count of rows in user_event_registrations per event. "
            "UNRESOLVED until live schema verifies pass purchases vs. event registrations."
        ),
        schema_validated=False,
        requires_event_param=True,
    ),
    QueryName.REGISTRATIONS_ACROSS_EVENTS: RegisteredQuery(
        name=QueryName.REGISTRATIONS_ACROSS_EVENTS,
        description="Registration counts grouped across all events, highest first.",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM events AS e "
            "LEFT JOIN user_event_registrations AS r ON r.event_id = e.id "
            "GROUP BY e.id, e.name "
            "ORDER BY registration_count DESC, e.name ASC"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition=(
            "Per-event registration row count. Not equal to unique users if multi-event "
            "registration is permitted."
        ),
        schema_validated=False,
    ),
    QueryName.EVENT_CAPACITY_UTILISATION: RegisteredQuery(
        name=QueryName.EVENT_CAPACITY_UTILISATION,
        description="Capacity utilisation (%) per event or for a specific named event.",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, "
            "COUNT(r.id) AS registration_count, e.capacity, "
            "ROUND((COUNT(r.id)::numeric / NULLIF(e.capacity, 0)) * 100, 2) AS utilisation_pct "
            "FROM events AS e "
            "LEFT JOIN user_event_registrations AS r ON r.event_id = e.id "
            "WHERE (%(event_name)s IS NULL OR LOWER(e.name) = LOWER(%(event_name)s)) "
            "GROUP BY e.id, e.name, e.capacity "
            "ORDER BY utilisation_pct DESC NULLS LAST, e.name ASC"
        ),
        expected_columns=(
            "event_id",
            "event_name",
            "registration_count",
            "capacity",
            "utilisation_pct",
        ),
        metric_definition=(
            "(registration_count / capacity) * 100 using NULLIF(capacity, 0) to avoid "
            "division by zero."
        ),
        schema_validated=False,
    ),
    QueryName.HIGHEST_REGISTRATION_EVENT: RegisteredQuery(
        name=QueryName.HIGHEST_REGISTRATION_EVENT,
        description="Identify the event(s) with the highest current registration count.",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, "
            "COUNT(r.id) AS registration_count "
            "FROM events AS e "
            "LEFT JOIN user_event_registrations AS r ON r.event_id = e.id "
            "GROUP BY e.id, e.name "
            "ORDER BY registration_count DESC, e.name ASC "
            "LIMIT 1"
        ),
        expected_columns=("event_id", "event_name", "registration_count"),
        metric_definition="Top event ranked by confirmed registration count.",
        schema_validated=False,
    ),
    QueryName.EVENT_SCHEDULE_AND_VENUE: RegisteredQuery(
        name=QueryName.EVENT_SCHEDULE_AND_VENUE,
        description="Retrieve event date, start/end times, and venue (no PII).",
        sql_template=(
            "SELECT e.id AS event_id, e.name AS event_name, e.event_date, "
            "e.start_time, e.end_time, e.venue "
            "FROM events AS e "
            "WHERE (%(event_name)s IS NULL OR LOWER(e.name) = LOWER(%(event_name)s)) "
            "ORDER BY e.event_date ASC, e.name ASC"
        ),
        expected_columns=(
            "event_id",
            "event_name",
            "event_date",
            "start_time",
            "end_time",
            "venue",
        ),
        metric_definition="Canonical schedule and venue metadata from the events table.",
        schema_validated=False,
    ),
}


def get_registered_query(name: QueryName) -> RegisteredQuery:
    """Return an allowlisted RegisteredQuery or raise KeyError if unknown."""
    return QUERY_REGISTRY[name]
