"""Explicit, guarded database migration and indexing commands for Render."""

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psycopg

from app.core.config import get_settings
from app.core.deployment import validate_deployment
from app.core.state_store import PostgresStateStore
from app.rag.service import build_ingestion_pipeline, build_qdrant_store

SOURCE = Path("/etc/secrets/IFEST_2026_RAG_KNOWLEDGE_BASE.md")
MIGRATION = Path("/app/migrations/001_application_state.sql")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate").add_argument("--confirm-state-db", required=True)
    commands.add_parser("index").add_argument("--confirm-namespace", required=True)
    args = parser.parse_args()
    if os.environ.get("RENDER") != "true":
        raise SystemExit("This command only runs on Render.")
    settings = get_settings()
    if settings.app_env not in {"staging", "production"}:
        raise SystemExit("A hosted deployment configuration is required.")
    validate_deployment(settings)
    if not settings.state_database_url:
        raise SystemExit("State database configuration is missing.")
    try:
        if args.command == "migrate":
            if not settings.migration_database_url:
                raise SystemExit("Migration database configuration is missing.")
            url = settings.migration_database_url.get_secret_value()
            migration_target = urlsplit(url)
            state_target = urlsplit(settings.state_database_url.get_secret_value())
            migration_database = unquote(migration_target.path.lstrip("/"))
            state_database = unquote(state_target.path.lstrip("/"))
            if (
                migration_database != args.confirm_state_db
                or state_database != args.confirm_state_db
                or migration_target.hostname != state_target.hostname
                or migration_target.port != state_target.port
            ):
                raise SystemExit("Migration target does not match the confirmed state database.")
            if not migration_target.username or unquote(migration_target.username) == unquote(
                state_target.username or ""
            ):
                raise SystemExit("MIGRATION_DATABASE_URL must use a separate migration role.")
            with psycopg.connect(url, connect_timeout=10) as conn:
                conn.execute(MIGRATION.read_text(encoding="utf-8"))
            print("Application-state migration completed.")
        else:
            if args.confirm_namespace != settings.qdrant_namespace:
                raise SystemExit("Qdrant namespace does not match confirmation.")
            if not SOURCE.is_file():
                raise SystemExit("The approved knowledge file is missing from Render Secret Files.")
            lock = PostgresStateStore(settings, f"ingestion:{settings.active_vector_namespace}")
            with lock.try_lock(lock.scope) as acquired:
                if not acquired:
                    raise SystemExit("An ingestion operation is already running.")
                build_qdrant_store(settings, settings.embedding_dimension).ensure_collection(
                    settings.embedding_dimension
                )
                report = build_ingestion_pipeline(settings).ingest_file(SOURCE)
            if report.documents_failed or not (report.chunks_generated or report.documents_skipped):
                raise SystemExit("Indexing failed or generated no chunks. Review service logs.")
            print(f"Index complete. New chunks: {report.chunks_generated}; "
                  f"unchanged documents: {report.documents_skipped}.")
    except Exception as exc:  # noqa: BLE001 — avoid printing connection strings
        print(f"Operation failed: {type(exc).__name__}.", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
