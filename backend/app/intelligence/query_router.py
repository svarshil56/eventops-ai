"""Deterministic intent router separating SQL, RAG, combined, and unsupported queries."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from app.intelligence.query_registry import QueryName
from app.intelligence.validators import contains_sql_injection_pattern


class RouteType(StrEnum):
    """High-level execution route selected for a user question."""

    DATABASE = "database"
    DOCUMENT = "document"
    COMBINED = "combined"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class RoutingDecision:
    """Explainable routing decision produced by QueryRouter."""

    route: RouteType
    sql_query: QueryName | None = None
    event_name: str | None = None
    reason: str = ""


_DOC_KEYWORDS = (
    "rule",
    "rules",
    "policy",
    "policies",
    "guideline",
    "guidelines",
    "requirement",
    "requirements",
    "eligibility",
    "team size",
    "campus entry",
    "delay",
    "delayed",
    "refund",
    "document",
    "documents",
    "faq",
    "allowed",
)

_DB_KEYWORDS = (
    "how many",
    "registration count",
    "registrations",
    "registered",
    "capacity",
    "utilisation",
    "utilization",
    "highest",
    "most registrations",
    "compare",
    "across events",
    "venue",
    "schedule",
    "when is",
    "approaching capacity",
)

_EVENT_EXTRACT_RE = re.compile(
    r"\b(?:for|of|in|does)\s+([A-Z][A-Za-z0-9\-]*(?:\s+[A-Z0-9][A-Za-z0-9\-]*)?)"
)


def extract_event_name(question: str) -> str | None:
    """Conservatively extract a capitalized event name following 'for'/'of'/'in'."""
    match = _EVENT_EXTRACT_RE.search(question)
    if not match:
        return None
    candidate = match.group(1).strip()
    stop_words = {"the", "all", "this", "each", "our", "Event", "Events"}
    if candidate in stop_words:
        return None
    return candidate


def _select_sql_query(lowered: str, event_name: str | None) -> QueryName:
    if "highest" in lowered or "most registrations" in lowered:
        return QueryName.HIGHEST_REGISTRATION_EVENT
    if "capacity" in lowered or "utilisation" in lowered or "utilization" in lowered:
        return QueryName.EVENT_CAPACITY_UTILISATION
    if "across events" in lowered or "compare" in lowered or "all events" in lowered:
        return QueryName.REGISTRATIONS_ACROSS_EVENTS
    if "venue" in lowered or "schedule" in lowered or "when is" in lowered:
        return QueryName.EVENT_SCHEDULE_AND_VENUE
    if "overview" in lowered or "list events" in lowered:
        return QueryName.EVENT_OVERVIEW
    if event_name:
        return QueryName.EVENT_REGISTRATION_COUNT
    return QueryName.REGISTRATIONS_ACROSS_EVENTS


def route_question(question: str) -> RoutingDecision:
    """Classify a natural-language question deterministically without LLM overhead."""
    text = question.strip()
    if not text or contains_sql_injection_pattern(text):
        return RoutingDecision(
            route=RouteType.UNSUPPORTED,
            reason="Question is empty or contains disallowed SQL syntax.",
        )

    lowered = text.lower()
    has_doc = any(kw in lowered for kw in _DOC_KEYWORDS)
    has_db = any(kw in lowered for kw in _DB_KEYWORDS)
    event_name = extract_event_name(text)

    if has_db and has_doc:
        return RoutingDecision(
            route=RouteType.COMBINED,
            sql_query=_select_sql_query(lowered, event_name),
            event_name=event_name,
            reason="Question requests both live operational data and document policy.",
        )
    if has_db:
        return RoutingDecision(
            route=RouteType.DATABASE,
            sql_query=_select_sql_query(lowered, event_name),
            event_name=event_name,
            reason="Question requests live operational database metrics.",
        )
    if has_doc:
        return RoutingDecision(
            route=RouteType.DOCUMENT,
            event_name=event_name,
            reason="Question requests document-grounded rules, policies, or guidelines.",
        )
    return RoutingDecision(
        route=RouteType.UNSUPPORTED,
        reason="Question did not match supported operational or document intents.",
    )
