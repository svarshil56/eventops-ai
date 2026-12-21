"""Core domain models for RAG ingestion, chunking, and dense retrieval."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExtractedPage:
    """Single extracted document page with 1-based page number."""

    page_number: int
    text: str


@dataclass(frozen=True)
class DocumentRecord:
    """Loaded and extracted document ready for cleaning and chunking."""

    document_id: str
    document_name: str
    document_type: str
    source_reference: str
    content_hash: str
    pages: list[ExtractedPage]
    event_id: str | None = None
    event_name: str | None = None


@dataclass(frozen=True)
class ChunkRecord:
    """Single deterministic chunk produced from a DocumentRecord."""

    chunk_id: str
    document_id: str
    document_name: str
    document_type: str
    chunk_index: int
    page_number: int
    page_end: int
    text: str
    token_count: int
    source_reference: str
    event_id: str | None = None
    event_name: str | None = None
    section_path: str | None = None

    @property
    def embedding_text(self) -> str:
        """Include source context for section-aware embeddings without changing quotations."""
        if self.section_path is None:
            return self.text
        labels = [f"Document: {self.document_name}"]
        if self.event_name:
            labels.append(f"Event: {self.event_name}")
        if self.section_path:
            labels.append(f"Section: {self.section_path}")
        return "\n".join([*labels, "", self.text])

    def to_pinecone_metadata(self) -> dict[str, Any]:
        """Return Pinecone-compatible metadata without unbounded text or PII."""
        metadata: dict[str, Any] = {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_name": self.document_name,
            "document_type": self.document_type,
            "page_number": self.page_number,
            "page_end": self.page_end,
            "chunk_index": self.chunk_index,
            "source_reference": self.source_reference,
        }
        if self.event_id is not None:
            metadata["event_id"] = self.event_id
        if self.event_name is not None:
            metadata["event_name"] = self.event_name
        if self.section_path:
            metadata["section_path"] = self.section_path
        return metadata


@dataclass(frozen=True)
class VectorMatch:
    """Raw match returned by a VectorStore similarity search."""

    id: str
    score: float
    metadata: dict[str, Any]


@dataclass(frozen=True)
class RetrievalResult:
    """Hydrated retrieval result with full provenance and ranking explainability."""

    chunk_id: str
    document_id: str
    document_name: str
    document_type: str
    page_number: int
    page_end: int
    chunk_index: int
    score: float
    text: str
    source_reference: str
    event_id: str | None = None
    event_name: str | None = None
    retrieval_method: str = "dense"
    sources: list[str] = field(default_factory=list)
    dense_rank: int | None = None
    bm25_rank: int | None = None
    fusion_rank: int | None = None
    fusion_score: float | None = None
    rerank_score: float | None = None
    rerank_rank: int | None = None
    section_path: str | None = None


@dataclass
class DocumentIngestionStatus:
    """Per-document outcome recorded during an ingestion run."""

    document_id: str
    document_name: str
    source_reference: str
    content_hash: str
    status: str  # "ingested" | "dry_run" | "skipped_unchanged" | "empty" | "failed"
    pages_extracted: int = 0
    chunk_count: int = 0
    embeddings_generated: int = 0
    vectors_upserted: int = 0
    obsolete_chunk_ids: list[str] = field(default_factory=list)
    error: str | None = None
    error_category: str | None = None


@dataclass
class IngestionReport:
    """Summary of an ingestion pipeline execution."""

    documents_discovered: int = 0
    documents_processed: int = 0
    documents_ingested: int = 0
    documents_skipped: int = 0
    documents_failed: int = 0
    pages_extracted: int = 0
    chunks_generated: int = 0
    embeddings_generated: int = 0
    vectors_upserted: int = 0
    dry_run: bool = False
    results: list[DocumentIngestionStatus] = field(default_factory=list)
