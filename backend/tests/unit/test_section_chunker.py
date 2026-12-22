from app.rag.chunking.section_chunker import SectionAwareChunker
from app.rag.models import DocumentRecord, ExtractedPage


def _document(*pages: str) -> DocumentRecord:
    return DocumentRecord(
        document_id="relay-rules",
        document_name="relay.pdf",
        document_type="rulebook",
        source_reference="rulebooks/relay.pdf",
        content_hash="abc",
        event_name="i.Relay",
        pages=[ExtractedPage(index, text) for index, text in enumerate(pages, start=1)],
    )


def test_sections_preserve_context_and_page_provenance() -> None:
    chunks = SectionAwareChunker(30, 5).chunk_document(
        _document(
            "# i.Relay\n## Eligibility\nTeams must be students.",
            "Members must bring identification.\n## Scoring\nPoints are awarded for accuracy.",
        )
    )
    assert len(chunks) == 2
    assert chunks[0].section_path == "i.Relay > Eligibility"
    assert (chunks[0].page_number, chunks[0].page_end) == (1, 2)
    assert chunks[1].section_path == "i.Relay > Scoring"
    assert "accuracy" not in chunks[0].text
    assert "Section: i.Relay > Eligibility" in chunks[0].embedding_text
    assert "Section:" not in chunks[0].text


def test_long_sections_stay_bounded_and_overlap_within_section() -> None:
    body = " ".join(f"word{index}" for index in range(45))
    chunker = SectionAwareChunker(12, 3)
    chunks = chunker.chunk_document(_document(f"# Rules\n{body}\n# Prizes\nPrize details."))
    assert all(chunk.token_count <= 12 for chunk in chunks)
    assert chunks[-1].section_path == "Prizes"
    assert "word" not in chunks[-1].text
    assert chunks == chunker.chunk_document(_document(f"# Rules\n{body}\n# Prizes\nPrize details."))


def test_empty_document_and_plain_text() -> None:
    chunker = SectionAwareChunker(20, 4)
    assert chunker.chunk_document(_document("  ")) == []
    chunks = chunker.chunk_document(_document("A short paragraph. Another sentence."))
    assert len(chunks) == 1
    assert chunks[0].section_path == ""
    assert "Document: relay.pdf" in chunks[0].embedding_text


def test_numbered_rules_are_not_discarded_as_headings() -> None:
    chunks = SectionAwareChunker(40, 5).chunk_document(
        _document("1. Eligibility\n1. Teams must complete registration\n2. Bring identification")
    )
    assert chunks[0].section_path == "Eligibility"
    assert "Teams must complete registration" in chunks[0].text
    assert "Bring identification" in chunks[0].text


def test_quoted_event_headings_keep_rules_with_their_event() -> None:
    chunks = SectionAwareChunker(40, 5).chunk_document(
        _document(
            "## Events\n> 12. **i.Quiz**\n- Rules: Answer questions.\n"
            "> 13. **i.Relay**\n- Rules: Switch codebases."
        )
    )
    assert chunks[0].section_path == "Events > i.Quiz"
    assert chunks[1].section_path == "Events > i.Relay"
    assert "Switch codebases" in chunks[1].text
