"""Deterministic intent classifier with lightweight bounded follow-up resolution."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from app.intelligence.query_registry import QueryName
from app.intelligence.query_router import RouteType, extract_event_name, route_question


class AssistantIntent(StrEnum):
    """Top-level intents routed by the unified EventOps AI orchestrator."""

    DOCUMENT_QUERY = "DOCUMENT_QUERY"
    DATABASE_QUERY = "DATABASE_QUERY"
    COMBINED_QUERY = "COMBINED_QUERY"
    ALERT_QUERY = "ALERT_QUERY"
    UNSUPPORTED_QUERY = "UNSUPPORTED_QUERY"


@dataclass(frozen=True)
class IntentResult:
    """Explainable intent classification result."""

    intent: AssistantIntent
    sql_query: QueryName | None = None
    event_name: str | None = None
    resolved_from_context: bool = False
    reason: str = ""


_ALERT_KEYWORDS = (
    "approaching capacity",
    "near capacity",
    "active alert",
    "active alerts",
    "capacity alert",
    "capacity alerts",
    "any alerts",
    "warning threshold",
)

_FOLLOWUP_PRONOUN_RE = re.compile(r"\b(its|it|that event|this event)\b", re.IGNORECASE)


def resolve_context_event(question: str, context_messages: list[str]) -> tuple[str | None, bool]:
    """Resolve a simple follow-up pronoun ('its', 'that event') from bounded recent context."""
    explicit = extract_event_name(question)
    if explicit:
        return explicit, False
    if not context_messages or not _FOLLOWUP_PRONOUN_RE.search(question):
        return None, False

    # Scan most-recent user message backwards (bounded by caller).
    for prev in reversed(context_messages):
        candidate = extract_event_name(prev)
        if candidate:
            return candidate, True
    return None, False


def classify_intent(
    question: str,
    *,
    context_messages: list[str] | None = None,
) -> IntentResult:
    """Classify a user question into one of the five supported orchestrator intents."""
    text = question.strip()
    if not text:
        return IntentResult(intent=AssistantIntent.UNSUPPORTED_QUERY, reason="Empty question.")

    lowered = text.lower()
    if any(kw in lowered for kw in _ALERT_KEYWORDS):
        event_name, from_ctx = resolve_context_event(text, context_messages or [])
        return IntentResult(
            intent=AssistantIntent.ALERT_QUERY,
            event_name=event_name,
            resolved_from_context=from_ctx,
            reason="Question asks about registration capacity alerts.",
        )

    event_name, from_ctx = resolve_context_event(text, context_messages or [])
    effective_question = (
        _FOLLOWUP_PRONOUN_RE.sub(f"for {event_name}", text, count=1)
        if from_ctx and event_name
        else text
    )

    decision = route_question(effective_question)
    if decision.route == RouteType.COMBINED:
        return IntentResult(
            intent=AssistantIntent.COMBINED_QUERY,
            sql_query=decision.sql_query,
            event_name=event_name or decision.event_name,
            resolved_from_context=from_ctx,
            reason=decision.reason,
        )
    if decision.route == RouteType.DATABASE:
        return IntentResult(
            intent=AssistantIntent.DATABASE_QUERY,
            sql_query=decision.sql_query,
            event_name=event_name or decision.event_name,
            resolved_from_context=from_ctx,
            reason=decision.reason,
        )
    if decision.route == RouteType.DOCUMENT:
        return IntentResult(
            intent=AssistantIntent.DOCUMENT_QUERY,
            event_name=event_name or decision.event_name,
            resolved_from_context=from_ctx,
            reason=decision.reason,
        )

    return IntentResult(
        intent=AssistantIntent.UNSUPPORTED_QUERY,
        reason=decision.reason,
    )
