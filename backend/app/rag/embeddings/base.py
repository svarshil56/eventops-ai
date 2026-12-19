"""Abstract interface for embedding providers."""

from __future__ import annotations

from typing import Protocol


class EmbeddingError(Exception):
    """Raised when embedding model loading or encoding fails."""


class Embedder(Protocol):
    """Protocol implemented by all document and query embedding services."""

    @property
    def model_name(self) -> str: ...

    @property
    def dimension(self) -> int: ...

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]: ...

    def embed_query(self, query: str) -> list[float]: ...

    def is_available(self) -> bool: ...
