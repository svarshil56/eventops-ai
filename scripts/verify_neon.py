"""Read-only Neon PostgreSQL verification script (EventOps AI).

Never prints DATABASE_URL, never mutates operational tables, and never fetches
participant personal information. Uses read-only transactions and timeouts.
"""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv


def verify_neon(database_url: str | None = None, *, timeout_seconds: int = 10) -> dict[str, Any]:
    """Check Neon authentication, PG version, and non-PII schema metadata."""
    url = (database_url if database_url is not None else os.getenv("DATABASE_URL", "")).strip()
    if not url:
        return {
            "component": "Neon",
            "status": "PENDING",
            "detail_status": "NOT_CONFIGURED",
            "message": "DATABASE_URL is not configured.",
        }

    try:
        import psycopg
    except ImportError:
        return {
            "component": "Neon",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": "psycopg package is not installed.",
        }

    try:
        with psycopg.connect(url, connect_timeout=timeout_seconds, autocommit=False) as conn:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY;")
                cur.execute("SELECT set_config('statement_timeout', '5000', true);")
                cur.execute("SELECT version();")
                version_row = cur.fetchone()
                cur.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' ORDER BY table_name;"
                )
                tables = [row[0] for row in cur.fetchall()]
            conn.rollback()
        return {
            "component": "Neon",
            "status": "PASSED",
            "detail_status": "OPERATIONAL",
            "message": "Connected read-only and inspected public schema metadata.",
            "details": {
                "postgres_version": str(version_row[0]).split(",")[0] if version_row else "unknown",
                "public_table_count": len(tables),
                "public_tables": tables,
            },
        }
    except Exception as exc:  # noqa: BLE001 — classify safely without leaking credentials
        err_name = type(exc).__name__
        category = (
            "authentication_failure"
            if "auth" in str(exc).lower() or "password" in str(exc).lower()
            else "connection_or_permission_failure"
        )
        return {
            "component": "Neon",
            "status": "FAILED",
            "detail_status": "FAILED",
            "message": f"Neon verification failed ({category}: {err_name}).",
        }


def main() -> int:
    load_dotenv()
    result = verify_neon()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in ("PASSED", "PENDING") else 1


if __name__ == "__main__":
    raise SystemExit(main())
