"""Section-aware chunking for rulebooks, schedules and festival documents."""

from __future__ import annotations

import re

from app.rag.chunking.fixed_chunker import FixedSizeChunker, build_chunk_id
from app.rag.ingestion.cleaner import clean_text
from app.rag.models import ChunkRecord, DocumentRecord

_MARKDOWN_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$")
_QUOTED_EVENT_HEADING = re.compile(r"^(?:>\s*)?\d+\.\s*\*\*(.+?)\*\*.*$")
_NUMBERED_HEADING = re.compile(r"^(\d+(?:\.\d+)*)[.)]?\s+([A-Za-z][^.!?;:]{0,65})$")
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")
_SECTION_TERMS = frozenset(
    """about background eligibility registration rules regulations guidelines requirements format
    schedule venue prizes awards scoring judging safety overview introduction contacts contact
    submission submissions participation teams equipment objectives rounds
    penalties details""".split()
)


def _is_section_title(title: str) -> bool:
    words = re.findall(r"[a-z]+", title.lower())
    sentence_words = {"must", "shall", "should", "will", "is", "are", "can", "may", "have"}
    return bool(
        words
        and not sentence_words.intersection(words)
        and any(word in _SECTION_TERMS for word in words)
    )


def _heading(line: str) -> tuple[int, str] | None:
    match = _QUOTED_EVENT_HEADING.match(line)
    if match:
        return 3, match.group(1).strip()
    match = _MARKDOWN_HEADING.match(line)
    if match:
        return len(match.group(1)), match.group(2).strip()
    if len(line.split()) <= 9 and len(line) <= 70:
        if line.isupper() and _is_section_title(line):
            return 1, line.rstrip(":")
        if line.endswith(":") and len(line) > 2 and not line.startswith(("-", "*")):
            return 2, line[:-1].strip()
        match = _NUMBERED_HEADING.match(line)
        if match and len(match.group(2).split()) <= 7 and _is_section_title(match.group(2)):
            return min(6, match.group(1).count(".") + 1), match.group(2).strip()
    return None


class SectionAwareChunker(FixedSizeChunker):
    """Keep section boundaries and sentence units intact within a maximum word budget.

    The budget is a conservative whitespace estimate, not a model tokenizer.
    Oversized sentences are split as a last resort. Overlap stays within a section.
    """

    def chunk_document(self, document: DocumentRecord) -> list[ChunkRecord]:
        sections: list[tuple[str, list[tuple[str, int]]]] = []
        headings: list[tuple[int, str]] = []
        units: list[tuple[str, int]] = []
        section = ""
        for page in document.pages:
            for raw_line in clean_text(page.text).splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                heading = _heading(line)
                if heading:
                    if units:
                        sections.append((section, units))
                        units = []
                    level, title = heading
                    headings = [(depth, name) for depth, name in headings if depth < level]
                    headings.append((level, title))
                    section = " > ".join(name for _, name in headings)
                    continue
                for sentence in _SENTENCE_BREAK.split(line):
                    words = sentence.split()
                    for start in range(0, len(words), self.chunk_size_tokens):
                        units.append(
                            (
                                " ".join(words[start : start + self.chunk_size_tokens]),
                                page.page_number,
                            )
                        )
        if units:
            sections.append((section, units))

        chunks: list[ChunkRecord] = []
        seen: set[tuple[str, str]] = set()
        for section, units in sections:
            window: list[tuple[str, int]] = []
            size = 0

            def emit(window: list[tuple[str, int]], section: str) -> None:
                if not window:
                    return
                text = "\n".join(part for part, _ in window)
                key = (section, text)
                if key in seen:
                    return
                seen.add(key)
                index = len(chunks)
                chunks.append(
                    ChunkRecord(
                        chunk_id=build_chunk_id(document.document_id, index, f"{section}\n{text}"),
                        document_id=document.document_id,
                        document_name=document.document_name,
                        document_type=document.document_type,
                        chunk_index=index,
                        page_number=min(page for _, page in window),
                        page_end=max(page for _, page in window),
                        text=text,
                        token_count=sum(len(part.split()) for part, _ in window),
                        source_reference=document.source_reference,
                        event_id=document.event_id,
                        event_name=document.event_name,
                        section_path=section,
                    )
                )

            for part, page_number in units:
                count = len(part.split())
                if window and size + count > self.chunk_size_tokens:
                    emit(window, section)
                    overlap: list[tuple[str, int]] = []
                    overlap_size = 0
                    for previous, previous_page in reversed(window):
                        words = previous.split()
                        room = (
                            min(self.overlap_tokens, self.chunk_size_tokens - count) - overlap_size
                        )
                        if room <= 0:
                            break
                        take = words[-room:]
                        overlap.insert(0, (" ".join(take), previous_page))
                        overlap_size += len(take)
                        if len(take) < len(words):
                            break
                    window = overlap
                    size = overlap_size
                window.append((part, page_number))
                size += count
            emit(window, section)
        return chunks
