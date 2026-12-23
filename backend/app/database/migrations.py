"""Guarded, versioned, advisory-locked PostgreSQL migrations for SAARTHI application state.

Strictly separates:
- `DATABASE_URL` (existing festival database — NEVER migrated, explicitly rejected)
- `STATE_DATABASE_URL` (application-owned database using `saarthi_runtime`)
- `MIGRATION_DATABASE_URL` (same host/port/db as state DB, separate `saarthi_migrator` role)

Safe for Render Free (no SSH/Shell/one-off jobs): run before `uvicorn` binds traffic.
Never logs connection strings, usernames, passwords, or query parameters.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import psycopg

from app.core.config import Settings

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"
MIGRATION_LOCK_KEY = "saarthi_schema_migrations"


class MigrationError(RuntimeError):
    """Raised when migration validation, locking, checksum verification, or execution fails."""


@dataclass(frozen=True)
class MigrationFile:
    """Single versioned SQL migration file discovered from disk."""

    version: str
    path: Path
    sql: str
    checksum: str


@dataclass(frozen=True)
class MigrationSummary:
    """Outcome returned after a successful migration run."""

    database: str
    applied: tuple[str, ...]
    skipped: tuple[str, ...]


def _normalize_target(url: str, label: str) -> tuple[str, int, str, str]:
    """Extract (hostname, port, database_name, username) without exposing credentials."""
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise MigrationError(f"{label} is not a valid PostgreSQL URL.") from exc

    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
        raise MigrationError(f"{label} must be a valid PostgreSQL URL.")

    hostname = parsed.hostname.lower()
    port = parsed.port or 5432
    database = unquote(parsed.path.lstrip("/")).strip()
    username = unquote(parsed.username or "").strip()
    if not database:
        raise MigrationError(f"{label} must specify a database name.")
    return hostname, port, database, username


def _same_database_target(
    first: tuple[str, int, str, str],
    second: tuple[str, int, str, str],
) -> bool:
    return first[0] == second[0] and first[1] == second[1] and first[2] == second[2]


def validate_migration_target(settings: Settings, confirm_state_db: str) -> tuple[str, str]:
    """Validate target isolation and role separation. Returns (migration_url, confirmed_db)."""
    confirmed = confirm_state_db.strip()
    if not confirmed:
        raise MigrationError("A non-empty --confirm-state-db database name is required.")
    if not settings.state_database_url:
        raise MigrationError("STATE_DATABASE_URL is missing.")
    if not settings.migration_database_url:
        raise MigrationError("MIGRATION_DATABASE_URL is missing.")

    migration_url = settings.migration_database_url.get_secret_value()
    state_url = settings.state_database_url.get_secret_value()

    migration_target = _normalize_target(migration_url, "MIGRATION_DATABASE_URL")
    state_target = _normalize_target(state_url, "STATE_DATABASE_URL")

    # Explicitly reject the read-only festival database as a migration target.
    if settings.database_url and settings.database_url.get_secret_value():
        festival_target = _normalize_target(
            settings.database_url.get_secret_value(), "DATABASE_URL"
        )
        if _same_database_target(migration_target, festival_target) or _same_database_target(
            state_target, festival_target
        ):
            raise MigrationError(
                "Refusing to run migrations against the read-only festival DATABASE_URL."
            )

    if not _same_database_target(migration_target, state_target):
        raise MigrationError("Migration target does not match STATE_DATABASE_URL.")

    if migration_target[2] != confirmed or state_target[2] != confirmed:
        raise MigrationError("Migration target does not match --confirm-state-db.")

    if not migration_target[3] or migration_target[3] == state_target[3]:
        raise MigrationError("MIGRATION_DATABASE_URL must use a separate migration role.")

    return migration_url, confirmed


def discover_migrations(migrations_dir: Path | None = None) -> list[MigrationFile]:
    """Load and checksum all `*.sql` migration files in deterministic ascending order."""
    directory = migrations_dir or MIGRATIONS_DIR
    if not directory.is_dir():
        raise MigrationError("Migrations directory does not exist.")

    files = sorted(directory.glob("*.sql"), key=lambda p: p.name)
    if not files:
        raise MigrationError("No SQL migration files found.")

    migrations: list[MigrationFile] = []
    for path in files:
        sql = path.read_text(encoding="utf-8")
        if not sql.strip():
            raise MigrationError(f"Migration file '{path.name}' is empty.")
        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        migrations.append(MigrationFile(version=path.name, path=path, sql=sql, checksum=checksum))
    return migrations


def _ensure_tracking_table(conn: Any) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS saarthi_schema_migrations (
            version text PRIMARY KEY,
            checksum text NOT NULL,
            applied_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def _acquire_lock(conn: Any, *, timeout_seconds: int = 15) -> bool:
    row = conn.execute(
        "SELECT pg_try_advisory_lock(hashtextextended(%s, 0))",
        (MIGRATION_LOCK_KEY,),
    ).fetchone()
    if row and row[0]:
        return True
    # Wait briefly via blocking advisory lock bounded by lock_timeout.
    conn.execute(f"SET LOCAL lock_timeout = '{int(timeout_seconds)}s'")
    conn.execute(
        "SELECT pg_advisory_lock(hashtextextended(%s, 0))",
        (MIGRATION_LOCK_KEY,),
    )
    return True


def _release_lock(conn: Any) -> None:
    try:
        conn.execute(
            "SELECT pg_advisory_unlock(hashtextextended(%s, 0))",
            (MIGRATION_LOCK_KEY,),
        )
    except Exception:  # noqa: BLE001 — connection teardown also releases session locks
        logger.debug("Advisory lock release skipped during connection close.")


def run_migrations(
    settings: Settings,
    confirm_state_db: str,
    *,
    migrations_dir: Path | None = None,
    connect_fn: Callable[..., Any] | None = None,
    connect_timeout: int = 10,
) -> MigrationSummary:
    """Apply all pending versioned migrations to the confirmed state database under a lock."""
    migration_url, confirmed_db = validate_migration_target(settings, confirm_state_db)
    migrations = discover_migrations(migrations_dir)
    connector = connect_fn or psycopg.connect

    applied: list[str] = []
    skipped: list[str] = []

    with connector(migration_url, connect_timeout=connect_timeout) as conn:
        _acquire_lock(conn)
        try:
            _ensure_tracking_table(conn)
            existing_rows = conn.execute(
                "SELECT version, checksum FROM saarthi_schema_migrations"
            ).fetchall()
            existing = {str(row[0]): str(row[1]) for row in existing_rows}

            for migration in migrations:
                recorded_checksum = existing.get(migration.version)
                if recorded_checksum is not None:
                    if recorded_checksum != migration.checksum:
                        raise MigrationError(
                            f"Checksum mismatch for already-applied migration "
                            f"'{migration.version}'."
                        )
                    skipped.append(migration.version)
                    continue

                conn.execute(migration.sql)
                conn.execute(
                    "INSERT INTO saarthi_schema_migrations (version, checksum) VALUES (%s, %s)",
                    (migration.version, migration.checksum),
                )
                applied.append(migration.version)
                logger.info("Applied migration version=%s", migration.version)
        finally:
            _release_lock(conn)

    return MigrationSummary(
        database=confirmed_db,
        applied=tuple(applied),
        skipped=tuple(skipped),
    )
