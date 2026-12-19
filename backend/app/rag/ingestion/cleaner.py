"""Conservative text cleaning preserving headings, lists, and policy meaning."""

from __future__ import annotations

import re

_EXCESS_SPACES = re.compile(r"[ \t\f\v]+")
_EXCESS_NEWLINES = re.compile(r"\n{3,}")
_HYPHENATED_BREAK = re.compile(r"([A-Za-z])-\n([a-z])")
_REPEATED_PAGE_FOOTER = re.compile(r"(?im)^\s*page\s+\d+\s+of\s+\d+\s*$")


def clean_text(text: str) -> str:
    """Normalize extracted text while preserving headings, lists, and section boundaries."""
    if not text:
        return ""

    # Normalize line endings and remove null/control artifacts.
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    # Rejoin simple end-of-line word hyphenation from PDF extraction.
    cleaned = _HYPHENATED_BREAK.sub(r"\1\2", cleaned)
    # Remove isolated "Page X of Y" extraction footers.
    cleaned = _REPEATED_PAGE_FOOTER.sub("", cleaned)

    lines = [_EXCESS_SPACES.sub(" ", line).strip() for line in cleaned.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = _EXCESS_NEWLINES.sub("\n\n", cleaned)
    return cleaned.strip()
