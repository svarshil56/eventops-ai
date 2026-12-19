"""Document text extraction and metadata builder for EventOps AI (Phase 1).

Reads original documents from data/documents/<document_type>/ without modifying
them, preserves page boundaries for PDFs, detects likely section headings, and
writes structured per-page JSON and metadata JSON into data/processed/.

No embeddings are generated and nothing is uploaded to Pinecone in Phase 1.

Usage:
    python scripts/ingestion/extract_documents.py
    python scripts/ingestion/extract_documents.py \
        --input-dir data/documents --output-dir data/processed
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

DOCUMENT_TYPE_MAP = {
    "rulebooks": "rulebook",
    "guidelines": "guideline",
    "faqs": "faq",
    "schedules": "schedule",
}

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


def generate_document_id(relative_path: str) -> str:
    """Create a deterministic, filesystem-safe document ID from relative path."""
    digest = hashlib.sha256(relative_path.replace("\\", "/").encode("utf-8")).hexdigest()[:12]
    stem = re.sub(r"[^a-z0-9]+", "-", Path(relative_path).stem.lower()).strip("-")
    return f"{stem or 'doc'}-{digest}"


def detect_headings(text: str) -> list[str]:
    """Heuristically extract likely section headings from page text."""
    headings: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or len(line) > 100:
            continue
        if re.match(r"^#{1,6}\s+\S+", line):
            headings.append(re.sub(r"^#{1,6}\s+", "", line))
        elif re.match(r"^\d+(\.\d+)*\.?\s+[A-Z].+", line):
            headings.append(line)
        elif line.isupper() and len(line) >= 4 and any(ch.isalpha() for ch in line):
            headings.append(line)
    return headings


def extract_pdf_pages(file_path: Path) -> list[dict[str, Any]]:
    """Extract text from each page of a PDF preserving 1-based page numbers."""
    from pypdf import PdfReader

    reader = PdfReader(str(file_path))
    pages: list[dict[str, Any]] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        pages.append(
            {
                "page_number": index,
                "char_count": len(text),
                "headings": detect_headings(text),
                "text": text,
            }
        )
    return pages


def extract_text_file_pages(file_path: Path) -> list[dict[str, Any]]:
    """Extract text from a .txt or .md file, splitting on form-feed if present."""
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    chunks = raw.split("\f") if "\f" in raw else [raw]
    pages: list[dict[str, Any]] = []
    for index, chunk in enumerate(chunks, start=1):
        text = chunk.strip()
        pages.append(
            {
                "page_number": index,
                "char_count": len(text),
                "headings": detect_headings(text),
                "text": text,
            }
        )
    return pages


def extract_document(
    file_path: Path,
    input_root: Path,
    event_id: str | None = None,
    event_name: str | None = None,
    source: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Extract structured page content and metadata for a single document.

    Returns (extracted_payload, metadata_payload).
    """
    rel_path = file_path.relative_to(input_root).as_posix()
    folder_name = file_path.parent.name.lower()
    document_type = DOCUMENT_TYPE_MAP.get(folder_name, "other")
    document_id = generate_document_id(rel_path)
    file_type = file_path.suffix.lower().lstrip(".")

    metadata: dict[str, Any] = {
        "document_id": document_id,
        "document_name": file_path.name,
        "source": source or rel_path,
        "event_id": event_id,
        "event_name": event_name,
        "document_type": document_type,
        "file_type": file_type,
        "page_count": 0,
        "extraction_status": "pending",
    }

    try:
        if file_path.suffix.lower() == ".pdf":
            pages = extract_pdf_pages(file_path)
        elif file_path.suffix.lower() in {".txt", ".md"}:
            pages = extract_text_file_pages(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")

        total_chars = sum(p["char_count"] for p in pages)
        metadata["page_count"] = len(pages)
        metadata["extraction_status"] = "success" if total_chars > 0 else "empty_text"

        extracted = {
            "document_id": document_id,
            "document_name": file_path.name,
            "document_type": document_type,
            "source": metadata["source"],
            "event_id": event_id,
            "event_name": event_name,
            "page_count": len(pages),
            "pages": pages,
        }
        return extracted, metadata
    except Exception as exc:  # noqa: BLE001 — record per-document failure cleanly
        metadata["extraction_status"] = f"failed: {type(exc).__name__}"
        extracted = {
            "document_id": document_id,
            "document_name": file_path.name,
            "document_type": document_type,
            "source": metadata["source"],
            "event_id": event_id,
            "event_name": event_name,
            "page_count": 0,
            "error": str(exc),
            "pages": [],
        }
        return extracted, metadata


def process_directory(input_dir: Path, output_dir: Path) -> list[dict[str, Any]]:
    """Extract all supported documents under input_dir and write structured outputs."""
    extracted_dir = output_dir / "extracted_text"
    metadata_dir = output_dir / "metadata"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(
        path
        for path in input_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    manifest: list[dict[str, Any]] = []
    for file_path in files:
        extracted, metadata = extract_document(file_path, input_root=input_dir)
        doc_id = metadata["document_id"]
        (extracted_dir / f"{doc_id}.json").write_text(
            json.dumps(extracted, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        (metadata_dir / f"{doc_id}.json").write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        manifest.append(metadata)

    (metadata_dir / "manifest.json").write_text(
        json.dumps(
            {
                "document_count": len(manifest),
                "successful": sum(1 for m in manifest if m["extraction_status"] == "success"),
                "empty_or_failed": sum(
                    1 for m in manifest if m["extraction_status"] != "success"
                ),
                "documents": manifest,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract text and metadata from event documents.")
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("data/documents"),
        help="Root directory containing original documents.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/processed"),
        help="Output directory for extracted text and metadata JSON files.",
    )
    args = parser.parse_args()

    manifest = process_directory(args.input_dir, args.output_dir)
    print(
        f"Processed {len(manifest)} document(s). "
        f"Manifest written to {args.output_dir}/metadata/manifest.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
