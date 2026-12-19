"""Document loaders for PDF and plain-text/Markdown sources."""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path
from typing import Protocol

from app.rag.models import DocumentRecord, ExtractedPage

logger = logging.getLogger(__name__)

DOCUMENT_TYPE_MAP = {
    "rulebooks": "rulebook",
    "guidelines": "guideline",
    "faqs": "faq",
    "schedules": "schedule",
}

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


class DocumentLoadError(Exception):
    """Raised when a document cannot be validated or extracted."""


class DocumentLoader(Protocol):
    """Interface for format-specific document loaders."""

    def load(
        self,
        file_path: Path,
        *,
        document_id: str,
        document_type: str,
        source_reference: str,
        content_hash: str,
        event_id: str | None = None,
        event_name: str | None = None,
    ) -> DocumentRecord: ...


def compute_file_hash(file_path: Path) -> str:
    """Compute SHA-256 hex digest of raw file bytes for idempotency tracking."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def generate_document_id(source_reference: str) -> str:
    """Generate a deterministic, filesystem-safe document ID from its relative source path."""
    digest = hashlib.sha256(source_reference.replace("\\", "/").encode("utf-8")).hexdigest()[:12]
    stem = re.sub(r"[^a-z0-9]+", "-", Path(source_reference).stem.lower()).strip("-")
    return f"{stem or 'doc'}-{digest}"


class PdfDocumentLoader:
    """Extract page-bounded text from PDF files using pypdf."""

    def load(
        self,
        file_path: Path,
        *,
        document_id: str,
        document_type: str,
        source_reference: str,
        content_hash: str,
        event_id: str | None = None,
        event_name: str | None = None,
    ) -> DocumentRecord:
        try:
            from pypdf import PdfReader
            from pypdf.errors import PdfReadError
        except ImportError as exc:  # pragma: no cover
            raise DocumentLoadError("pypdf is required to load PDF documents.") from exc

        try:
            reader = PdfReader(str(file_path))
            pages = [
                ExtractedPage(page_number=idx, text=(page.extract_text() or ""))
                for idx, page in enumerate(reader.pages, start=1)
            ]
        except (PdfReadError, OSError, ValueError) as exc:
            logger.error("Failed to extract PDF '%s': %s", source_reference, exc)
            raise DocumentLoadError(f"Corrupted or unreadable PDF: {exc}") from exc

        return DocumentRecord(
            document_id=document_id,
            document_name=file_path.name,
            document_type=document_type,
            source_reference=source_reference,
            content_hash=content_hash,
            pages=pages,
            event_id=event_id,
            event_name=event_name,
        )


class TextDocumentLoader:
    """Extract page-bounded text from .txt and .md files (supports form-feed page breaks)."""

    def load(
        self,
        file_path: Path,
        *,
        document_id: str,
        document_type: str,
        source_reference: str,
        content_hash: str,
        event_id: str | None = None,
        event_name: str | None = None,
    ) -> DocumentRecord:
        try:
            raw = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError) as exc:
            logger.error("Failed to read text document '%s': %s", source_reference, exc)
            raise DocumentLoadError(f"Unreadable text document: {exc}") from exc

        raw_pages = raw.split("\f") if "\f" in raw else [raw]
        pages = [
            ExtractedPage(page_number=idx, text=page_text)
            for idx, page_text in enumerate(raw_pages, start=1)
        ]
        return DocumentRecord(
            document_id=document_id,
            document_name=file_path.name,
            document_type=document_type,
            source_reference=source_reference,
            content_hash=content_hash,
            pages=pages,
            event_id=event_id,
            event_name=event_name,
        )


_LOADERS: dict[str, DocumentLoader] = {
    ".pdf": PdfDocumentLoader(),
    ".txt": TextDocumentLoader(),
    ".md": TextDocumentLoader(),
}


DEFAULT_MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB


def load_document(
    file_path: Path,
    *,
    input_root: Path,
    event_id: str | None = None,
    event_name: str | None = None,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> DocumentRecord:
    """Validate and dispatch a document file to the appropriate format loader."""
    if not file_path.exists():
        raise DocumentLoadError(f"File not found: {file_path}")
    if not file_path.is_file():
        raise DocumentLoadError(f"Path is not a file: {file_path}")

    resolved_root = input_root.resolve()
    resolved_file = file_path.resolve()
    if not resolved_file.is_relative_to(resolved_root):
        raise DocumentLoadError(f"Path traversal blocked: '{file_path}' escapes input root.")

    file_size = resolved_file.stat().st_size
    if file_size > max_file_size_bytes:
        raise DocumentLoadError(
            f"File exceeds maximum allowed size ({file_size} > {max_file_size_bytes} bytes)."
        )

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise DocumentLoadError(f"Unsupported file type: {suffix or '<none>'}")

    source_reference = resolved_file.relative_to(resolved_root).as_posix()
    document_type = DOCUMENT_TYPE_MAP.get(file_path.parent.name.lower(), "other")
    document_id = generate_document_id(source_reference)
    content_hash = compute_file_hash(file_path)

    return _LOADERS[suffix].load(
        file_path,
        document_id=document_id,
        document_type=document_type,
        source_reference=source_reference,
        content_hash=content_hash,
        event_id=event_id,
        event_name=event_name,
    )
