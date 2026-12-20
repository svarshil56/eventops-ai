"""Product-level organiser scenario validation tests (Scenarios A through I).

All external dependencies (Neon, Pinecone, Hugging Face) are mocked.
"""

from __future__ import annotations

import json
from typing import Any

from app.alerts.engine import AlertEngine
from app.alerts.repository import InMemoryAlertRepository
from app.database.connection import DatabaseError
from app.intelligence.sql_tools import SQLIntelligenceTools
from app.orchestration.orchestrator import EventOpsOrchestrator
from app.rag.embeddings.base import EmbeddingError
from app.rag.generation.answer_generator import GroundedAnswerGenerator
from app.rag.generation.base import LLMRequest, LLMResponse
from app.rag.models import RetrievalResult


class _MockExec:
    def __init__(self, rows: list[dict[str, Any]] | Exception) -> None:
        self._rows = rows

    def execute_readonly(
        self, _sql: str, _params: dict[str, Any] | None = None, *, limit: int = 100
    ) -> list[dict[str, Any]]:
        if isinstance(self._rows, Exception):
            raise self._rows
        return self._rows


class _MockRet:
    def __init__(self, chunks: list[RetrievalResult] | Exception) -> None:
        self._chunks = chunks

    def search(self, _q: str, **_kw: Any) -> list[RetrievalResult]:
        if isinstance(self._chunks, Exception):
            raise self._chunks
        return self._chunks


class _StubLLM:
    model_name = "stub-llm"

    def __init__(self, out: str) -> None:
        self._out = out

    def generate(self, _req: LLMRequest) -> LLMResponse:
        return LLMResponse(text=self._out, model_name=self.model_name, latency_ms=0.5)


def _chunk(cid: str, doc: str, text: str, page: int = 1) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=cid,
        document_id=doc,
        document_name=f"{doc}.pdf",
        document_type="rulebook",
        page_number=page,
        page_end=page,
        chunk_index=0,
        score=0.92,
        text=text,
        source_reference=f"rulebooks/{doc}.pdf",
        event_id="synapse",
    )


def test_scenario_a_policy_question() -> None:
    gen = GroundedAnswerGenerator(
        provider=_StubLLM(
            json.dumps(
                {
                    "answer": "SYNAPSE requires valid college IDs and max 4 members per team.",
                    "abstained": False,
                    "conflict_detected": False,
                    "cited_chunk_ids": ["c1"],
                }
            )
        )
    )
    orch = EventOpsOrchestrator(
        retriever=_MockRet([_chunk("c1", "synapse_rules", "Max 4 members; ID required.", 2)]),
        answer_generator=gen,
    )
    r = orch.handle_query("What are the registration rules for SYNAPSE?")
    assert r.intent == "DOCUMENT_QUERY"
    assert r.status == "success"
    assert r.sources["documents"]["citations"][0]["page_number"] == 2
    assert r.execution["database_executed"] is False


def test_scenario_b_live_registrations() -> None:
    tools = SQLIntelligenceTools(
        _MockExec([{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 850}])
    )
    orch = EventOpsOrchestrator(sql_tools=tools)
    r = orch.handle_query("How many registrations does SYNAPSE currently have?")
    assert r.intent == "DATABASE_QUERY"
    assert r.status == "success"
    assert r.sources["database"]["retrieved_at"] is not None
    assert r.sources["database"]["metrics"][0]["registration_count"] == 850
    assert r.execution["rag_executed"] is False


