from pathlib import Path

from app.production_preflight import check


def test_preflight_accepts_config_and_rejects_unsafe_values(monkeypatch) -> None:
    values = {
        "SAARTHI_ENV_FILE": ".env.production",
        "APP_ENV": "production",
        "APP_DEBUG": "false",
        "DEMO_MODE": "false",
        "SITE_URL": "https://app.test",
        "NEXT_PUBLIC_API_URL": "https://api.test",
        "NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY": "pk_live_testvalue",
        "CLERK_SECRET_KEY": "sk_live_testvalue",
        "CLERK_AUTH_ENABLED": "true",
        "CLERK_JWKS_URL": "https://clerk.test/.well-known/jwks.json",
        "CLERK_ISSUER": "https://clerk.test",
        "CLERK_AUTHORIZED_PARTIES": "https://app.test",
        "CORS_ORIGINS": "https://app.test",
        "DATABASE_URL": "postgresql://reader:secret@db.test/festival?sslmode=require",
        "STATE_DATABASE_URL": "postgresql://writer:secret@db.test/state?sslmode=require",
        "VECTOR_STORE_PROVIDER": "qdrant",
        "QDRANT_URL": "https://vectors.test",
        "QDRANT_API_KEY": "secret-key",
        "QDRANT_COLLECTION_NAME": "festival-v3",
        "QDRANT_NAMESPACE": "festival-production-v3",
        "EMBEDDING_PROVIDER": "gemini",
        "EMBEDDING_MODEL_NAME": "gemini-embedding-001",
        "EMBEDDING_DIMENSION": "3072",
        "GEMINI_API_KEY": "secret-key",
        "RAG_ADMIN_API_KEY": "r" * 40,
        "ALERT_ADMIN_API_KEY": "a" * 40,
        "METRICS_TOKEN": "x" * 32,
    }
    monkeypatch.setattr("app.production_preflight.dotenv_values", lambda *a, **kw: values)
    path = Path(__file__)
    assert check(path) == []
    values["NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY"] = "pk_test_secret"
    values["STATE_DATABASE_URL"] = "postgresql://writer:secret@localhost/state"
    values["QDRANT_NAMESPACE"] = "staging-index"
    errors = check(path)
    assert errors
    assert all("secret" not in error for error in errors)
