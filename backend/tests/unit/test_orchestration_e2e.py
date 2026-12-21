"""End-to-end orchestration workflow tests (mocked external dependencies)."""

from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient

from app.alerts.engine import AlertEngine
from app.alerts.repository import InMemoryAlertRepository
from app.core.config import Settings, get_settings
from app.database.connection import DatabaseError
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.main import create_app
from app.orchestration.intent_classifier import AssistantIntent, classify_intent
from app.orchestration.orchestrator import EventOpsOrchestrator
from app.rag.embeddings.base import EmbeddingError
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.generation.base import LLMRequest, LLMResponse
from app.rag.models import RetrievalResult


class _MockExecutor:
    def __init__(self, rows: list[dict[str, Any]] | Exception) -> None:
        self._rows = rows

    def execute_readonly(
        self, _sql: str, _params: dict[str, Any] | None = None, *, limit: int = 100
    ) -> list[dict[str, Any]]:
        if isinstance(self._rows, Exception):
            raise self._rows
        return self._rows


class _MockRetriever:
    def __init__(self, chunks: list[RetrievalResult] | Exception) -> None:
        self._chunks = chunks

    def search(self, _q: str, **_kw: Any) -> list[RetrievalResult]:
        if isinstance(self._chunks, Exception):
            raise self._chunks
        return self._chunks


class _StubLLM:
    model_name = "stub-llm"

    def __init__(self, payload: str) -> None:
        self._payload = payload

    def generate(self, _req: LLMRequest) -> LLMResponse:
        return LLMResponse(text=self._payload, model_name=self.model_name, latency_ms=1.0)


def _sample_chunk() -> RetrievalResult:
    return RetrievalResult(
        chunk_id="c1",
        document_id="d1",
        document_name="synapse_rules.pdf",
        document_type="rulebook",
        page_number=3,
        page_end=3,
        chunk_index=0,
        score=0.9,
        text="Maximum team size for SYNAPSE is 4.",
        source_reference="rulebooks/synapse_rules.pdf",
        event_id="synapse",
    )


def _good_gen() -> GroundedAnswerGenerator:
    return GroundedAnswerGenerator(
        provider=_StubLLM(
            json.dumps(
                {
                    "answer": "Maximum team size for SYNAPSE is 4.",
                    "abstained": False,
                    "conflict_detected": False,
                    "cited_chunk_ids": ["c1"],
                }
            )
        )
    )


def test_workflow_1_policy_question() -> None:
    orch = EventOpsOrchestrator(
        retriever=_MockRetriever([_sample_chunk()]),
        answer_generator=_good_gen(),
    )
    resp = orch.handle_query("Explain the registration rules for SYNAPSE.")
    assert resp.intent == "DOCUMENT_QUERY"
    assert resp.status == "success"
    assert resp.execution["rag_executed"] is True
    assert resp.execution["database_executed"] is False
    assert resp.sources["documents"]["citations"][0]["chunk_id"] == "c1"
    assert "total" in resp.latencies_ms


def test_core_member_query_routes_to_rag() -> None:
    orch = EventOpsOrchestrator(
        retriever=_MockRetriever([_sample_chunk()]),
        answer_generator=_good_gen(),
    )

    for question in (
        "senior core",
        "Who are the senior core members?",
        "Detail on Organizing Committee, Leadership & Staff Directory",
        "detilas about the junior core",
        "Give me details about the Junior Core",
    ):
        resp = orch.handle_query(question)
        assert resp.intent == "DOCUMENT_QUERY"
        assert resp.execution["rag_executed"] is True
        assert resp.execution["database_executed"] is False


def test_workflow_2_live_registration_question() -> None:
    tools = SQLIntelligenceTools(
        _MockExecutor([{"event_id": "s1", "event_name": "SYNAPSE", "registration_count": 435}])
    )
    orch = EventOpsOrchestrator(sql_tools=tools)
    resp = orch.handle_query("How many registrations does SYNAPSE currently have?")
    assert resp.intent == "DATABASE_QUERY"
    assert resp.status == "success"
    assert resp.execution["database_executed"] is True
    assert resp.execution["rag_executed"] is False
    assert resp.sources["database"]["metrics"][0]["registration_count"] == 435


