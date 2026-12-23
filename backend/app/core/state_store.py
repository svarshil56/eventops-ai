"""Shared PostgreSQL state for application-owned data only."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from app.core.config import Settings


class PostgresStateStore:
    def __init__(self, settings: Settings, scope: str) -> None:
        if not settings.state_database_url:
            raise RuntimeError("STATE_DATABASE_URL is required.")
        self._url = settings.state_database_url.get_secret_value()
        self.scope = scope

    def connect(self) -> psycopg.Connection:
        # Avoid startup `options="-c statement_timeout=..."` so Neon `-pooler` endpoints work.
        return psycopg.connect(self._url, connect_timeout=5)

    def get(self, key: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload FROM saarthi_state WHERE scope=%s AND key=%s", (self.scope, key)
            ).fetchone()
        return row[0] if row else None

    def items(self) -> dict[str, dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT key, payload FROM saarthi_state WHERE scope=%s ORDER BY key", (self.scope,)
            ).fetchall()
        return dict(rows)

    def put_many(self, values: dict[str, dict[str, Any]]) -> None:
        with self.connect() as conn, conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO saarthi_state(scope,key,payload) VALUES (%s,%s,%s) "
                "ON CONFLICT(scope,key) DO UPDATE SET payload=EXCLUDED.payload, updated_at=now()",
                [(self.scope, key, Jsonb(value)) for key, value in values.items()],
            )

    def delete(self, keys: list[str]) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM saarthi_state WHERE scope=%s AND key=ANY(%s)", (self.scope, keys)
            )

    def delete_document(self, document_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM saarthi_state WHERE scope=%s AND payload->>'document_id'=%s",
                (self.scope, document_id),
            )

    @contextmanager
    def try_lock(self, name: str) -> Iterator[bool]:
        """Hold a session lock without leaving a transaction open during work."""
        with self.connect() as conn:
            conn.autocommit = True
            row = conn.execute(
                "SELECT pg_try_advisory_lock(hashtextextended(%s, 0))", (name,)
            ).fetchone()
            yield bool(row and row[0])
