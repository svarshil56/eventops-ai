"""Pydantic schemas for the unified SQL + RAG intelligence endpoint."""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.rag import CitationSchema


class IntelligenceQueryRequest(BaseModel):
    """Request payload for POST /api/intelligence/query."""

    question: str = Field(min_length=1, max_length=2000, description="Organiser question.")
    top_k: int | None = Field(default=None, ge=1, le=20)
    document_type: str | None = Field(default=None, max_length=64)


class IntelligenceQueryResponse(BaseModel):
    """Unified response distinguishing live SQL metrics from RAG citations."""

    answer: str
    source_type: str
    status: str
    data_retrieved_at: str | None = None
    metrics: list[dict[str, Any]] = Field(default_factory=list)
    citations: list[CitationSchema] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
