"""Deterministic intent router separating SQL, RAG, combined, and unsupported queries."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from app.intelligence.query_registry import QueryName
from app.intelligence.validators import contains_sql_injection_pattern
from app.orchestration.festival_knowledge import normalize_question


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
    "rulebook",
    "policy",
    "policies",
    "guideline",
    "guidelines",
    "requirement",
    "requirements",
    "eligibility",
    "team size",
    "team",
    "senior core",
    "junior core",
    "core member",
    "member",
    "members",
    "organizing committee",
    "organising committee",
    "executive board",
    "leadership",
    "staff directory",
    "directory",
    "detail",
    "information",
    "who is",
    "who are",
    "campus entry",
    "delay",
    "delayed",
    "refund",
    "document",
    "documents",
    "faq",
    "allowed",
    "summarise",
    "summarize",
    "summary",
    "explain",
    "tell me about",
    "round",
    "rounds",
    "judging",
    "criteria",
    "prize",
    "prizes",
    "coordinator",
    "contact",
    "disqualif",
    "scoring",
    "format",
    "structure",
    "equipment",
    "dimension",
    "weight",
    "duration",
)

_DB_KEYWORDS = (
    "how many",
    "registration count",
    "registrations",
    "registered",
    "live registration",
    "capacity",
    "utilisation",
    "utilization",
    "highest",
    "most registrations",
    "compare",
    "across events",
    "venue",
    "venues",
    "schedule",
    "schedules",
    "when is",
    "where is",
    "what time",
    "timing",
    "timings",
    "taking place",
    "happening",
    "held on",
    "events on",
    "which events",
    "what events",
    "list events",
    "all events",
    "event date",
    "overview",
    "approaching capacity",
)

_MONTH_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)"
    r"[a-z]*\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(\d{1,2})"
    r"(?:st|nd|rd|th)?\b",
    re.IGNORECASE,
)

_MONTH_MAP = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "sept": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

# Canonical i.Fest event aliases (case-insensitive) -> canonical DB event_name
_IFEST_EVENT_ALIASES: tuple[tuple[str, str], ...] = (
    ("ai triathlon", "AI Triathlon"),
    ("blindc", "BlindC"),
    ("blind c", "BlindC"),
    ("carbonquest", "CarbonQuest – The Net-Zero Challenge"),
    ("carbon quest", "CarbonQuest – The Net-Zero Challenge"),
    ("catch the flag", "Catch The Flag"),
    ("catchtheflag", "Catch The Flag"),
    ("ctf", "Catch The Flag"),
    ("chess64", "Chess64"),
    ("chess 64", "Chess64"),
    ("cinecraft", "CineCraft"),
    ("cryptotrade", "CryptoTrade"),
    ("crypto trade", "CryptoTrade"),
    ("fizzbuzz", "FizzBuzz"),
    ("fizz buzz", "FizzBuzz"),
    ("i.bot", "I.Bot"),
    ("ibot", "I.Bot"),
    ("i.capture", "i.Capture"),
    ("icapture", "i.Capture"),
    ("i.clash", "i.Clash"),
    ("iclash", "i.Clash"),
    ("i.ganith", "i.Ganith"),
    ("iganith", "i.Ganith"),
    ("i.maze", "i.Maze"),
    ("imaze", "i.Maze"),
    ("i.ohunt", "i.OHunt"),
    ("iohunt", "i.OHunt"),
    ("i.papyrus", "i.Papyrus"),
    ("ipapyrus", "i.Papyrus"),
    ("i.prompt", "i.Prompt"),
    ("iprompt", "i.Prompt"),
    ("i.quiz", "i.Quiz"),
    ("iquiz", "i.Quiz"),
    ("i.relay", "i.Relay"),
    ("irelay", "i.Relay"),
    ("i.ride", "i.Ride"),
    ("iride", "i.Ride"),
    ("linefollower", "LineFollower"),
    ("line follower", "LineFollower"),
    ("open box", "Open Box"),
    ("openbox", "Open Box"),
    ("reporeboot", "RepoReboot"),
    ("repo reboot", "RepoReboot"),
    ("reverse coding", "Reverse Coding"),
    ("reversecoding", "Reverse Coding"),
    ("robo soccer", "Robo Soccer"),
    ("robosoccer", "Robo Soccer"),
    ("solarsprint", "SolarSprint – Solar Innovation Challenge"),
    ("solar sprint", "SolarSprint – Solar Innovation Challenge"),
    ("treasure hunt", "Treasure Hunt"),
    ("treasurehunt", "Treasure Hunt"),
)

_EVENT_EXTRACT_RE = re.compile(
    r"\b(?:for|of|in|does)\s+([A-Z][A-Za-z0-9\-\.]*(?:\s+[A-Z0-9][A-Za-z0-9\-\.]*)?)"
)


def extract_month_day(question: str) -> tuple[int, int] | None:
    """Extract (month, day) from natural date phrases like '23rd Oct' or 'October 24'."""
    match = _MONTH_RE.search(question)
    if not match:
        return None
    if match.group(1) and match.group(2):
        day = int(match.group(1))
        month = _MONTH_MAP[match.group(2).lower()]
    else:
        month = _MONTH_MAP[match.group(3).lower()]
        day = int(match.group(4))
    if 1 <= day <= 31:
        return (month, day)
    return None


def extract_event_name(question: str) -> str | None:
    """Match known i.Fest event names first (dot/space tolerant), then capitalized fallback."""
    lowered = question.lower()
    for alias, canonical in _IFEST_EVENT_ALIASES:
        if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", lowered):
            return canonical

    match = _EVENT_EXTRACT_RE.search(question)
    if not match:
        return None
    candidate = match.group(1).strip().rstrip("?.!,")
    stop_words = {"the", "all", "this", "each", "our", "Event", "Events", "Oct", "October"}
    if candidate in stop_words:
        return None
    return candidate


def _is_schedule_or_date_query(lowered: str) -> bool:
    return any(
        kw in lowered
        for kw in (
            "venue",
            "venues",
            "schedule",
            "schedules",
            "when is",
            "where is",
            "what time",
            "timing",
            "timings",
            "taking place",
            "happening",
            "held on",
            "events on",
            "event date",
        )
    ) or extract_month_day(lowered) is not None


def _select_sql_query(lowered: str, event_name: str | None) -> QueryName:
    if "highest" in lowered or "most registrations" in lowered:
        return QueryName.HIGHEST_REGISTRATION_EVENT
    if "capacity" in lowered or "utilisation" in lowered or "utilization" in lowered:
        return QueryName.EVENT_CAPACITY_UTILISATION
    if _is_schedule_or_date_query(lowered):
        return QueryName.EVENT_SCHEDULE_AND_VENUE
    if "across events" in lowered or "compare" in lowered or "all events" in lowered:
        return QueryName.REGISTRATIONS_ACROSS_EVENTS
    if "overview" in lowered or "list events" in lowered or "which events" in lowered:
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
    normalized = normalize_question(text)
    has_date = extract_month_day(lowered) is not None
    has_doc = any(kw in lowered for kw in _DOC_KEYWORDS)
    has_db = has_date or any(kw in lowered for kw in _DB_KEYWORDS)
    event_name = extract_event_name(text)

    if (
        any(word in normalized.split() for word in ("people", "students"))
        and not event_name
        and not any(phrase in normalized for phrase in (
            "registered", "registration", "i fest", "ifest", "event", "participant",
        ))
    ):
        return RoutingDecision(
            route=RouteType.UNSUPPORTED,
            reason="The question does not identify a festival registration context.",
        )

    if any(word in normalized.split() for word in ("participants", "people", "students")) and any(
        word in normalized.split() for word in ("count", "total", "live", "many", "registered")
    ):
        asks_for_rules = any(
            kw in lowered for kw in (
                "rule", "policy", "policies", "eligibility", "guideline",
                "team size", "requirements", "allowed",
            )
        )
        return RoutingDecision(
            route=RouteType.COMBINED if asks_for_rules else RouteType.DATABASE,
            sql_query=(
                QueryName.EVENT_REGISTRATION_COUNT
                if event_name else QueryName.TOTAL_REGISTERED_PARTICIPANTS
            ),
            event_name=event_name,
            reason="Question asks for registered participant counts.",
        )

    if has_db and has_doc:
        # Don't accidentally combine when user only asks "what is the schedule for X"
        only_schedule_what_is = _is_schedule_or_date_query(lowered) and not any(
            kw in lowered
            for kw in (
                "rule",
                "rules",
                "rulebook",
                "policy",
                "guideline",
                "eligibility",
                "team size",
                "prize",
                "judging",
                "round",
                "coordinator",
            )
        )
        if only_schedule_what_is:
            return RoutingDecision(
                route=RouteType.DATABASE,
                sql_query=QueryName.EVENT_SCHEDULE_AND_VENUE,
                event_name=None if has_date and not event_name else event_name,
                reason="Question asks for event schedule, date, or venue from live database.",
            )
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
            event_name=None if has_date and not event_name else event_name,
            reason="Question requests live operational database metrics or schedule.",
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
