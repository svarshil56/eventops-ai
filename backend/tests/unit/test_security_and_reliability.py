"""Security and reliability regression tests for EventOps AI."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.retry import retry_with_backoff
from app.main import create_app
from app.rag.ingestion.loaders import DocumentLoadError, load_document
from app.rag.vector_store.pinecone_store import PineconeVectorStore


def test_ingest_blocks_path_traversal(tmp_path: Path) -> None:
    app = create_app()
    allowed_root = tmp_path / "documents"
    allowed_root.mkdir()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="development",
        rag_allowed_ingest_root=str(allowed_root),
    )
    client = TestClient(app)

    response = client.post("/api/rag/ingest", json={"input_dir": str(tmp_path / "..")})
    assert response.status_code == 400
    assert "allowed documents root" in response.json()["detail"]


def test_ingest_rejects_wrong_admin_api_key() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="development",
        rag_admin_api_key="correct-key",
    )
    client = TestClient(app)

    response = client.post(
        "/api/rag/ingest",
        headers={"X-Admin-API-Key": "wrong-key"},
        json={"input_dir": "data/documents"},
    )
    assert response.status_code == 403


def test_search_rejects_oversized_query_and_event_id() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    client = TestClient(app)

    assert client.post("/api/rag/search", json={"query": "x" * 2001}).status_code == 422
    assert (
        client.post("/api/rag/search", json={"query": "rules", "event_id": "e" * 200}).status_code
        == 422
    )
    assert client.post("/api/rag/search", json={"query": ""}).status_code == 422


def test_search_handles_sql_injection_string_safely() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
    )
    client = TestClient(app)

    # Returns clean 503 (Pinecone unconfigured), never executes SQL or exposes stack traces.
    response = client.post(
        "/api/rag/search",
        json={"query": "'; DROP TABLE events; --", "event_id": "1 OR 1=1"},
    )
    assert response.status_code == 503
    assert "DROP TABLE" not in response.text


def test_load_document_blocks_path_traversal_and_oversized_file(tmp_path: Path) -> None:
    root = tmp_path / "allowed"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("do not read", encoding="utf-8")

    with pytest.raises(DocumentLoadError, match="Path traversal blocked"):
        load_document(outside, input_root=root)

    big_file = root / "big.txt"
    big_file.write_text("a" * 200, encoding="utf-8")
    with pytest.raises(DocumentLoadError, match="maximum allowed size"):
        load_document(big_file, input_root=root, max_file_size_bytes=50)


def test_retry_with_backoff_recovers_and_short_circuits() -> None:
    attempts = 0

    def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise TimeoutError("temporary timeout")
        return "ok"

    assert retry_with_backoff(flaky, max_attempts=3, base_delay_seconds=0.0) == "ok"
    assert attempts == 3

    non_retry_attempts = 0

    def fatal() -> None:
        nonlocal non_retry_attempts
        non_retry_attempts += 1
        raise ValueError("bad input")

    with pytest.raises(ValueError, match="bad input"):
        retry_with_backoff(fatal, max_attempts=3, base_delay_seconds=0.0)
    assert non_retry_attempts == 1


def test_pinecone_query_retries_transient_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    call_count = 0

    class _FlakyIndex:
        def query(self, **_kwargs: Any) -> dict[str, Any]:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise TimeoutError("transient network hiccup")
            return {"matches": [{"id": "c1", "score": 0.88, "metadata": {"document_id": "d1"}}]}

    class _FakePinecone:
        def __init__(self, api_key: str) -> None:
            self.api_key = api_key

        def list_indexes(self) -> list[dict[str, str]]:
            return [{"name": "idx"}]

        def describe_index(self, name: str) -> dict[str, Any]:
            return {"name": name, "dimension": 2, "metric": "cosine"}

        def Index(self, _name: str) -> _FlakyIndex:  # noqa: N802
            return _FlakyIndex()

    fake_module = types.ModuleType("pinecone")
    fake_module.Pinecone = _FakePinecone  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pinecone", fake_module)

    store = PineconeVectorStore(
        api_key="fake",
        index_name="idx",
        expected_dimension=2,
        retry_attempts=2,
        retry_base_delay_seconds=0.0,
    )
    matches = store.query([0.1, 0.2], top_k=1, namespace="ns")
    assert len(matches) == 1
    assert call_count == 2
