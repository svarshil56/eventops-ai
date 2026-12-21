"""Central SAARTHI orchestrator coordinating SQL, RAG, and Alert subsystems."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from app.alerts.repository import AlertRepository
from app.core.logging import request_id_ctx
from app.database.connection import DatabaseError
from app.intelligence.query_registry import QueryName
from app.intelligence.sql_tools import (
    SQLIntelligenceTools,
    SQLToolResult,
    build_sql_unavailable_message,
)
from app.orchestration.execution_plan import build_execution_plan
from app.orchestration.festival_knowledge import answer_festival_question, contextualize_question
from app.orchestration.intent_classifier import classify_intent
from app.orchestration.response_composer import OrchestratedResponse, compose_assistant_response
from app.rag.embeddings.base import EmbeddingError
from app.rag.generation.answer_generator import GroundedAnswer, GroundedAnswerGenerator
from app.rag.generation.base import LLMProviderError
from app.rag.vector_store.base import VectorStoreError

logger = logging.getLogger(__name__)

MAX_CONTEXT_MESSAGES = 6


class EventOpsOrchestrator:
    """Executes minimal subsystem plans without duplicating RAG, SQL, or Alert logic."""

    def __init__(
        self,
        *,
        sql_tools: SQLIntelligenceTools | None = None,
        sql_error_message: str | None = None,
        retriever: Any = None,
        answer_generator: GroundedAnswerGenerator | None = None,
        rag_error_message: str | None = None,
        alert_repository: AlertRepository | None = None,
        alerts_db_configured: bool = False,
    ) -> None:
        self._sql_tools = sql_tools
        self._sql_error_message = sql_error_message
        self._retriever = retriever
        self._answer_generator = answer_generator
        self._rag_error_message = rag_error_message
        self._alert_repository = alert_repository
        self._alerts_db_configured = alerts_db_configured

    def handle_query(
        self,
        question: str,
        *,
        context_messages: list[str] | None = None,
        top_k: int = 5,
        document_type: str | None = None,
    ) -> OrchestratedResponse:
        """Classify intent, build minimal execution plan, execute safely, and compose response."""
        req_id = request_id_ctx.get() or uuid.uuid4().hex
        total_start = time.perf_counter()
        latencies: dict[str, float] = {}

        bounded_ctx = (context_messages or [])[-MAX_CONTEXT_MESSAGES:]
        effective_question = contextualize_question(question, bounded_ctx)
        festival_answer = answer_festival_question(effective_question, bounded_ctx)
        if festival_answer:
            return OrchestratedResponse(
                request_id=req_id,
                intent="FESTIVAL_QUERY",
                answer=festival_answer.text,
                status="success",
                sources={
                    "festival": {
                        "references": [
                            {"title": title, "url": url}
                            for title, url in festival_answer.references
                        ]
                    }
                },
                execution={},
            )
        cls_start = time.perf_counter()
        intent_result = classify_intent(effective_question, context_messages=bounded_ctx)
        latencies["intent_classification"] = round((time.perf_counter() - cls_start) * 1000, 2)
        plan = build_execution_plan(intent_result)

        sql_result: SQLToolResult | None = None
        sql_error: str | None = None
        rag_answer: GroundedAnswer | None = None
        rag_error: str | None = None
        alerts_list = None
        alerts_error: str | None = None
        db_executed = False
        rag_executed = False
        alerts_executed = False

        if plan.execute_database:
            db_start = time.perf_counter()
            if self._sql_tools is None or plan.sql_query is None:
                sql_error = self._sql_error_message or "Live database is not configured."
            else:
                try:
                    db_executed = True
                    sql_result = self._sql_tools.run_query(
                        QueryName(plan.sql_query), event_name=plan.event_name
                    )
                except (DatabaseError, ValueError) as exc:
                    sql_error = build_sql_unavailable_message(exc)
            latencies["database"] = round((time.perf_counter() - db_start) * 1000, 2)

        if plan.execute_rag:
            rag_start = time.perf_counter()
            if self._retriever is None or self._answer_generator is None:
                rag_error = self._rag_error_message or "Document RAG pipeline is not configured."
            else:
                try:
                    rag_executed = True
                    retrieval_question = effective_question
                    if intent_result.resolved_from_context and intent_result.event_name:
                        retrieval_question = (
                            f"{effective_question} (Event: {intent_result.event_name})"
                        )
                    chunks = self._retriever.search(
                        retrieval_question, top_k=top_k, document_type=document_type
                    )
                    rag_answer = self._answer_generator.generate_answer(retrieval_question, chunks)
                except (EmbeddingError, VectorStoreError, LLMProviderError) as exc:
                    logger.warning("RAG subsystem failed during orchestration: %s", exc)
                    rag_error = "Document knowledge base is currently unavailable."
            latencies["rag"] = round((time.perf_counter() - rag_start) * 1000, 2)

        if plan.execute_alerts:
            alert_start = time.perf_counter()
            if self._alert_repository is None or not self._alerts_db_configured:
                alerts_error = (
                    "Live alert monitoring is currently unavailable (Neon DB not configured)."
                )
            else:
                alerts_executed = True
                alerts_list = self._alert_repository.list_active()
            latencies["alerts"] = round((time.perf_counter() - alert_start) * 1000, 2)

        latencies["total"] = round((time.perf_counter() - total_start) * 1000, 2)
        response = compose_assistant_response(
            request_id=req_id,
            plan=plan,
            sql_result=sql_result,
            sql_error=sql_error,
            rag_answer=rag_answer,
            rag_error=rag_error,
            alerts=alerts_list,
            alerts_error=alerts_error,
            latencies_ms=latencies,
            database_executed=db_executed,
            rag_executed=rag_executed,
            alerts_executed=alerts_executed,
            question=question,
        )
        logger.info(
            "Orchestrated query: intent=%s status=%s db=%s rag=%s alerts=%s total_ms=%.2f",
            response.intent,
            response.status,
            db_executed,
            rag_executed,
            alerts_executed,
            latencies["total"],
        )
        return response
