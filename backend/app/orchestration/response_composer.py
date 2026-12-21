"""Unified response composer preserving explicit source attribution and partial failures."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.alerts.models import AlertRecord
from app.intelligence.query_router import extract_month_day
from app.intelligence.sql_tools import SQLToolResult
from app.orchestration.execution_plan import ExecutionPlan
from app.orchestration.intent_classifier import AssistantIntent
from app.rag.generation.answer_generator import GroundedAnswer


@dataclass(frozen=True)
class OrchestratedResponse:
    """Final response returned by EventOpsOrchestrator and POST /api/assistant/query."""

    request_id: str
    intent: str
    answer: str
    status: str  # "success" | "partial" | "unavailable" | "unsupported"
    sources: dict[str, Any]
    execution: dict[str, Any]
    latencies_ms: dict[str, float] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def _filter_rows_by_date(
    rows: list[dict[str, Any]],
    question: str | None,
) -> tuple[list[dict[str, Any]], tuple[int, int] | None]:
    """Filter schedule rows by a requested month/day (e.g. '23rd Oct') when present."""
    if not question:
        return rows, None
    md = extract_month_day(question)
    if md is None:
        return rows, None
    month, day = md
    token = f"-{month:02d}-{day:02d}"
    matched = [
        r
        for r in rows
        if token in str(r.get("event_date") or "") or token in str(r.get("start_time") or "")
    ]
    return matched, md


def _format_event_date(raw: Any) -> str:
    text = str(raw or "").strip()
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return text[:10]
    return text or "TBA"


def _summarize_sql(
    sql_result: SQLToolResult,
    rows: list[dict[str, Any]],
    md: tuple[int, int] | None,
) -> str:
    month_names = (
        "",
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    )
    if not rows:
        if md is not None:
            return f"No active events are scheduled on {md[1]} {month_names[md[0]]}."
        return "No matching festival information was found."

    first = rows[0]
    if "participant_count" in first:
        return (
            f"There are **{first['participant_count']} unique registered participants** "
            "across event registrations. This is a registration count, not an attendance count."
        )
    if "registration_count" in first and len(rows) == 1:
        name = first.get("event_name", "the event")
        count = first["registration_count"]
        if "utilisation_pct" in first and first.get("capacity") is not None:
            return (
                f"{name} has {count} registrations / "
                f"{first['capacity']} capacity ({first['utilisation_pct']}% utilisation)."
            )
        return f"{name} currently has {count} registration(s)."

    if "venue" in first and ("event_date" in first or "start_time" in first):
        header = (
            f"Events scheduled on {md[1]} {month_names[md[0]]} ({len(rows)}):"
            if md is not None
            else f"Event schedule & venues ({len(rows)}):"
        )
        lines = [header]
        for r in rows[:30]:
            name = r.get("event_name", "Event")
            venue = r.get("venue") or "TBA"
            date_str = _format_event_date(r.get("event_date") or r.get("start_time"))
            lines.append(f"- **{name}** — {venue} ({date_str})")
        return "\n".join(lines)

    return f"Found {len(rows)} matching festival result(s)."


def _summarize_alerts(alerts: list[AlertRecord]) -> str:
    if not alerts:
        return "No active alerts. All monitored events are currently below the warning threshold."
    items = "; ".join(f"{a.event_name} ({a.current_utilisation:.2f}%)" for a in alerts[:5])
    return f"Active registration capacity alerts ({len(alerts)}): {items}."


def compose_assistant_response(
    *,
    request_id: str,
    plan: ExecutionPlan,
    sql_result: SQLToolResult | None = None,
    sql_error: str | None = None,
    rag_answer: GroundedAnswer | None = None,
    rag_error: str | None = None,
    alerts: list[AlertRecord] | None = None,
    alerts_error: str | None = None,
    latencies_ms: dict[str, float] | None = None,
    database_executed: bool = False,
    rag_executed: bool = False,
    alerts_executed: bool = False,
    question: str | None = None,
) -> OrchestratedResponse:
    """Compose unified answer keeping DB, RAG, and Alert outputs strictly attributed."""
    warnings: list[str] = []
    sources: dict[str, Any] = {}
    sections: list[str] = []

    if plan.intent == AssistantIntent.UNSUPPORTED_QUERY:
        return OrchestratedResponse(
            request_id=request_id,
            intent=plan.intent.value,
            answer=(
                "I can help with i.FEST events, rules, schedules and registration information. "
                "Try asking about a competition or a specific event."
            ),
            status="unsupported",
            sources={},
            execution={
                "database_executed": False,
                "rag_executed": False,
                "alerts_executed": False,
                "resolved_from_context": plan.resolved_from_context,
            },
            latencies_ms=latencies_ms or {},
        )

    if plan.execute_database:
        if sql_result is not None:
            filtered_rows, md = _filter_rows_by_date(sql_result.rows, question)
            sections.append(_summarize_sql(sql_result, filtered_rows, md))
            sources["database"] = {
                "status": "success",
                "retrieved_at": sql_result.retrieved_at,
                "metrics": filtered_rows,
                "schema_validated": sql_result.schema_validated,
            }
            if not sql_result.schema_validated:
                warnings.append("SQL template schema not yet verified against live Neon.")
        else:
            err = sql_error or "Live database information could not be retrieved."
            warnings.append(err)
            sources["database"] = {"status": "error", "error": err, "metrics": []}

    if plan.execute_rag:
        if rag_answer is not None:
            sections.append(f"Policy information: {rag_answer.answer}")
            sources["documents"] = {
                "status": rag_answer.status.value,
                "abstained": rag_answer.abstained,
                "conflict_detected": rag_answer.conflict_detected,
                "citations": [
                    {
                        "document_id": c.document_id,
                        "document_name": c.document_name,
                        "chunk_id": c.chunk_id,
                        "page_number": c.page_number,
                        "page_end": c.page_end,
                        "event_id": c.event_id,
                        "source_reference": c.source_reference,
                        "excerpt": c.excerpt,
                    }
                    for c in rag_answer.citations
                ],
            }
        else:
            err = rag_error or "Document knowledge base is currently unavailable."
            warnings.append(err)
            sources["documents"] = {"status": "error", "error": err, "citations": []}

    if plan.execute_alerts:
        if alerts is not None:
            sections.append(_summarize_alerts(alerts))
            sources["alerts"] = {
                "status": "success",
                "active_count": len(alerts),
                "alerts": [
                    {
                        "alert_id": a.alert_id,
                        "event_id": a.event_id,
                        "event_name": a.event_name,
                        "current_utilisation": a.current_utilisation,
                        "status": a.status.value,
                        "message": a.message,
                    }
                    for a in alerts
                ],
            }
        else:
            err = alerts_error or "Alert monitoring data is currently unavailable."
            warnings.append(err)
            sources["alerts"] = {"status": "error", "error": err, "alerts": []}

    succeeded_count = sum(
        [
            sql_result is not None,
            rag_answer is not None,
            alerts is not None,
        ]
    )
    planned_count = sum([plan.execute_database, plan.execute_rag, plan.execute_alerts])

    if succeeded_count == 0:
        status = "unavailable"
        answer = "Festival information is currently unavailable. Please try again later."
    elif succeeded_count < planned_count:
        status = "partial"
        answer = " ".join(sections)
    else:
        status = "success"
        answer = " ".join(sections)

    return OrchestratedResponse(
        request_id=request_id,
        intent=plan.intent.value,
        answer=answer,
        status=status,
        sources=sources,
        execution={
            "database_executed": database_executed,
            "rag_executed": rag_executed,
            "alerts_executed": alerts_executed,
            "resolved_from_context": plan.resolved_from_context,
        },
        latencies_ms=latencies_ms or {},
        warnings=warnings,
    )
