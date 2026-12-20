"""Unit tests for external integration verification scripts (mocked, no real creds)."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import httpx

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_missing_credentials_return_pending() -> None:
    neon = _load("verify_neon", "verify_neon.py")
    pc = _load("verify_pinecone", "verify_pinecone.py")
    llm = _load("verify_llm", "verify_llm.py")

    assert neon.verify_neon("")["status"] == "PENDING"
    assert pc.verify_pinecone("", "")["status"] == "PENDING"
    assert llm.verify_llm("")["status"] == "PENDING"


def test_pinecone_dimension_mismatch_and_missing_index(monkeypatch) -> None:
    pc_mod = _load("verify_pinecone", "verify_pinecone.py")

    class _FakePC:
        def __init__(self, api_key: str) -> None:
            pass

        def list_indexes(self):
            return [{"name": "idx"}]

        def describe_index(self, _name: str):
            return {"dimension": 768, "metric": "cosine"}

        def Index(self, _name: str):  # noqa: N802
            class _Idx:
                def describe_index_stats(self):
                    return {"total_vector_count": 0}

            return _Idx()

    fake_pkg = types.ModuleType("pinecone")
    fake_pkg.Pinecone = _FakePC  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pinecone", fake_pkg)

    missing = pc_mod.verify_pinecone("fake-key", "nope")
    assert missing["status"] == "FAILED"
    assert "does not exist" in missing["message"]

    mismatch = pc_mod.verify_pinecone("fake-key", "idx", expected_dimension=384)
    assert mismatch["status"] == "FAILED"
    assert mismatch["detail_status"] == "DEGRADED"
    assert "fake-key" not in mismatch["message"]


def test_llm_auth_failure_and_success_via_mock_transport() -> None:
    llm_mod = _load("verify_llm", "verify_llm.py")

    bad_client = httpx.Client(
        transport=httpx.MockTransport(lambda _r: httpx.Response(401, json={"error": "bad token"}))
    )
    bad = llm_mod.verify_llm("super-secret-token", http_client=bad_client)
    assert bad["status"] == "FAILED"
    assert "super-secret-token" not in str(bad)

    ok_client = httpx.Client(
        transport=httpx.MockTransport(
            lambda _r: httpx.Response(
                200, json={"choices": [{"message": {"content": '{"ok": true}'}}]}
            )
        )
    )
    ok = llm_mod.verify_llm("token", http_client=ok_client)
    assert ok["status"] == "PASSED"
    assert ok["details"]["non_empty_response"] is True


def test_integration_report_renders_without_secrets() -> None:
    integ = _load("verify_integrations", "verify_integrations.py")
    base = {
        "Neon": {
            "component": "Neon",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "DATABASE_URL is not configured.",
        },
        "Pinecone": {
            "component": "Pinecone",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "PINECONE_API_KEY not configured.",
        },
        "Embeddings": {
            "component": "Embeddings",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "sentence-transformers not installed.",
        },
        "LLM": {
            "component": "LLM",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "HF_TOKEN not configured.",
        },
    }
    rows = integ.derive_composite_results(base)
    md = integ.render_report_markdown(rows)
    assert "| Neon | **PENDING** |" in md
    assert "| Combined pipeline | **PENDING** |" in md
