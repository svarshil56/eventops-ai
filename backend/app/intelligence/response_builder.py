"""Unified response builder keeping SQL facts and RAG citations strictly distinguishable."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.intelligence.query_router import RouteType
from app.intelligence.sql_tools import SQLToolResult
from app.rag.generation.answer_generator import GroundedAnswer
from app.rag.generation.citations import Citation


@dataclass(frozen=True)
class IntelligenceResponse:
    """Structured response combining optional live SQL metrics and RAG policy evidence."""

    answer: str
    source_type: str  # "database" | "document" | "combined" | "unsupported"
    status: str  # "success" | "partial" | "unavailable" | "unsupported"
    data_retrieved_at: str | None = None
    metrics: list[dict[str, Any]] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _format_sql_summary(sql_result: SQLToolResult) -> str:
    if not sql_result.rows:
        return "No matching records were found in the live database."
    first = sql_result.rows[0]
    if "registration_count" in first and len(sql_result.rows) == 1:
        name = first.get("event_name", "the event")
        count = first["registration_count"]
        if "utilisation_pct" in first and first.get("capacity") is not None:
            return (
                f"Live database data for {name}: {count} registrations / "
                f"{first['capacity']} capacity ({first['utilisation_pct']}% utilisation)."
            )
        return f"Live database data for {name}: {count} registration(s)."
    return f"Retrieved {len(sql_result.rows)} row(s) from the live database."


def build_intelligence_response(
    *,
    route: RouteType,
    sql_result: SQLToolResult | None = None,
    sql_error: str | None = None,
    rag_answer: GroundedAnswer | None = None,
    rag_error: str | None = None,
) -> IntelligenceResponse:
    """Assemble final response preserving source separation and partial-failure transparency."""
    warnings: list[str] = []
    if sql_error:
        warnings.append(sql_error)
    if rag_error:
        warnings.append(rag_error)

    if route == RouteType.UNSUPPORTED:
        return IntelligenceResponse(
            answer=(
                "I can answer questions about live event registrations/capacities/schedules "
                "and document-grounded event rules, policies, or FAQs."
            ),
            source_type="unsupported",
            status="unsupported",
            warnings=warnings,
        )

    parts: list[str] = []
    metrics: list[dict[str, Any]] = []
    citations: list[Citation] = []
    retrieved_at: str | None = None

    if sql_result is not None:
        parts.append(_format_sql_summary(sql_result))
        metrics = sql_result.rows
        retrieved_at = sql_result.retrieved_at
        if not sql_result.schema_validated:
            warnings.append(
                "SQL template schema has not yet been verified against live Neon PostgreSQL."
            )

    if rag_answer is not None:
        parts.append(rag_answer.answer)
        citations = rag_answer.citations

    if not parts:
        return IntelligenceResponse(
            answer="Neither the live database nor document knowledge base is currently available.",
            source_type=route.value,
            status="unavailable",
            warnings=warnings,
        )

    is_partial = (route == RouteType.COMBINED) and (sql_result is None or rag_answer is None)
    return IntelligenceResponse(
        answer=" ".join(parts),
        source_type=route.value,
        status="partial" if is_partial else "success",
        data_retrieved_at=retrieved_at,
        metrics=metrics,
        citations=citations,
        warnings=warnings,
    )
