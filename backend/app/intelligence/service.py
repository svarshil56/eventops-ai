"""Service orchestrating deterministic routing across SQL tools and RAG generation."""

from __future__ import annotations

from app.core.config import Settings
from app.database.connection import DatabaseError, NeonReadOnlyExecutor
from app.intelligence.query_router import RouteType, route_question
from app.intelligence.response_builder import IntelligenceResponse, build_intelligence_response
from app.intelligence.sql_tools import (
    SQLIntelligenceTools,
    SQLToolResult,
    build_sql_unavailable_message,
)
from app.rag.embeddings.base import EmbeddingError
from app.rag.generation.answer_generator import GroundedAnswer
from app.rag.generation.base import LLMProviderError
from app.rag.service import build_answer_generator, build_hybrid_retriever
from app.rag.vector_store.base import VectorStoreError


def build_sql_tools(settings: Settings) -> SQLIntelligenceTools:
    """Construct SQLIntelligenceTools backed by NeonReadOnlyExecutor."""
    db_url = settings.database_url.get_secret_value() if settings.database_url else ""
    if not db_url:
        raise DatabaseError("DATABASE_URL is not configured.")
    executor = NeonReadOnlyExecutor(
        database_url=db_url,
        statement_timeout_ms=settings.db_statement_timeout_ms,
        retry_attempts=settings.external_retry_attempts,
        retry_base_delay_seconds=settings.external_retry_base_delay_seconds,
    )
    return SQLIntelligenceTools(executor=executor, max_rows=settings.db_max_rows)


def handle_intelligence_query(
    question: str,
    settings: Settings,
    *,
    top_k: int | None = None,
    document_type: str | None = None,
    sql_tools: SQLIntelligenceTools | None = None,
) -> IntelligenceResponse:
    """Route a natural-language question across SQL, RAG, or both with partial-failure safety."""
    decision = route_question(question)
    if decision.route == RouteType.UNSUPPORTED:
        return build_intelligence_response(route=decision.route)

    sql_result: SQLToolResult | None = None
    sql_error: str | None = None
    rag_answer: GroundedAnswer | None = None
    rag_error: str | None = None

    if decision.route in (RouteType.DATABASE, RouteType.COMBINED) and decision.sql_query:
        try:
            tools = sql_tools or build_sql_tools(settings)
            sql_result = tools.run_query(decision.sql_query, event_name=decision.event_name)
        except (DatabaseError, ValueError) as exc:
            sql_error = build_sql_unavailable_message(exc)

    if decision.route in (RouteType.DOCUMENT, RouteType.COMBINED):
        try:
            retriever = build_hybrid_retriever(settings)
            chunks = retriever.search(
                question,
                top_k=top_k if top_k is not None else settings.rag_top_k,
                document_type=document_type,
            )
            generator = build_answer_generator(settings)
            rag_answer = generator.generate_answer(question, chunks)
        except (EmbeddingError, VectorStoreError, LLMProviderError):
            rag_error = "Document knowledge base is currently unavailable."

    return build_intelligence_response(
        route=decision.route,
        sql_result=sql_result,
        sql_error=sql_error,
        rag_answer=rag_answer,
        rag_error=rag_error,
    )
