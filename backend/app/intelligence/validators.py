"""Input validation helpers for safe SQL intelligence queries."""

from __future__ import annotations

import re

_SAFE_EVENT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._\-\u2013:&/()]{0,99}$")


def sanitize_event_query(raw_name: str | None) -> str | None:
    """Validate an event name/identifier extracted from a natural-language question.

    Rejects characters indicative of injection attempts or malformed inputs while
    allowing standard event names (letters, digits, spaces, hyphens, colons, etc.).
    """
    if raw_name is None:
        return None
    cleaned = raw_name.strip()
    if not cleaned:
        return None
    if not _SAFE_EVENT_NAME_RE.match(cleaned):
        raise ValueError("Invalid event name parameter.")
    return cleaned


def contains_sql_injection_pattern(text: str) -> bool:
    """Detect blatant SQL injection syntax in untrusted question/parameter strings."""
    lowered = text.lower()
    patterns = (
        "; drop ",
        "; delete ",
        "; truncate ",
        "union select",
        " or 1=1",
        "--",
        "/*",
    )
    return any(pat in lowered for pat in patterns)
