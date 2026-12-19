"""Unit tests for SentenceTransformerEmbedder using mocked model instances."""

from __future__ import annotations

import pytest

from app.rag.embeddings.base import EmbeddingError
from app.rag.embeddings.sentence_transformer_embedder import SentenceTransformerEmbedder


class _MockModel:
    def __init__(self, dim: int = 3) -> None:
        self._dim = dim
        self.calls: list[tuple[list[str], int, bool]] = []

    def get_sentence_embedding_dimension(self) -> int:
        return self._dim

    def encode(
        self,
        texts: list[str],
        batch_size: int = 32,
        normalize_embeddings: bool = True,
        show_progress_bar: bool = False,
    ) -> list[list[float]]:
        self.calls.append((list(texts), batch_size, normalize_embeddings))
        return [[0.6, 0.8, 0.0][: self._dim] for _ in texts]


def test_embed_documents_and_query_use_same_model_and_dimension() -> None:
    embedder = SentenceTransformerEmbedder(model_name="mock-model", normalize_embeddings=True)
    mock_model = _MockModel(dim=3)
    embedder._model = mock_model  # noqa: SLF001 — inject mock model for unit test
    embedder._dimension = 3  # noqa: SLF001

    doc_vecs = embedder.embed_documents(["Rule A", "Rule B"], batch_size=2)
    assert len(doc_vecs) == 2
    assert all(len(v) == 3 for v in doc_vecs)
    assert mock_model.calls[0] == (["Rule A", "Rule B"], 2, True)

    query_vec = embedder.embed_query("  What is Rule A?  ")
    assert len(query_vec) == 3
    assert mock_model.calls[1] == (["What is Rule A?"], 1, True)


def test_embed_documents_empty_list_returns_empty() -> None:
    embedder = SentenceTransformerEmbedder()
    assert embedder.embed_documents([]) == []


def test_embed_documents_rejects_blank_text() -> None:
    embedder = SentenceTransformerEmbedder()
    with pytest.raises(EmbeddingError, match="empty document text"):
        embedder.embed_documents(["Valid text", "   "])


def test_embed_query_rejects_empty_string() -> None:
    embedder = SentenceTransformerEmbedder()
    with pytest.raises(EmbeddingError, match="Query text cannot be empty"):
        embedder.embed_query("   ")


def test_embed_documents_detects_dimension_mismatch() -> None:
    class _BadDimModel(_MockModel):
        def encode(
            self,
            texts: list[str],
            batch_size: int = 32,
            normalize_embeddings: bool = True,
            show_progress_bar: bool = False,
        ) -> list[list[float]]:
            return [[1.0, 2.0] for _ in texts]  # returns 2D instead of 3D

    embedder = SentenceTransformerEmbedder()
    embedder._model = _BadDimModel(dim=3)  # noqa: SLF001
    embedder._dimension = 3  # noqa: SLF001

    with pytest.raises(EmbeddingError, match="dimension mismatch"):
        embedder.embed_documents(["Sample"])
