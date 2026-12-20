"""Unit tests for QdrantVectorStore using Qdrant's local in-memory engine."""

from __future__ import annotations

import pytest

from app.core.config import Settings
from app.rag.service import build_qdrant_store, build_vector_store
from app.rag.vector_store.base import VectorStoreError
from app.rag.vector_store.qdrant_store import QdrantVectorStore, deterministic_point_id


def test_deterministic_point_id_is_stable_and_namespace_scoped() -> None:
    id_a = deterministic_point_id("doc1::0", "eventops-dev")
    id_b = deterministic_point_id("doc1::0", "eventops-dev")
    id_c = deterministic_point_id("doc1::0", "eventops-prod")
    assert id_a == id_b
    assert id_a != id_c


def test_qdrant_store_requires_url_and_collection() -> None:
    with pytest.raises(VectorStoreError):
        QdrantVectorStore(url="", collection_name="eventops")

    settings = Settings(_env_file=None, vector_store_provider="qdrant", qdrant_url=None)
    with pytest.raises(VectorStoreError, match="Qdrant is not configured"):
        build_qdrant_store(settings)


def test_build_vector_store_selects_qdrant_by_default() -> None:
    settings = Settings(
        _env_file=None,
        vector_store_provider="qdrant",
        qdrant_url="http://localhost:6333",
        qdrant_collection_name="eventops_rulebooks",
    )
    store = build_vector_store(settings)
    assert isinstance(store, QdrantVectorStore)


def test_qdrant_upsert_query_filter_and_delete_in_memory() -> None:
    from qdrant_client import QdrantClient

    client = QdrantClient(":memory:")
    store = QdrantVectorStore(
        url="http://memory",
        collection_name="eventops_test",
        expected_dimension=4,
        client=client,
    )
    # Missing collection fails health check safely
    assert store.health_check() is False

    store.ensure_collection(dimension=4)
    assert store.health_check() is True

    # Dimension mismatch caught
    with pytest.raises(VectorStoreError, match="dimension mismatch"):
        store.ensure_collection(dimension=8)

    count = store.upsert(
        [
            (
                "doc_a::0",
                [1.0, 0.0, 0.0, 0.0],
                {"document_id": "doc_a", "event_id": "1", "document_type": "rulebook"},
            ),
            (
                "doc_b::0",
                [0.0, 1.0, 0.0, 0.0],
                {"document_id": "doc_b", "event_id": "2", "document_type": "faq"},
            ),
        ],
        namespace="eventops-dev",
    )
    assert count == 2

    # Namespace isolation
    assert store.query([1.0, 0.0, 0.0, 0.0], top_k=5, namespace="other-ns") == []

    # Returns logical chunk_id and strips internal _namespace payload field
    hits = store.query(
        [0.95, 0.05, 0.0, 0.0],
        top_k=2,
        namespace="eventops-dev",
        metadata_filter={"event_id": {"$eq": "1"}},
    )
    assert len(hits) == 1
    assert hits[0].id == "doc_a::0"
    assert "_namespace" not in hits[0].metadata
    assert hits[0].metadata["event_id"] == "1"

    # Delete by document_id only removes targeted document
    store.delete_by_document_id("doc_a", namespace="eventops-dev")
    remaining = store.query([0.0, 1.0, 0.0, 0.0], top_k=5, namespace="eventops-dev")
    assert [r.id for r in remaining] == ["doc_b::0"]

    # Delete by logical chunk IDs
    store.delete_by_ids(["doc_b::0"], namespace="eventops-dev")
    assert store.query([0.0, 1.0, 0.0, 0.0], top_k=5, namespace="eventops-dev") == []
