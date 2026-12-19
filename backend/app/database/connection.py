"""Read-only Neon PostgreSQL executor for predefined operational SQL queries."""

from __future__ import annotations

import logging
import re
from typing import Any, Protocol

from app.core.retry import retry_with_backoff

logger = logging.getLogger(__name__)

_FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|VACUUM|EXECUTE)\b",
    re.IGNORECASE,
)


class DatabaseError(Exception):
    """Raised on database configuration, safety, timeout, or connectivity failures."""


class ReadOnlyQueryExecutor(Protocol):
    """Protocol implemented by both live PostgreSQL executors and unit-test mocks."""

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | None = None,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]: ...


def assert_readonly_sql(sql: str) -> None:
    """Reject any SQL statement that is not a pure single SELECT / WITH query."""
    stripped = sql.strip().rstrip(";").strip()
    if not stripped:
        raise DatabaseError("SQL statement cannot be empty.")
    if ";" in stripped:
        raise DatabaseError("Multiple SQL statements are prohibited.")
    upper = stripped.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise DatabaseError("Only read-only SELECT/WITH queries are permitted.")
    if _FORBIDDEN_SQL_RE.search(stripped):
        raise DatabaseError("Forbidden mutation or DDL keyword detected in SQL.")


class NeonReadOnlyExecutor:
    """Executes allowlisted parameterized SQL strictly inside a READ ONLY transaction."""

    def __init__(
        self,
        *,
        database_url: str,
        statement_timeout_ms: int = 5000,
        retry_attempts: int = 2,
        retry_base_delay_seconds: float = 0.5,
    ) -> None:
        if not database_url:
            raise DatabaseError("DATABASE_URL is not configured.")
        self._database_url = database_url
        self._statement_timeout_ms = statement_timeout_ms
        self._retry_attempts = retry_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds

    def _run_once(
        self,
        sql: str,
        params: dict[str, Any] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        try:
            import psycopg
        except ImportError as exc:
            raise DatabaseError("psycopg is not installed.") from exc

        try:
            with psycopg.connect(self._database_url, autocommit=False) as conn:
                with conn.cursor() as cur:
                    cur.execute("SET TRANSACTION READ ONLY;")
                    cur.execute(
                        "SELECT set_config('statement_timeout', %s, true);",
                        (str(self._statement_timeout_ms),),
                    )
                    cur.execute(sql, params or {})
                    col_names = [desc[0] for desc in cur.description] if cur.description else []
                    rows = cur.fetchmany(limit)
                    result = [dict(zip(col_names, row, strict=True)) for row in rows]
                conn.rollback()
            return result
        except psycopg.errors.QueryCanceled as exc:
            raise TimeoutError("Database query exceeded statement timeout.") from exc
        except psycopg.OperationalError as exc:
            raise ConnectionError("Unable to connect to Neon PostgreSQL.") from exc
        except Exception as exc:
            logger.exception("Read-only SQL execution failed")
            raise DatabaseError("Database query failed.") from exc

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | None = None,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        assert_readonly_sql(sql)
        if limit <= 0:
            raise DatabaseError("Result limit must be positive.")
        try:
            return retry_with_backoff(
                lambda: self._run_once(sql, params, limit),
                max_attempts=self._retry_attempts,
                base_delay_seconds=self._retry_base_delay_seconds,
                operation_name="neon_readonly_query",
            )
        except (TimeoutError, ConnectionError) as exc:
            raise DatabaseError(str(exc)) from exc
