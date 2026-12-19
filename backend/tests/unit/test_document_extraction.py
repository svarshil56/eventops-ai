"""Unit tests for document text extraction and metadata generation (fixtures only)."""

import importlib.util
import json
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "ingestion" / "extract_documents.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("extract_documents", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_process_directory_preserves_pages_and_metadata(tmp_path: Path) -> None:
    mod = _load_module()
    input_dir = tmp_path / "documents"
    rulebooks = input_dir / "rulebooks"
    rulebooks.mkdir(parents=True)

    sample_doc = rulebooks / "sample_event_rules.md"
    sample_doc.write_text(
        "# Registration Rules\n\nMaximum team size is 4.\f# Venue Guidelines\n\nCarry ID cards.",
        encoding="utf-8",
    )

    output_dir = tmp_path / "processed"
    manifest = mod.process_directory(input_dir, output_dir)

    assert len(manifest) == 1
    meta = manifest[0]
    expected_keys = {
        "document_id",
        "document_name",
        "source",
        "event_id",
        "event_name",
        "document_type",
        "file_type",
        "page_count",
        "extraction_status",
    }
    assert expected_keys.issubset(meta.keys())
    assert meta["document_type"] == "rulebook"
    assert meta["file_type"] == "md"
    assert meta["page_count"] == 2
    assert meta["extraction_status"] == "success"

    extracted_file = output_dir / "extracted_text" / f"{meta['document_id']}.json"
    extracted = json.loads(extracted_file.read_text(encoding="utf-8"))
    assert len(extracted["pages"]) == 2
    assert extracted["pages"][0]["page_number"] == 1
    assert "Registration Rules" in extracted["pages"][0]["headings"]
    assert extracted["pages"][1]["page_number"] == 2
    assert "Venue Guidelines" in extracted["pages"][1]["headings"]

    manifest_file = output_dir / "metadata" / "manifest.json"
    assert manifest_file.exists()
    manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert manifest_data["successful"] == 1
    assert manifest_data["empty_or_failed"] == 0


def test_detect_headings_handles_numbered_and_upper() -> None:
    mod = _load_module()
    text = "GENERAL POLICIES\n1. Eligibility Criteria\nAll participants must register."
    headings = mod.detect_headings(text)
    assert "GENERAL POLICIES" in headings
    assert "1. Eligibility Criteria" in headings
