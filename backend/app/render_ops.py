"""Explicit, guarded database migration and indexing commands for Render and CI."""

import argparse
import os
import sys
from pathlib import Path

import psycopg

from app.core.config import get_settings
from app.core.deployment import validate_deployment
from app.core.state_store import PostgresStateStore
from app.database.migrations import MIGRATIONS_DIR, MigrationError, run_migrations
from app.rag.service import build_ingestion_pipeline, build_qdrant_store

SOURCE = Path("/etc/secrets/IFEST_2026_RAG_KNOWLEDGE_BASE.md")
MIGRATION = MIGRATIONS_DIR / "001_application_state.sql"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    migrate_cmd = commands.add_parser("migrate")
    migrate_cmd.add_argument("--confirm-state-db", required=True)
    migrate_cmd.add_argument(
        "--allow-local",
        action="store_true",
        help="Explicitly allow running guarded migrations outside Render (e.g. from local CLI).",
    )
    commands.add_parser("index").add_argument("--confirm-namespace", required=True)
    args = parser.parse_args()

    on_render = os.environ.get("RENDER") == "true"
    if args.command == "migrate":
        if not on_render and not args.allow_local:
            raise SystemExit(
                "This command only runs on Render. Pass --allow-local to execute explicitly "
                "from a local machine with MIGRATION_DATABASE_URL configured."
            )
    elif not on_render:
        raise SystemExit("This command only runs on Render.")

    settings = get_settings()
    if settings.app_env not in {"staging", "production"}:
        raise SystemExit("A hosted deployment configuration is required.")
    validate_deployment(settings)
    if not settings.state_database_url:
        raise SystemExit("State database configuration is missing.")
    try:
        if args.command == "migrate":
            migrations_dir = MIGRATION.parent if MIGRATION != (
                MIGRATIONS_DIR / "001_application_state.sql"
            ) else MIGRATIONS_DIR
            summary = run_migrations(
                settings,
                args.confirm_state_db,
                migrations_dir=migrations_dir,
                connect_fn=psycopg.connect,
            )
            print(
                f"Application-state migration completed for '{summary.database}'. "
                f"Applied: {len(summary.applied)}; skipped: {len(summary.skipped)}."
            )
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
            print(
                f"Index complete. New chunks: {report.chunks_generated}; "
                f"unchanged documents: {report.documents_skipped}."
            )
    except MigrationError as exc:
        print(f"Migration failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as exc:  # noqa: BLE001 — avoid printing connection strings
        print(f"Operation failed: {type(exc).__name__}.", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
