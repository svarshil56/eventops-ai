"""Pydantic schemas for the unified EventOps AI assistant and system status endpoints."""

from typing import Any

from pydantic import BaseModel, Field


class AssistantQueryRequest(BaseModel):
    """Request payload for POST /api/assistant/query."""

    question: str = Field(min_length=1, max_length=2000)
    context_messages: list[str] = Field(
        default_factory=list,
        max_length=6,
        description="Bounded recent user turns for resolving follow-up references.",
    )
    top_k: int | None = Field(default=None, ge=1, le=20)
    document_type: str | None = Field(default=None, max_length=64)


class AssistantQueryResponse(BaseModel):
    """Unified orchestrated response across SQL, RAG, and Alert subsystems."""

    request_id: str
    intent: str
    answer: str
    status: str
    sources: dict[str, Any] = Field(default_factory=dict)
    execution: dict[str, Any] = Field(default_factory=dict)
    latencies_ms: dict[str, float] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class ServiceStatusItem(BaseModel):
    """Honest operational status for a single subsystem."""

    name: str
    configured: bool
    operational: bool
    detail: str


class SystemStatusResponse(BaseModel):
    """Aggregated subsystem status returned by GET /api/system/status."""

    services: list[ServiceStatusItem]
