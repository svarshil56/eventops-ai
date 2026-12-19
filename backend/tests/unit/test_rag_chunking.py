"""Unit tests for token-aware fixed-size chunking."""

import pytest

from app.rag.chunking.fixed_chunker import FixedSizeChunker
from app.rag.models import DocumentRecord, ExtractedPage


def _make_doc(pages: list[ExtractedPage]) -> DocumentRecord:
    return DocumentRecord(
        document_id="doc-1",
        document_name="rules.pdf",
        document_type="rulebook",
        source_reference="rulebooks/rules.pdf",
        content_hash="abc123",
        pages=pages,
        event_id="evt-a",
        event_name="Event A",
    )


def test_chunker_overlap_and_page_ranges() -> None:
    page1 = " ".join(f"p1w{i}" for i in range(10))
    page2 = " ".join(f"p2w{i}" for i in range(10))
    chunker = FixedSizeChunker(chunk_size_tokens=12, overlap_tokens=4)

    chunks = chunker.chunk_document(
        _make_doc([ExtractedPage(1, page1), ExtractedPage(2, page2)])
    )
    assert len(chunks) == 2
    assert chunks[0].page_number == 1
    assert chunks[0].page_end == 2  # spans across pages 1 and 2
    assert chunks[0].chunk_id != chunks[1].chunk_id
    # Overlap check: last 4 tokens of chunk 0 start chunk 1
    assert chunks[0].text.split()[-4:] == chunks[1].text.split()[:4]
    assert chunks[0].event_id == "evt-a"


def test_chunker_empty_document_returns_no_chunks() -> None:
    chunker = FixedSizeChunker(chunk_size_tokens=10, overlap_tokens=2)
    assert chunker.chunk_document(_make_doc([ExtractedPage(1, "   ")])) == []


def test_chunker_short_document_returns_single_chunk() -> None:
    chunker = FixedSizeChunker(chunk_size_tokens=500, overlap_tokens=75)
    chunks = chunker.chunk_document(_make_doc([ExtractedPage(1, "Max team size is 4.")]))
    assert len(chunks) == 1
    assert chunks[0].page_number == 1
    assert chunks[0].page_end == 1


def test_chunker_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="overlap_tokens"):
        FixedSizeChunker(chunk_size_tokens=10, overlap_tokens=10)
