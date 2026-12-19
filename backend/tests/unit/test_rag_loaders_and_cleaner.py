"""Unit tests for RAG document loaders and conservative text cleaner."""

from pathlib import Path

import pytest

from app.rag.ingestion.cleaner import clean_text
from app.rag.ingestion.loaders import DocumentLoadError, load_document


def test_clean_text_preserves_headings_and_lists() -> None:
    raw = (
        "  # Registration   Rules\r\n\r\n"
        "1.   Carry ID card\n2. Be on time\nPage 1 of 3\n\n\nExtra"
    )
    cleaned = clean_text(raw)
    assert "# Registration Rules" in cleaned
    assert "1. Carry ID card" in cleaned
    assert "2. Be on time" in cleaned
    assert "Page 1 of 3" not in cleaned
    assert "Extra" in cleaned


def test_clean_text_joins_simple_hyphenated_word() -> None:
    assert clean_text("regis-\ntration required") == "registration required"


def test_load_text_document_preserves_pages(tmp_path: Path) -> None:
    rulebooks = tmp_path / "rulebooks"
    rulebooks.mkdir()
    doc_path = rulebooks / "event_a.txt"
    doc_path.write_text("Page one content.\fPage two content.", encoding="utf-8")

    record = load_document(doc_path, input_root=tmp_path, event_id="evt-1", event_name="Event A")
    assert record.document_type == "rulebook"
    assert record.event_id == "evt-1"
    assert len(record.pages) == 2
    assert record.pages[0].page_number == 1
    assert record.pages[1].page_number == 2


def test_load_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(DocumentLoadError, match="File not found"):
        load_document(tmp_path / "missing.pdf", input_root=tmp_path)


def test_load_unsupported_extension_raises(tmp_path: Path) -> None:
    bad = tmp_path / "data.exe"
    bad.write_bytes(b"binary")
    with pytest.raises(DocumentLoadError, match="Unsupported file type"):
        load_document(bad, input_root=tmp_path)


def test_load_corrupted_pdf_raises(tmp_path: Path) -> None:
    bad_pdf = tmp_path / "corrupted.pdf"
    bad_pdf.write_bytes(b"not a real pdf header")
    with pytest.raises(DocumentLoadError, match="Corrupted or unreadable PDF"):
        load_document(bad_pdf, input_root=tmp_path)


def test_load_empty_text_file_returns_empty_page(tmp_path: Path) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n  ", encoding="utf-8")
    record = load_document(empty, input_root=tmp_path)
    assert len(record.pages) == 1
    assert record.pages[0].text.strip() == ""


def test_load_valid_empty_pdf_preserves_page_count(tmp_path: Path) -> None:
    from pypdf import PdfWriter

    pdf_path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_blank_page(width=200, height=200)
    with pdf_path.open("wb") as handle:
        writer.write(handle)

    record = load_document(pdf_path, input_root=tmp_path)
    assert len(record.pages) == 2
    assert record.pages[0].page_number == 1
    assert record.pages[1].page_number == 2
    assert all(p.text == "" for p in record.pages)
