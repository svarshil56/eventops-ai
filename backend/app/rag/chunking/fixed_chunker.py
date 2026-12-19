"""Token-aware fixed-size chunking baseline with page-range preservation."""

from __future__ import annotations

import hashlib
import re

from app.rag.ingestion.cleaner import clean_text
from app.rag.models import ChunkRecord, DocumentRecord

_TOKEN_PATTERN = re.compile(r"\S+")


def estimate_token_count(text: str) -> int:
    """Return whitespace-delimited token count used for portable baseline chunking."""
    return len(_TOKEN_PATTERN.findall(text))


def build_chunk_id(document_id: str, chunk_index: int, text: str) -> str:
    """Create a deterministic chunk identifier unique to document, index, and content."""
    content_sig = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    return f"{document_id}::chunk-{chunk_index:04d}::{content_sig}"


class FixedSizeChunker:
    """Split a DocumentRecord into overlapping token-bounded chunks.

    Preserves exact 1-based page ranges (`page_number` .. `page_end`) whenever a
    chunk spans multiple pages. Skips empty chunks and deduplicates identical
    chunk text within the same document.
    """

    def __init__(self, chunk_size_tokens: int = 500, overlap_tokens: int = 75) -> None:
        if chunk_size_tokens <= 0:
            raise ValueError("chunk_size_tokens must be positive.")
        if overlap_tokens < 0 or overlap_tokens >= chunk_size_tokens:
            raise ValueError("overlap_tokens must be >= 0 and < chunk_size_tokens.")
        self.chunk_size_tokens = chunk_size_tokens
        self.overlap_tokens = overlap_tokens

    def chunk_document(self, document: DocumentRecord) -> list[ChunkRecord]:
        """Chunk all non-empty pages of a DocumentRecord into ChunkRecords."""
        token_stream: list[tuple[str, int]] = []
        for page in document.pages:
            cleaned = clean_text(page.text)
            if not cleaned:
                continue
            for token in _TOKEN_PATTERN.findall(cleaned):
                token_stream.append((token, page.page_number))

        if not token_stream:
            return []

        step = self.chunk_size_tokens - self.overlap_tokens
        chunks: list[ChunkRecord] = []
        seen_texts: set[str] = set()
        chunk_index = 0

        for start in range(0, len(token_stream), step):
            window = token_stream[start : start + self.chunk_size_tokens]
            if not window:
                break

            text = " ".join(tok for tok, _ in window).strip()
            if not text or text in seen_texts:
                continue
            seen_texts.add(text)

            page_start = window[0][1]
            page_end = window[-1][1]
            chunk_id = build_chunk_id(document.document_id, chunk_index, text)

            chunks.append(
                ChunkRecord(
                    chunk_id=chunk_id,
                    document_id=document.document_id,
                    document_name=document.document_name,
                    document_type=document.document_type,
                    chunk_index=chunk_index,
                    page_number=page_start,
                    page_end=page_end,
                    text=text,
                    token_count=len(window),
                    source_reference=document.source_reference,
                    event_id=document.event_id,
                    event_name=document.event_name,
                )
            )
            chunk_index += 1

            if start + self.chunk_size_tokens >= len(token_stream):
                break

        return chunks
