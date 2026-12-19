"""Unit tests for PineconeVectorStore using mocked Pinecone SDK objects."""

from __future__ import annotations

import sys
import types
from typing import Any

import pytest

from app.rag.vector_store.base import VectorStoreError
from app.rag.vector_store.pinecone_store import PineconeVectorStore


class _FakeIndex:
    def __init__(self) -> None:
        self.upserts: list[tuple[list[dict[str, Any]], str]] = []
        self.queries: list[dict[str, Any]] = []
        self.deletes: list[dict[str, Any]] = []

    def upsert(self, vectors: list[dict[str, Any]], namespace: str) -> None:
        self.upserts.append((vectors, namespace))

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self.queries.append(kwargs)
        return {
            "matches": [
                {
                    "id": "doc-1::chunk-0000::abcd1234",
                    "score": 0.91,
                    "metadata": {"document_id": "doc-1", "page_number": 2},
                }
            ]
        }

    def delete(self, **kwargs: Any) -> None:
        self.deletes.append(kwargs)

    def describe_index_stats(self) -> dict[str, Any]:
        return {"total_vector_count": 1}


def _install_fake_pinecone(
    monkeypatch: pytest.MonkeyPatch,
    *,
    existing_names: list[str],
    dimension: int = 384,
) -> _FakeIndex:
    fake_index = _FakeIndex()

    class _FakePinecone:
        def __init__(self, api_key: str) -> None:
            self.api_key = api_key

        def list_indexes(self) -> list[dict[str, str]]:
            return [{"name": n} for n in existing_names]

        def describe_index(self, name: str) -> dict[str, Any]:
            return {"name": name, "dimension": dimension, "metric": "cosine"}

        def Index(self, name: str) -> _FakeIndex:  # noqa: N802 — matches Pinecone SDK
            return fake_index

    fake_module = types.ModuleType("pinecone")
    fake_module.Pinecone = _FakePinecone  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pinecone", fake_module)
    return fake_index


def test_pinecone_store_requires_credentials() -> None:
    with pytest.raises(VectorStoreError, match="required"):
        PineconeVectorStore(api_key="", index_name="test-index")


def test_pinecone_store_rejects_missing_index(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_pinecone(monkeypatch, existing_names=["other-index"])
    store = PineconeVectorStore(api_key="fake-key", index_name="eventops-index")
    with pytest.raises(VectorStoreError, match="does not exist"):
        store.query([0.1, 0.2], top_k=5, namespace="eventops-dev")


def test_pinecone_store_rejects_dimension_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_pinecone(monkeypatch, existing_names=["eventops-index"], dimension=768)
    store = PineconeVectorStore(
        api_key="fake-key", index_name="eventops-index", expected_dimension=384
    )
    with pytest.raises(VectorStoreError, match="dimension mismatch"):
        store.query([0.1, 0.2], top_k=5, namespace="eventops-dev")


def test_pinecone_store_upsert_query_delete_and_health(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_index = _install_fake_pinecone(
        monkeypatch, existing_names=["eventops-index"], dimension=384
    )
    store = PineconeVectorStore(
        api_key="fake-key", index_name="eventops-index", expected_dimension=384
    )

    count = store.upsert(
        [
            ("c1", [0.1, 0.2], {"document_id": "doc-1"}),
            ("c2", [0.3, 0.4], {"document_id": "doc-1"}),
        ],
        namespace="eventops-dev",
        batch_size=1,
    )
    assert count == 2
    assert len(fake_index.upserts) == 2  # batched by 1

    matches = store.query(
        [0.1, 0.2],
        top_k=5,
        namespace="eventops-dev",
        metadata_filter={"event_id": {"$eq": "evt-1"}},
    )
    assert len(matches) == 1
    assert matches[0].id == "doc-1::chunk-0000::abcd1234"
    assert matches[0].score == 0.91
    assert fake_index.queries[0]["filter"] == {"event_id": {"$eq": "evt-1"}}

    store.delete_by_document_id("doc-1", namespace="eventops-dev")
    assert fake_index.deletes[0] == {
        "filter": {"document_id": {"$eq": "doc-1"}},
        "namespace": "eventops-dev",
    }
    assert store.health_check() is True
