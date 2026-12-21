"""Curated public festival facts and multilingual topic matching for SAARTHI.

The catalogue is intentionally limited to facts supported by the linked sources.
Detailed rules and live figures continue through the document and live-data routes.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import get_close_matches
from functools import lru_cache

from app.intelligence.validators import contains_sql_injection_pattern

EVENTS_URL = "https://www.ifest26.in/events"
ABOUT_URL = "https://www.ifest26.in/about"
REGISTRATION_URL = "https://www.ifest26.in/purchase-pass"
DAU_REPORT_URL = "https://www.daiict.ac.in/news/7206"


@dataclass(frozen=True)
class FestivalEvent:
    name: str
    description: str
    topics: tuple[str, ...]
    aliases: tuple[str, ...] = ()


EVENTS = (
    FestivalEvent("i.Relay", "A team relay coding challenge.", ("coding", "programming")),
    FestivalEvent(
        "FizzBuzz", "A speed programming challenge.", ("coding", "programming"), ("fizz buzz",)
    ),
    FestivalEvent("BlindCode", "A coding competition.", ("coding", "programming"), ("blind code",)),
    FestivalEvent(
        "Hack the Continuum",
        "A cybersecurity capture-the-flag challenge.",
        ("cybersecurity", "coding"),
        ("hack continuum",),
    ),
    FestivalEvent("RoboWars", "A combat robotics tournament.", ("robotics",), ("robo wars",)),
    FestivalEvent("i.Bot", "A robotics competition.", ("robotics",), ("ibot",)),
    FestivalEvent("RoboSoccer", "A robot soccer competition.", ("robotics",), ("robo soccer",)),
    FestivalEvent("i.Maze", "A robotics maze competition.", ("robotics",), ("imaze",)),
    FestivalEvent(
        "Line Follower", "A line-following robotics competition.", ("robotics",), ("linefollower",)
    ),
    FestivalEvent(
        "AI Triathlon", "An artificial intelligence challenge.", ("ai",), ("ai triathlon",)
    ),
    FestivalEvent("i.Prompt", "An AI prompting challenge.", ("ai",), ("iprompt",)),
    FestivalEvent(
        "i.Capture",
        "A photography and visual arts showcase.",
        ("creative", "photography"),
        ("icapture",),
    ),
    FestivalEvent(
        "i.Papyrus", "A research paper presentation.", ("research", "creative"), ("ipapyrus",)
    ),
    FestivalEvent("Sellout", "A business pitch challenge.", ("business",), ()),
    FestivalEvent("Treasure Hunt", "A campus quest.", ("fun",), ("treasurehunt",)),
    FestivalEvent("i.Cube", "A speedcubing championship.", ("fun",), ("icube",)),
    FestivalEvent(
        "War of DJs", "An electronic music competition.", ("creative", "music"), ("war of dj",)
    ),
)

TOPIC_ALIASES = {
    "coding": ("coding", "code", "competitive programming", "programming", "software"),
    "robotics": ("robotics", "robots", "robot", "robo", "bot"),
    "ai": ("ai", "artificial intelligence", "machine learning", "ml"),
    "cybersecurity": ("cybersecurity", "cyber security", "cyber", "ctf", "hacking"),
    "creative": ("creative", "arts", "art", "cultural", "culture"),
    "photography": ("photography", "photos", "photograph"),
    "research": ("research", "paper presentation"),
    "business": ("business", "entrepreneurship", "startup", "pitch"),
    "music": ("music", "dj", "djs"),
    "fun": ("fun", "recreational", "puzzles"),
}

_WORD_ALIASES = {
    "competitions": "competition",
    "competitons": "competition",
    "competitionss": "competition",
    "contests": "competition",
    "contest": "competition",
    "challenges": "competition",
    "events": "event",
    "activities": "event",
    "list": "list",
    "summarise": "summarize",
    "summary": "summarize",
    "batao": "tell",
    "bataiye": "tell",
    "kaunse": "which",
    "konsa": "which",
    "kaunsi": "which",
    "kya": "what",
    "kitne": "how many",
    "log": "participants",
    "participants": "participants",
    "attendees": "participants",
    "registrants": "participants",
}
_VOCABULARY = set(_WORD_ALIASES) | {
    "participants",
    "registration",
    "registrations",
    "competition",
    "coding",
    "programming",
    "robotics",
    "artificial",
    "intelligence",
    "schedule",
    "venue",
    "rules",
    "eligibility",
    "count",
    "live",
    "theme",
    "festival",
    "events",
    "summarize",
    "organizer",
    "organiser",
    "attendance",
    "attended",
    "attending",
}


@lru_cache(maxsize=2048)
def normalize_question(text: str) -> str:
    """Normalize punctuation, common Hinglish phrases and small spelling mistakes."""
    text = unicodedata.normalize("NFKC", text).lower()
    words = re.findall(r"[a-z0-9]+", text)
    normalized = []
    for word in words:
        if word not in _VOCABULARY and len(word) >= 5:
            matches = get_close_matches(word, sorted(_VOCABULARY), n=1, cutoff=0.82)
            if matches:
                word = matches[0]
        normalized.append(_WORD_ALIASES.get(word, word))
    return " ".join(normalized)


def _has_phrase(text: str, phrase: str) -> bool:
    normalized = normalize_question(phrase)
    return f" {normalized} " in f" {text} "


@dataclass(frozen=True)
class FestivalAnswer:
    text: str
    references: tuple[tuple[str, str], ...]


_DETAIL_WORDS = (
    "rule",
    "rules",
    "rulebook",
    "eligibility",
    "eligible",
    "team size",
    "allowed",
    "requirements",
    "round",
    "rounds",
    "judging",
    "scoring",
    "prize",
    "prizes",
    "schedule",
    "timing",
    "timings",
    "venue",
    "when",
    "where",
    "registration count",
    "participants",
    "registrations",
    "registered",
    "capacity",
    "count",
    "live",
    "register",
    "registration",
    "kaise",
    "how to",
    "contact",
    "coordinator",
    "winner",
    "winners",
    "won",
    "results",
    "result",
    "location",
    "today",
    "tomorrow",
)


def contextualize_question(question: str, context: list[str]) -> str:
    """Carry a prior detail request to a newly named event in a short follow-up."""
    text = normalize_question(question)
    if len(text.split()) > 6 or not any(
        _has_phrase(text, phrase) for phrase in ("and", "what about", "how about")
    ):
        return question
    event = next(
        (
            item
            for item in EVENTS
            if any(_has_phrase(text, name) for name in (item.name, *item.aliases))
        ),
        None,
    )
    if not event or any(_has_phrase(text, word) for word in _DETAIL_WORDS):
        return question
    for previous in reversed(context[-6:]):
        prior = normalize_question(previous)
        for detail in (
            "team size",
            "eligibility",
            "rules",
            "schedule",
            "venue",
            "registration count",
        ):
            if _has_phrase(prior, detail):
                return f"{detail} for {event.name}"
    return question


def answer_festival_question(
    question: str, context: list[str] | None = None
) -> FestivalAnswer | None:
    """Answer public overview questions using topic and entity matching.

    Return None for detailed or live questions so the normal evidence-backed routes handle them.
    """
    if contains_sql_injection_pattern(question):
        return None
    text = normalize_question(question)
    if text in {"hi", "hello", "hey", "namaste", "hey saarthi", "hello saarthi"}:
        return FestivalAnswer(
            "Namaste! I can help with i.FEST competitions, rules, dates "
            "and registration information.",
            (),
        )
    if text in {"thanks", "thank you", "thank you saarthi", "dhanyavad"}:
        return FestivalAnswer("You're welcome! Ask me anything else about i.FEST.", ())
    if any(_has_phrase(text, phrase) for phrase in ("what can you help with", "what can you do")):
        return FestivalAnswer(
            "I can help you explore i.FEST competitions, festival information, event rules, "
            "schedules and registered participant counts.",
            (),
        )
    if any(
        _has_phrase(text, word)
        for word in (
            "attendance",
            "attended",
            "attend",
            "attending",
            "checked in",
            "check in",
        )
    ):
        return FestivalAnswer(
            "I can report registered participants, but I don’t have a verified attendance count. "
            "Ask me how many participants registered.",
            (),
        )
    if any(
        _has_phrase(text, phrase)
        for phrase in (
            "how do i register",
            "how to register",
            "where to register",
            "registration link",
            "registration process",
            "register kaise",
            "registration kaise",
        )
    ):
        return FestivalAnswer(
            "Registration and pass information is available on the official i.FEST page. "
            "Check it for the current availability of passes.",
            (("Official registration information", REGISTRATION_URL),),
        )
    named_event = next(
        (
            item
            for item in EVENTS
            if any(_has_phrase(text, name) for name in (item.name, *item.aliases))
        ),
        None,
    )
    festival_scope = any(_has_phrase(text, phrase) for phrase in ("i fest", "ifest", "festival"))
    if (
        festival_scope
        and not named_event
        and not any(
            _has_phrase(text, word)
            for word in (
                "registration",
                "register",
                "participants",
                "count",
                "rules",
                "schedule",
                "capacity",
            )
        )
    ):
        if any(_has_phrase(text, word) for word in ("theme", "themed", "vishay")):
            return FestivalAnswer(
                "The theme of i.FEST 2026 was **Astral Continuum**.",
                (("Official i.FEST About page", ABOUT_URL),),
            )
        if any(_has_phrase(text, phrase) for phrase in ("how long", "how many days", "duration")):
            if not _has_phrase(text, "until"):
                return FestivalAnswer(
                    "i.FEST 2026 ran for **three days**, from 23 to 25 October.",
                    (("Official i.FEST About page", ABOUT_URL),),
                )
        if any(_has_phrase(text, word) for word in ("when", "dates", "date", "kab")):
            return FestivalAnswer(
                "i.FEST 2026 took place from **23 to 25 October 2026**.",
                (("Official i.FEST About page", ABOUT_URL),),
            )
        if any(_has_phrase(text, word) for word in ("where", "location", "venue", "kahan")):
            return FestivalAnswer(
                "i.FEST 2026 was hosted at **Dhirubhai Ambani University** "
                "in Gandhinagar, Gujarat.",
                (("Official i.FEST About page", ABOUT_URL),),
            )
        if any(
            _has_phrase(text, word)
            for word in (
                "organised",
                "organized",
                "organises",
                "organizes",
                "organizer",
                "organiser",
                "organizing",
                "organising",
                "host",
                "hosted",
            )
        ):
            return FestivalAnswer(
                "The **IEEE Student Branch at Dhirubhai Ambani University** organises i.FEST.",
                (("Official i.FEST About page", ABOUT_URL),),
            )
    if re.search(r"\b(?:on|after|before)\s+\d{1,2}\b", text):
        return None
    if not text or any(_has_phrase(text, word) for word in _DETAIL_WORDS):
        return None

    topics = [
        topic
        for topic, aliases in TOPIC_ALIASES.items()
        if any(_has_phrase(text, alias) for alias in aliases)
    ]
    if (
        topics
        and not any(
            _has_phrase(text, phrase)
            for phrase in (
                "i fest",
                "festival",
                "competition",
                "event",
                "which",
                "list",
                "summarize",
                "tell me",
                "what about",
                "and",
                "show me",
            )
        )
        and len(text.split()) > 2
    ):
        return None
    # A short follow-up can inherit the most recent subject.
    if (
        not topics
        and len(text.split()) <= 6
        and any(
            _has_phrase(text, phrase)
            for phrase in (
                "what about that",
                "tell me more",
                "summarize it",
                "which ones",
                "list them",
            )
        )
    ):
        for previous in reversed((context or [])[-6:]):
            prior = normalize_question(previous)
            topics = [
                topic
                for topic, aliases in TOPIC_ALIASES.items()
                if any(_has_phrase(prior, alias) for alias in aliases)
            ]
            if topics:
                break

    if named_event:
        event = named_event
        return FestivalAnswer(
            f"**{event.name}** — {event.description}",
            (("Official i.FEST events", EVENTS_URL), ("DAU festival report", DAU_REPORT_URL)),
        )
    if not topics and any(
        _has_phrase(text, phrase)
        for phrase in (
            "which events",
            "what events",
            "list events",
            "all events",
            "all competitions",
            "list competitions",
            "what competitions",
        )
    ):
        return FestivalAnswer(
            "Featured i.FEST 2026 competitions included "
            + ", ".join(event.name for event in EVENTS)
            + ". See the official events page for the full programme.",
            (("Official i.FEST events", EVENTS_URL), ("DAU festival report", DAU_REPORT_URL)),
        )
    if topics:
        selected = [event for event in EVENTS if any(topic in event.topics for topic in topics)]
        if selected:
            heading = " and ".join(topics)
            lines = [f"Here are the {heading} highlights from i.FEST 2026."]
            lines.extend(f"- **{event.name}** — {event.description}" for event in selected)
            return FestivalAnswer(
                "\n".join(lines),
                (("Official i.FEST events", EVENTS_URL), ("DAU festival report", DAU_REPORT_URL)),
            )

    if any(
        _has_phrase(text, phrase)
        for phrase in (
            "what is i fest",
            "about i fest",
            "tell me about i fest",
            "fest theme",
            "theme of i fest",
            "i fest theme",
            "who organizes i fest",
            "who organised i fest",
            "who organises i fest",
            "festival theme",
            "about the festival",
            "i fest 2026",
        )
    ):
        return FestivalAnswer(
            "i.FEST 2026 was **Astral Continuum**, a three-day techno-cultural festival "
            "held on 23–25 October at Dhirubhai Ambani University in Gandhinagar. "
            "The IEEE Student Branch organised workshops, competitions, showcases "
            "and cultural activities.",
            (("Official i.FEST About page", ABOUT_URL),),
        )
    return None
