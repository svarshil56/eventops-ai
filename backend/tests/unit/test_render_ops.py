import sys
from pathlib import Path
from typing import Any

import pytest

from app import render_ops
from app.core.config import Settings
from app.database.migrations import MigrationError, run_migrations


def _production_settings(**overrides: object) -> Settings:
    values = {
        "app_env": "production",
        "clerk_auth_enabled": True,
        "clerk_jwks_url": "https://clerk.test/.well-known/jwks.json",
        "clerk_issuer": "https://clerk.test",
        "clerk_authorized_parties": "https://app.test",
        "cors_origins": "https://app.test",
        "database_url": "postgresql://reader@festival.test/festival?sslmode=require",
        "state_database_url": "postgresql://saarthi_runtime@state.test/saarthi_staging?sslmode=require",
        "migration_database_url": "postgresql://saarthi_migrator@state.test/saarthi_staging?sslmode=require",
        "qdrant_url": "https://vectors.test",
        "qdrant_api_key": "qdrant-test-key",
        "qdrant_namespace": "ifest-production-v3",
        "gemini_api_key": "gemini-test-key",
        "rag_admin_api_key": "r" * 40,
        "alert_admin_api_key": "a" * 40,
        "metrics_token": "m" * 40,
    }
    return Settings(_env_file=None, **(values | overrides))


class _FakeResult:
    def __init__(self, one: Any = None, all_rows: list[tuple[Any, ...]] | None = None) -> None:
        self._one = one
        self._all = all_rows or []

    def fetchone(self) -> Any:
        return self._one

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._all)


class _FakeMigrationConn:
    """In-memory mock connection simulating advisory locks and saarthi_schema_migrations."""

    def __init__(
        self,
        *,
        applied_rows: dict[str, str] | None = None,
        lock_available: bool = True,
        fail_on_ddl: bool = False,
    ) -> None:
        self.applied_rows: dict[str, str] = applied_rows if applied_rows is not None else {}
        self.lock_available = lock_available
        self.fail_on_ddl = fail_on_ddl
        self.statements: list[str] = []
        self.unlocked = False
        self.blocking_lock_used = False

    def __enter__(self) -> "_FakeMigrationConn":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(self, sql: str, params: tuple[Any, ...] | None = None) -> _FakeResult:
        self.statements.append(sql)
        if "pg_try_advisory_lock" in sql:
            return _FakeResult(one=(self.lock_available,))
        if "pg_advisory_lock(" in sql:
            self.blocking_lock_used = True
            return _FakeResult(one=(None,))
        if "pg_advisory_unlock" in sql:
            self.unlocked = True
            return _FakeResult(one=(True,))
        if "SELECT version, checksum FROM saarthi_schema_migrations" in sql:
            return _FakeResult(all_rows=list(self.applied_rows.items()))
        if "INSERT INTO saarthi_schema_migrations" in sql and params:
            self.applied_rows[str(params[0])] = str(params[1])
            return _FakeResult()
        if "CREATE TABLE IF NOT EXISTS saarthi_state" in sql and self.fail_on_ddl:
            raise RuntimeError("simulated DDL error")
        return _FakeResult()


def test_render_migration_uses_the_migration_role_url(monkeypatch) -> None:
    settings = _production_settings()
    monkeypatch.setattr(render_ops, "get_settings", lambda: settings)
    migration_path = (
        Path(__file__).resolve().parents[2] / "migrations" / "001_application_state.sql"
    )
    monkeypatch.setattr(render_ops, "MIGRATION", migration_path)
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi_staging"],
    )
    calls: dict[str, Any] = {}
    conn = _FakeMigrationConn()

    def connect(url: str, *, connect_timeout: int) -> _FakeMigrationConn:
        calls["url"] = url
        calls["timeout"] = connect_timeout
        return conn

    monkeypatch.setattr(render_ops.psycopg, "connect", connect)
    render_ops.main()

    assert calls["url"] == settings.migration_database_url.get_secret_value()
    assert calls["url"] != settings.state_database_url.get_secret_value()
    assert any("CREATE TABLE IF NOT EXISTS saarthi_state" in s for s in conn.statements)
    assert conn.unlocked is True
    assert "001_application_state.sql" in conn.applied_rows


