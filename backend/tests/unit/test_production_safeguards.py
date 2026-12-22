import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.auth import require_auth
from app.core.config import Settings
from app.core.deployment import validate_deployment
from app.core.metrics import observe, render_metrics
from app.core.traffic import ApiTrafficMiddleware


def production_settings(**overrides: object) -> Settings:
    values = {
        "app_env": "production",
        "clerk_auth_enabled": True,
        "clerk_jwks_url": "https://clerk.test/.well-known/jwks.json",
        "clerk_issuer": "https://clerk.test",
        "clerk_authorized_parties": "https://app.test",
        "cors_origins": "https://app.test",
        "database_url": "postgresql://readonly@db.test/festival?sslmode=require",
        "state_database_url": "postgresql://writer@db.test/saarthi?sslmode=require",
        "qdrant_url": "https://vectors.test",
        "qdrant_api_key": "qdrant-test-key",
        "qdrant_namespace": "ifest-production-v3",
        "gemini_api_key": "test-key",
        "rag_admin_api_key": "r" * 40,
        "alert_admin_api_key": "a" * 40,
        "metrics_token": "m" * 40,
    }
    return Settings(_env_file=None, **(values | overrides))


def test_deployment_rejects_unsafe_configuration() -> None:
    validate_deployment(production_settings())
    for override in (
        {"demo_mode": True},
        {"app_debug": True},
        {"cors_origins": "*"},
        {"clerk_auth_enabled": False},
        {"state_database_url": None},
        {"database_url": "postgresql://readonly@db.test/festival"},
        {"migration_database_url": "postgresql://migrator@db.test/state"},
        {"qdrant_url": "http://vectors.test"},
        {"qdrant_api_key": None},
        {"qdrant_namespace": "eventops-dev"},
        {"rag_admin_api_key": "short"},
        {"alert_admin_api_key": None},
        {"metrics_token": None},
        {"rag_chunk_overlap_tokens": 500, "rag_chunk_size_tokens": 500},
    ):
        with pytest.raises(RuntimeError, match="Unsafe deployment"):
            validate_deployment(production_settings(**override))


def test_worker_does_not_require_api_only_secrets() -> None:
    settings = production_settings(
        rag_admin_api_key=None,
        alert_admin_api_key=None,
        metrics_token=None,
    )
    validate_deployment(settings, role="worker")
    with pytest.raises(RuntimeError, match="RAG_ADMIN_API_KEY"):
        validate_deployment(settings)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY is required for Gemini embeddings"):
        validate_deployment(production_settings(gemini_api_key=None), role="worker")


def test_api_requires_answer_generation_credentials() -> None:
    settings = production_settings(gemini_api_key=None, hf_token=None)
    with pytest.raises(RuntimeError, match="answer generation"):
        validate_deployment(settings)
    validate_deployment(
        production_settings(
            embedding_provider="sentence_transformers",
            gemini_api_key=None,
            hf_token="hf-test-token",
        )
    )


def test_production_demo_bypass_is_rejected() -> None:
    with pytest.raises(HTTPException) as error:
        require_auth(production_settings(demo_mode=True), authorization=None)
    assert error.value.status_code == 503


def test_hosted_staging_requires_remote_services() -> None:
    validate_deployment(production_settings(app_env="staging", qdrant_namespace="ifest-stage-v3"))
    for override in (
        {"database_url": "postgresql://reader@postgres:5432/festival"},
        {"state_database_url": "postgresql://writer@postgres:5432/state"},
        {"qdrant_url": "http://qdrant:6333"},
        {"qdrant_api_key": None},
    ):
        with pytest.raises(RuntimeError, match="Unsafe deployment"):
            validate_deployment(production_settings(app_env="staging", **override))


def test_api_rate_limit_leaves_health_available() -> None:
    app = FastAPI()
    app.add_middleware(ApiTrafficMiddleware, requests_per_minute=1, max_concurrent=2)

    @app.get("/api/test")
    def api() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(app)
    assert client.get("/api/test").status_code == 200
    limited = client.get("/api/test")
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    assert client.get("/health").status_code == 200


def test_metrics_use_route_templates() -> None:
    observe("GET", "/api/items/{item_id}", 200, 0.25)
    text = render_metrics()
    assert 'route="/api/items/{item_id}"' in text
    assert "saarthi_http_request_seconds_sum" in text
