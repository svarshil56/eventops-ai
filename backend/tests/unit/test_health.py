"""Unit tests for the health check endpoint."""

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, app_name="SAARTHI")
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "SAARTHI"
    assert body["phase"] == "phase-0-foundation"
    assert "timestamp" in body
    assert "version" in body
    assert "environment" in body
