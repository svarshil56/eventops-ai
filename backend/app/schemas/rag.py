"""Pydantic request and response schemas for Phase 2 RAG endpoints."""

from pydantic import BaseModel, Field


class RagIngestRequest(BaseModel):
    """Request payload for triggering document ingestion."""

    input_dir: str = Field(
        default="data/documents",
        description="Relative or absolute directory containing source documents.",
    )
    event_id: str | None = Field(default=None, description="Optional event ID to tag documents.")
    event_name: str | None = Field(
        default=None, description="Optional event name to tag documents."
    )
    force: bool = Field(
        default=False,
        description="Re-ingest even if document content hash is unchanged.",
    )


class DocumentIngestionResultSchema(BaseModel):
    """Per-document ingestion outcome."""

    document_id: str
    document_name: str
    source_reference: str
    status: str
    chunk_count: int
    error: str | None = None


class RagIngestResponse(BaseModel):
    """Summary returned by POST /api/rag/ingest."""

    documents_processed: int
    documents_ingested: int
    documents_skipped: int
    documents_failed: int
    chunks_generated: int
    vectors_upserted: int
    results: list[DocumentIngestionResultSchema]


class RagSearchRequest(BaseModel):
    """Request payload for dense similarity search."""

    query: str = Field(min_length=1, max_length=2000, description="User search question.")
    top_k: int | None = Field(default=None, ge=1, le=50)
    event_id: str | None = Field(default=None, max_length=128)
    document_type: str | None = Field(default=None, max_length=64)


class RagSearchResultItem(BaseModel):
    """Single retrieved chunk with score and source metadata."""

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


class RagSearchResponse(BaseModel):
    """Structured response returned by POST /api/rag/search."""

    query: str
    top_k: int
    results: list[RagSearchResultItem]


class RagHealthResponse(BaseModel):
    """Availability status of the embedding model and Pinecone vector store."""

    embedding_model: str
    embedding_available: bool
    pinecone_configured: bool
    pinecone_available: bool
    namespace: str
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    ready: bool


class RagAskRequest(BaseModel):
    """Request payload for grounded answer generation."""

    question: str = Field(min_length=1, max_length=2000, description="Organiser question.")
    top_k: int | None = Field(default=None, ge=1, le=20)
    event_id: str | None = Field(default=None, max_length=128)
    document_type: str | None = Field(default=None, max_length=64)


class CitationSchema(BaseModel):
    """Verified citation mapped strictly to a retrieved chunk."""

    document_id: str
    document_name: str
    chunk_id: str
    page_number: int | None = None
    page_end: int | None = None
    event_id: str | None = None
    source_reference: str
    excerpt: str | None = None


class RagAskResponse(BaseModel):
    """Structured grounded answer response returned by POST /api/rag/ask."""

    question: str
    status: str
    answer: str
    abstained: bool
    conflict_detected: bool
    citations: list[CitationSchema]
    invalid_citations_removed: int
    prompt_version: str
    model_name: str | None = None
    retrieval_latency_ms: float
    generation_latency_ms: float | None = None
