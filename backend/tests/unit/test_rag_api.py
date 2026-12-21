"""Unit tests for Phase 2 RAG API endpoints."""

from fastapi.testclient import TestClient

from app.core.auth import AuthenticatedUser, require_auth
from app.core.config import Settings, get_settings
from app.main import create_app


def test_rag_health_endpoint_reports_unconfigured_pinecone() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
    )
    client = TestClient(app)

    response = client.get("/api/rag/health")
    assert response.status_code == 200
    body = response.json()
    assert body["pinecone_configured"] is False
    assert body["pinecone_available"] is False
    assert body["namespace"] == "eventops-dev"


def test_rag_ingest_requires_admin_key_when_configured() -> None:
    app = create_app()
    app.dependency_overrides[require_auth] = lambda: AuthenticatedUser(
        user_id="test-admin", role="admin"
    )
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="production",
        rag_admin_api_key="top-secret-admin-key",
    )
    client = TestClient(app)

    response = client.post("/api/rag/ingest", json={"input_dir": "data/documents"})
    assert response.status_code == 403


def test_rag_search_returns_503_when_pinecone_unconfigured() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        pinecone_api_key=None,
        pinecone_index_name=None,
    )
    client = TestClient(app)

    response = client.post("/api/rag/search", json={"query": "What is the team size?"})
    assert response.status_code == 503
