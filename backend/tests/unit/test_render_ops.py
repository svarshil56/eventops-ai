import sys
from pathlib import Path

import pytest

from app import render_ops
from app.core.config import Settings


def _production_settings(**overrides: object) -> Settings:
    values = {
        "app_env": "production",
        "clerk_auth_enabled": True,
        "clerk_jwks_url": "https://clerk.test/.well-known/jwks.json",
        "clerk_issuer": "https://clerk.test",
        "clerk_authorized_parties": "https://app.test",
        "cors_origins": "https://app.test",
        "database_url": "postgresql://reader@festival.test/festival?sslmode=require",
        "state_database_url": "postgresql://app@state.test/saarthi?sslmode=require",
        "migration_database_url": "postgresql://migrator@state.test/saarthi?sslmode=require",
        "qdrant_url": "https://vectors.test",
        "qdrant_api_key": "qdrant-test-key",
        "qdrant_namespace": "ifest-production-v3",
        "gemini_api_key": "gemini-test-key",
        "rag_admin_api_key": "r" * 40,
        "alert_admin_api_key": "a" * 40,
        "metrics_token": "m" * 40,
    }
    return Settings(_env_file=None, **(values | overrides))


def test_render_migration_uses_the_migration_role_url(monkeypatch) -> None:
    settings = _production_settings()
    monkeypatch.setattr(render_ops, "get_settings", lambda: settings)
    migration_path = (
        Path(__file__).resolve().parents[2] / "migrations" / "001_application_state.sql"
    )
    monkeypatch.setattr(
        render_ops, "MIGRATION", migration_path
    )
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi"],
    )
    calls: dict[str, str] = {}

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def execute(self, statement: str) -> None:
            calls["statement"] = statement

    def connect(url: str, *, connect_timeout: int) -> Connection:
        calls["url"] = url
        calls["timeout"] = str(connect_timeout)
        return Connection()

    monkeypatch.setattr(render_ops.psycopg, "connect", connect)
    render_ops.main()

    assert calls["url"] == settings.migration_database_url.get_secret_value()
    assert calls["url"] != settings.state_database_url.get_secret_value()
    assert "CREATE TABLE IF NOT EXISTS saarthi_state" in calls["statement"]


def test_render_migration_requires_a_migration_role_url(monkeypatch) -> None:
    monkeypatch.setattr(render_ops, "get_settings", lambda: _production_settings(
        migration_database_url=None
    ))
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi"],
    )
    with pytest.raises(SystemExit, match="Migration database configuration is missing"):
        render_ops.main()


def test_render_migration_rejects_runtime_role_url(monkeypatch) -> None:
    settings = _production_settings(
        migration_database_url="postgresql://app@state.test/saarthi?sslmode=require"
    )
    monkeypatch.setattr(render_ops, "get_settings", lambda: settings)
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi"],
    )
    with pytest.raises(SystemExit, match="separate migration role"):
        render_ops.main()
