"""Sentence Transformers embedding service with lazy loading and validation."""

from __future__ import annotations

import logging
from typing import Any

from app.rag.embeddings.base import EmbeddingError

logger = logging.getLogger(__name__)


class SentenceTransformerEmbedder:
    """Wrapper around sentence-transformers ensuring consistent doc/query encoding.

    Default model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, cosine
    similarity, L2-normalized outputs). Model loading is lazy so unit tests and
    API startup remain lightweight when credentials or weights are unavailable.
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        normalize_embeddings: bool = True,
    ) -> None:
        self._model_name = model_name
        self._normalize = normalize_embeddings
        self._model: Any = None
        self._dimension: int | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        model = self._load_model()
        if self._dimension is None:
            self._dimension = int(model.get_sentence_embedding_dimension())
        return self._dimension

    def _load_model(self) -> Any:
        if self._model is not None:
            return self._model
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingError(
                "sentence-transformers is not installed. "
                "Install backend/requirements-rag.txt to enable live embeddings."
            ) from exc
        try:
            logger.info("Loading embedding model: %s", self._model_name)
            self._model = SentenceTransformer(self._model_name)
            self._dimension = int(self._model.get_sentence_embedding_dimension())
            return self._model
        except Exception as exc:
            logger.exception("Failed to load embedding model '%s'", self._model_name)
            raise EmbeddingError(f"Failed to load embedding model: {exc}") from exc

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """Encode document chunks in batches and validate output dimensions."""
        if not texts:
            return []
        if any(not t.strip() for t in texts):
            raise EmbeddingError("Cannot embed empty document text.")

        model = self._load_model()
        try:
            vectors = model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=self._normalize,
                show_progress_bar=False,
            )
            result = [[float(val) for val in vec] for vec in vectors]
        except Exception as exc:
            raise EmbeddingError(f"Document embedding failed: {exc}") from exc

        expected_dim = self.dimension
        for vec in result:
            if len(vec) != expected_dim:
                raise EmbeddingError(
                    f"Embedding dimension mismatch: expected {expected_dim}, got {len(vec)}"
                )
        return result

    def embed_query(self, query: str) -> list[float]:
        """Encode a single user query using the exact same compatible model."""
        if not query or not query.strip():
            raise EmbeddingError("Query text cannot be empty.")
        return self.embed_documents([query.strip()], batch_size=1)[0]

    def is_available(self) -> bool:
        """Check whether the embedding model can be loaded without raising."""
        try:
            self._load_model()
            return True
        except EmbeddingError:
            return False
