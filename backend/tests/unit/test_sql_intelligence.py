"""Unit tests for Phase 5 read-only SQL intelligence, routing, and unified response builder."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.database.connection import DatabaseError, assert_readonly_sql
from app.intelligence.query_registry import QueryName
from app.intelligence.query_router import RouteType, route_question
from app.intelligence.response_builder import build_intelligence_response
from app.intelligence.service import handle_intelligence_query
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.main import create_app
from app.rag.generation.abstention import AnswerStatus
from app.rag.generation.answer_generator import GroundedAnswer
from app.rag.generation.citations import Citation


class _MockExecutor:
    def __init__(self, rows: list[dict[str, Any]] | Exception) -> None:
        self._rows = rows
        self.calls: list[tuple[str, dict[str, Any] | None, int]] = []

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | None = None,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        assert_readonly_sql(sql)
        self.calls.append((sql, params, limit))
        if isinstance(self._rows, Exception):
            raise self._rows
        return self._rows


def test_assert_readonly_sql_blocks_mutations_and_multi_statements() -> None:
    assert_readonly_sql("SELECT COUNT(*) FROM events")
    for bad in (
        "DELETE FROM events",
        "UPDATE events SET capacity = 10",
        "DROP TABLE events",
        "SELECT 1; DROP TABLE events",
        "",
    ):
        with pytest.raises(DatabaseError):
            assert_readonly_sql(bad)


def test_query_router_distinguishes_db_rag_combined_and_unsupported() -> None:
    db = route_question("How many people have registered for SYNAPSE?")
    assert db.route == RouteType.DATABASE
    assert db.sql_query == QueryName.EVENT_REGISTRATION_COUNT
    assert db.event_name == "SYNAPSE"

    highest = route_question("Which event has the highest number of registrations?")
    assert highest.route == RouteType.DATABASE
    assert highest.sql_query == QueryName.HIGHEST_REGISTRATION_EVENT

    cap = route_question("What is the registration capacity utilisation for SYNAPSE?")
    assert cap.route == RouteType.DATABASE
    assert cap.sql_query == QueryName.EVENT_CAPACITY_UTILISATION

    rag = route_question("What are the rules for SYNAPSE?")
    assert rag.route == RouteType.DOCUMENT

    combined = route_question(
        "How many participants have registered for SYNAPSE, and what are its registration rules?"
    )
    assert combined.route == RouteType.COMBINED
    assert combined.sql_query == QueryName.EVENT_REGISTRATION_COUNT

    bad = route_question("'; DROP TABLE events; --")
    assert bad.route == RouteType.UNSUPPORTED

    ambiguous = route_question("Hello there!")
    assert ambiguous.route == RouteType.UNSUPPORTED

    schedule_date = route_question("which events are taking place on the 23rd Oct")
    assert schedule_date.route == RouteType.DATABASE
    assert schedule_date.sql_query == QueryName.EVENT_SCHEDULE_AND_VENUE
    assert schedule_date.event_name is None

    iprompt = route_question("okay..what is the live registration for the iprompt")
    assert iprompt.route == RouteType.DATABASE
    assert iprompt.sql_query == QueryName.EVENT_REGISTRATION_COUNT
    assert iprompt.event_name == "i.Prompt"


def test_sql_tools_execute_parameterized_queries_and_handle_empty_or_error() -> None:
    executor = _MockExecutor(
        [{"event_id": "e1", "event_name": "SYNAPSE", "registration_count": 435}]
    )
    tools = SQLIntelligenceTools(executor)
    res = tools.get_event_registration_count("SYNAPSE")
    assert res.rows[0]["registration_count"] == 435
    assert res.schema_validated is True
    assert executor.calls[0][1] == {"event_name": "SYNAPSE"}
    assert "%(event_name)s" in executor.calls[0][0]

    # Empty result
    empty_tools = SQLIntelligenceTools(_MockExecutor([]))
    assert empty_tools.get_registrations_across_events().rows == []

    # Invalid parameter rejected
    with pytest.raises(ValueError, match="Invalid event name"):
        tools.get_event_registration_count("SYNAPSE; DROP TABLE events")

    # Database error propagated safely
    failing_tools = SQLIntelligenceTools(_MockExecutor(DatabaseError("timeout")))
    with pytest.raises(DatabaseError):
        failing_tools.get_capacity_utilisation("SYNAPSE")


def test_response_builder_preserves_separation_and_partial_failure() -> None:
    executor = _MockExecutor(
        [
            {
                "event_id": "e1",
                "event_name": "SYNAPSE",
                "registration_count": 435,
                "capacity": 500,
                "utilisation_pct": 87.0,
            }
        ]
    )
    sql_res = SQLIntelligenceTools(executor).get_capacity_utilisation("SYNAPSE")
    citation = Citation(
        document_id="doc-1",
        document_name="rules.pdf",
        chunk_id="c1",
        page_number=2,
        page_end=2,
        event_id="e1",
        source_reference="rulebooks/rules.pdf",
    )
    rag_res = GroundedAnswer(
        status=AnswerStatus.ANSWERED,
        answer="Teams must have at most 4 members.",
        abstained=False,
        conflict_detected=False,
        citations=[citation],
    )

    combined = build_intelligence_response(
        route=RouteType.COMBINED,
        sql_result=sql_res,
        rag_answer=rag_res,
    )
    assert combined.status == "success"
    assert combined.source_type == "combined"
    assert combined.data_retrieved_at is not None
    assert "87.0%" in combined.answer
    assert "4 members" in combined.answer
    assert len(combined.citations) == 1

    partial = build_intelligence_response(
        route=RouteType.COMBINED,
        sql_result=sql_res,
        rag_error="Document knowledge base is currently unavailable.",
    )
    assert partial.status == "partial"
    assert len(partial.warnings) >= 1


def test_handle_intelligence_query_uses_injected_sql_tools() -> None:
    executor = _MockExecutor(
        [{"event_id": "e1", "event_name": "SYNAPSE", "registration_count": 120}]
    )
    settings = Settings(_env_file=None, database_url=None)
    resp = handle_intelligence_query(
        "How many people have registered for SYNAPSE?",
        settings,
        sql_tools=SQLIntelligenceTools(executor),
    )
    assert resp.status == "success"
    assert resp.source_type == "database"
    assert resp.metrics[0]["registration_count"] == 120


def test_intelligence_api_endpoint_contract() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        database_url=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
        hf_token=None,
    )
    client = TestClient(app)

    unavail = client.post(
        "/api/intelligence/query",
        json={"question": "How many people have registered for SYNAPSE?"},
    )
    assert unavail.status_code == 200
    assert unavail.json()["status"] == "unavailable"
    assert unavail.json()["source_type"] == "database"

    unsupported = client.post("/api/intelligence/query", json={"question": "Hello"})
    assert unsupported.status_code == 200
    assert unsupported.json()["status"] == "unsupported"
