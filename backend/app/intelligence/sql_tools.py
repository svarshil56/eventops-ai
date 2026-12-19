"""Safe execution layer for allowlisted read-only SQL intelligence tools."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.database.connection import DatabaseError, ReadOnlyQueryExecutor
from app.intelligence.query_registry import QueryName, get_registered_query
from app.intelligence.validators import sanitize_event_query

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SQLToolResult:
    """Structured result returned by an allowlisted SQL intelligence tool."""

    query_name: QueryName
    rows: list[dict[str, Any]]
    retrieved_at: str
    metric_definition: str
    schema_validated: bool
    parameters_used: dict[str, Any] = field(default_factory=dict)


class SQLIntelligenceTools:
    """Executes only predefined parameterized queries through a ReadOnlyQueryExecutor."""

    def __init__(self, executor: ReadOnlyQueryExecutor, *, max_rows: int = 100) -> None:
        self._executor = executor
        self._max_rows = max_rows

    def run_query(
        self,
        query_name: QueryName,
        *,
        event_name: str | None = None,
    ) -> SQLToolResult:
        """Validate inputs, run an allowlisted query, and attach a freshness timestamp."""
        registered = get_registered_query(query_name)
        safe_event = sanitize_event_query(event_name)
        if registered.requires_event_param and not safe_event:
            raise ValueError(f"Query '{query_name.value}' requires an event_name parameter.")

        params: dict[str, Any] = {}
        if "%(event_name)s" in registered.sql_template:
            params["event_name"] = safe_event

        rows = self._executor.execute_readonly(
            registered.sql_template,
            params,
            limit=self._max_rows,
        )
        retrieved_at = datetime.now(UTC).isoformat()
        logger.info(
            "SQL tool '%s' executed: rows=%d schema_validated=%s",
            query_name.value,
            len(rows),
            registered.schema_validated,
        )
        return SQLToolResult(
            query_name=query_name,
            rows=rows,
            retrieved_at=retrieved_at,
            metric_definition=registered.metric_definition,
            schema_validated=registered.schema_validated,
            parameters_used=params,
        )

    def get_event_registration_count(self, event_name: str) -> SQLToolResult:
        return self.run_query(QueryName.EVENT_REGISTRATION_COUNT, event_name=event_name)

    def get_registrations_across_events(self) -> SQLToolResult:
        return self.run_query(QueryName.REGISTRATIONS_ACROSS_EVENTS)

    def get_capacity_utilisation(self, event_name: str | None = None) -> SQLToolResult:
        return self.run_query(QueryName.EVENT_CAPACITY_UTILISATION, event_name=event_name)

    def get_highest_registration_event(self) -> SQLToolResult:
        return self.run_query(QueryName.HIGHEST_REGISTRATION_EVENT)

    def get_event_overview(self) -> SQLToolResult:
        return self.run_query(QueryName.EVENT_OVERVIEW)

    def get_event_schedule_and_venue(self, event_name: str | None = None) -> SQLToolResult:
        return self.run_query(QueryName.EVENT_SCHEDULE_AND_VENUE, event_name=event_name)


def build_sql_unavailable_message(exc: Exception) -> str:
    """Return a safe user-facing error message without leaking raw SQL or DB internals."""
    if isinstance(exc, DatabaseError):
        return "Live database information could not be retrieved right now."
    return "Unable to evaluate live database metrics for this request."
