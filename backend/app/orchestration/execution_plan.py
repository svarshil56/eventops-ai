"""Explicit, inspectable execution plan for unified orchestration requests."""

from __future__ import annotations

from dataclasses import dataclass

from app.orchestration.intent_classifier import AssistantIntent, IntentResult


@dataclass(frozen=True)
class ExecutionPlan:
    """Declares exactly which subsystems should execute for a classified intent."""

    intent: AssistantIntent
    execute_database: bool
    execute_rag: bool
    execute_alerts: bool
    sql_query: str | None = None
    event_name: str | None = None
    resolved_from_context: bool = False


def build_execution_plan(intent_result: IntentResult) -> ExecutionPlan:
    """Map an IntentResult to the minimal required subsystem execution plan."""
    intent = intent_result.intent
    return ExecutionPlan(
        intent=intent,
        execute_database=intent in (AssistantIntent.DATABASE_QUERY, AssistantIntent.COMBINED_QUERY),
        execute_rag=intent in (AssistantIntent.DOCUMENT_QUERY, AssistantIntent.COMBINED_QUERY),
        execute_alerts=intent == AssistantIntent.ALERT_QUERY,
        sql_query=intent_result.sql_query.value if intent_result.sql_query else None,
        event_name=intent_result.event_name,
        resolved_from_context=intent_result.resolved_from_context,
    )
