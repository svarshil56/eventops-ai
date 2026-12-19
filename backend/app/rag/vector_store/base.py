"""Abstract vector store interface decoupling RAG logic from Pinecone."""

from __future__ import annotations

from typing import Any, Protocol

from app.rag.models import VectorMatch


class VectorStoreError(Exception):
    """Raised on vector database connectivity, validation, or operation errors."""


class VectorStore(Protocol):
    """Minimal contract for dense vector storage and similarity search."""

    def upsert(
        self,
        vectors: list[tuple[str, list[float], dict[str, Any]]],
        *,
        namespace: str,
    ) -> int: ...

    def query(
        self,
        vector: list[float],
        *,
        top_k: int,
        namespace: str,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorMatch]: ...

    def delete_by_document_id(self, document_id: str, *, namespace: str) -> None: ...

    def delete_by_ids(self, vector_ids: list[str], *, namespace: str) -> None: ...

    def health_check(self) -> bool: ...