def test_scenario_c_combined_question() -> None:
    tools = SQLIntelligenceTools(
        _MockExec([{"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 850}])
    )
    gen = GroundedAnswerGenerator(
        provider=_StubLLM(
            json.dumps(
                {
                    "answer": "Teams must have at most 4 members.",
                    "abstained": False,
                    "conflict_detected": False,
                    "cited_chunk_ids": ["c1"],
                }
            )
        )
    )
    orch = EventOpsOrchestrator(
        sql_tools=tools,
        retriever=_MockRet([_chunk("c1", "synapse_rules", "Max 4 members.", 2)]),
        answer_generator=gen,
    )
    r = orch.handle_query(
        "How many registrations does SYNAPSE have, and what are its registration rules?"
    )
    assert r.intent == "COMBINED_QUERY"
    assert r.status == "success"
    assert r.execution["database_executed"] is True
    assert r.execution["rag_executed"] is True
    assert "850" in r.answer and "4 members" in r.answer


def test_scenario_d_capacity_monitoring_and_deduplication() -> None:
    repo = InMemoryAlertRepository()
    engine = AlertEngine(repository=repo, sql_tools=None, warning_threshold=85.0)
    rows = [
        {"event_id": "syn", "event_name": "SYNAPSE", "registration_count": 850, "capacity": 1000}
    ]
    s1 = engine.evaluate_event_rows(rows)
    s2 = engine.evaluate_event_rows(rows)
    assert s1.alerts_created == 1
    assert s2.alerts_created == 0
    assert len(repo.list_active()) == 1
    assert repo.list_active()[0].current_utilisation == 85.0


def test_scenario_e_missing_documentation_abstains() -> None:
    gen = GroundedAnswerGenerator(provider=_StubLLM("{}"))
    orch = EventOpsOrchestrator(retriever=_MockRet([]), answer_generator=gen)
    r = orch.handle_query("What is the refund policy for international travel?")
    assert r.sources["documents"]["abstained"] is True
    assert r.sources["documents"]["status"] == "INSUFFICIENT_EVIDENCE"


def test_scenario_f_conflicting_documentation() -> None:
    gen = GroundedAnswerGenerator(
        provider=_StubLLM(
            json.dumps(
                {
                    "answer": "Conflicting rules: Doc A allows 4 members; Doc B allows 5 members.",
                    "abstained": False,
                    "conflict_detected": True,
                    "cited_chunk_ids": ["c1", "c2"],
                }
            )
        )
    )
    orch = EventOpsOrchestrator(
        retriever=_MockRet(
            [_chunk("c1", "doc_a", "Max 4 members."), _chunk("c2", "doc_b", "Max 5 members.")]
        ),
        answer_generator=gen,
    )
    r = orch.handle_query("What are the team size rules for SYNAPSE?")
    assert r.sources["documents"]["conflict_detected"] is True
    assert len(r.sources["documents"]["citations"]) == 2


def test_scenario_g_external_rag_failure() -> None:
    orch = EventOpsOrchestrator(
        retriever=_MockRet(EmbeddingError("Pinecone unreachable")),
        answer_generator=GroundedAnswerGenerator(provider=_StubLLM("{}")),
    )
    r = orch.handle_query("What are the rules for SYNAPSE?")
    assert r.status == "unavailable"
    assert r.sources["documents"]["status"] == "error"


def test_scenario_h_database_failure_preserves_rag() -> None:
    gen = GroundedAnswerGenerator(
        provider=_StubLLM(
            json.dumps(
                {
                    "answer": "Teams must register online.",
                    "abstained": False,
                    "conflict_detected": False,
                    "cited_chunk_ids": ["c1"],
                }
            )
        )
    )
    orch = EventOpsOrchestrator(
        sql_tools=SQLIntelligenceTools(_MockExec(DatabaseError("Neon timeout"))),
        retriever=_MockRet([_chunk("c1", "synapse_rules", "Register online.")]),
        answer_generator=gen,
    )
    r = orch.handle_query(
        "How many registrations does SYNAPSE have, and what are its registration rules?"
    )
    assert r.status == "partial"
    assert r.sources["database"]["status"] == "error"
    assert r.sources["documents"]["status"] == "ANSWERED"


def test_scenario_i_ambiguous_question() -> None:
    orch = EventOpsOrchestrator()
    r = orch.handle_query("Can you help me with something?")
    assert r.intent == "UNSUPPORTED_QUERY"
    assert r.status == "unsupported"