def test_workflow_3_combined_question() -> None:
    tools = SQLIntelligenceTools(
        _MockExecutor([{"event_id": "s1", "event_name": "SYNAPSE", "registration_count": 435}])
    )
    orch = EventOpsOrchestrator(
        sql_tools=tools,
        retriever=_MockRetriever([_sample_chunk()]),
        answer_generator=_good_gen(),
    )
    resp = orch.handle_query(
        "How many registrations does SYNAPSE have, and what is its registration policy?"
    )
    assert resp.intent == "COMBINED_QUERY"
    assert resp.status == "success"
    assert resp.execution["database_executed"] is True
    assert resp.execution["rag_executed"] is True
    assert "435" in resp.answer
    assert "team size" in resp.answer.lower()


def test_workflow_4_alert_question() -> None:
    repo = InMemoryAlertRepository()
    engine = AlertEngine(repository=repo, sql_tools=None)
    engine.evaluate_event_rows(
        [{"event_id": "s1", "event_name": "SYNAPSE", "registration_count": 900, "capacity": 1000}]
    )
    orch = EventOpsOrchestrator(alert_repository=repo, alerts_db_configured=True)
    resp = orch.handle_query("Are any events approaching capacity?")
    assert resp.intent == "ALERT_QUERY"
    assert resp.status == "success"
    assert resp.execution["alerts_executed"] is True
    assert resp.sources["alerts"]["active_count"] == 1


def test_workflow_5_and_6_partial_failures() -> None:
    tools = SQLIntelligenceTools(
        _MockExecutor([{"event_id": "s1", "event_name": "SYNAPSE", "registration_count": 435}])
    )
    # SQL succeeds, RAG fails
    orch1 = EventOpsOrchestrator(
        sql_tools=tools,
        retriever=_MockRetriever(EmbeddingError("model down")),
        answer_generator=_good_gen(),
    )
    r1 = orch1.handle_query(
        "How many registrations does SYNAPSE have, and what are its registration rules?"
    )
    assert r1.status == "partial"
    assert r1.sources["database"]["status"] == "success"
    assert r1.sources["documents"]["status"] == "error"

    # RAG succeeds, SQL fails
    orch2 = EventOpsOrchestrator(
        sql_tools=SQLIntelligenceTools(_MockExecutor(DatabaseError("db down"))),
        retriever=_MockRetriever([_sample_chunk()]),
        answer_generator=_good_gen(),
    )
    r2 = orch2.handle_query(
        "How many registrations does SYNAPSE have, and what are its registration rules?"
    )
    assert r2.status == "partial"
    assert r2.sources["database"]["status"] == "error"
    assert r2.sources["documents"]["status"] == "ANSWERED"


def test_workflow_7_unsupported_and_8_missing_evidence() -> None:
    orch = EventOpsOrchestrator(
        retriever=_MockRetriever([]),
        answer_generator=_good_gen(),
    )
    unsup = orch.handle_query("Tell me the weather tomorrow.")
    assert unsup.intent == "UNSUPPORTED_QUERY"
    assert unsup.status == "unsupported"

    missing = orch.handle_query("What are the rules for SYNAPSE?")
    assert missing.sources["documents"]["abstained"] is True
    assert missing.sources["documents"]["status"] == "INSUFFICIENT_EVIDENCE"


def test_followup_context_resolution() -> None:
    res = classify_intent(
        "What about its team size?",
        context_messages=["What are the registration rules for SYNAPSE?"],
    )
    assert res.intent == AssistantIntent.DOCUMENT_QUERY
    assert res.event_name == "SYNAPSE"
    assert res.resolved_from_context is True


def test_unified_assistant_and_system_status_api() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        database_url=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
        hf_token=None,
    )
    client = TestClient(app)

    status_resp = client.get("/api/system/status")
    assert status_resp.status_code == 200
    svcs = {s["name"]: s for s in status_resp.json()["services"]}
    assert svcs["Backend API"]["operational"] is True
    assert svcs["Neon PostgreSQL"]["operational"] is False
    assert svcs["Qdrant Vector DB"]["operational"] is False
    assert svcs["Gemini AI"]["operational"] is False

    query_resp = client.post("/api/assistant/query", json={"question": "Tell me the weather"})
    assert query_resp.status_code == 200
    assert query_resp.json()["intent"] == "UNSUPPORTED_QUERY"