def test_render_migration_requires_render_unless_allow_local(monkeypatch) -> None:
    monkeypatch.setattr(render_ops.os, "environ", {})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi_staging"],
    )
    with pytest.raises(SystemExit, match="This command only runs on Render"):
        render_ops.main()

    settings = _production_settings()
    monkeypatch.setattr(render_ops, "get_settings", lambda: settings)
    conn = _FakeMigrationConn()
    monkeypatch.setattr(render_ops.psycopg, "connect", lambda *a, **k: conn)
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi_staging", "--allow-local"],
    )
    render_ops.main()
    assert conn.unlocked is True


def test_render_migration_requires_a_migration_role_url(monkeypatch) -> None:
    monkeypatch.setattr(
        render_ops,
        "get_settings",
        lambda: _production_settings(migration_database_url=None),
    )
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi_staging"],
    )
    with pytest.raises(SystemExit):
        render_ops.main()


def test_render_migration_rejects_runtime_role_url(monkeypatch) -> None:
    settings = _production_settings(
        migration_database_url=(
            "postgresql://saarthi_runtime@state.test/saarthi_staging?sslmode=require"
        )
    )
    monkeypatch.setattr(render_ops, "get_settings", lambda: settings)
    monkeypatch.setattr(render_ops.os, "environ", {"RENDER": "true"})
    monkeypatch.setattr(
        sys,
        "argv",
        ["render_ops", "migrate", "--confirm-state-db", "saarthi_staging"],
    )
    with pytest.raises(SystemExit):
        render_ops.main()


def test_migration_rejects_festival_database_as_target() -> None:
    bad_settings = _production_settings(
        state_database_url="postgresql://saarthi_runtime@festival.test/festival?sslmode=require",
        migration_database_url=(
            "postgresql://saarthi_migrator@festival.test/festival?sslmode=require"
        ),
    )
    with pytest.raises(MigrationError, match="festival DATABASE_URL"):
        run_migrations(bad_settings, "festival", connect_fn=lambda *a, **k: _FakeMigrationConn())


def test_migration_idempotent_repeat_and_checksum_drift(tmp_path: Path) -> None:
    (tmp_path / "001_first.sql").write_text("CREATE TABLE t1 (id int);", encoding="utf-8")
    (tmp_path / "002_second.sql").write_text("CREATE TABLE t2 (id int);", encoding="utf-8")
    settings = _production_settings()
    shared_applied: dict[str, str] = {}

    first = run_migrations(
        settings,
        "saarthi_staging",
        migrations_dir=tmp_path,
        connect_fn=lambda *a, **k: _FakeMigrationConn(applied_rows=shared_applied),
    )
    assert first.applied == ("001_first.sql", "002_second.sql")
    assert first.skipped == ()

    second = run_migrations(
        settings,
        "saarthi_staging",
        migrations_dir=tmp_path,
        connect_fn=lambda *a, **k: _FakeMigrationConn(applied_rows=shared_applied),
    )
    assert second.applied == ()
    assert second.skipped == ("001_first.sql", "002_second.sql")

    # Tampering with an already-applied migration must fail loudly.
    (tmp_path / "001_first.sql").write_text("DROP TABLE t1;", encoding="utf-8")
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        run_migrations(
            settings,
            "saarthi_staging",
            migrations_dir=tmp_path,
            connect_fn=lambda *a, **k: _FakeMigrationConn(applied_rows=shared_applied),
        )


def test_migration_waits_for_advisory_lock_and_releases_on_failure() -> None:
    settings = _production_settings()
    conn = _FakeMigrationConn(lock_available=False, fail_on_ddl=True)
    with pytest.raises(RuntimeError, match="simulated DDL error"):
        run_migrations(settings, "saarthi_staging", connect_fn=lambda *a, **k: conn)
    assert conn.blocking_lock_used is True
    assert conn.unlocked is True
