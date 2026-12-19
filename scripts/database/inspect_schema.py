"""Read-only PostgreSQL schema inspector for Neon (EventOps AI Phase 1).

Connects using DATABASE_URL from the environment / .env file, sets the session
to READ ONLY, queries only information_schema and pg_catalog metadata (never
table rows or participant PII), and writes structured JSON and/or Markdown.

Usage:
    python scripts/database/inspect_schema.py --out-json data/processed/schema.json
    python scripts/database/inspect_schema.py --out-md docs/DATABASE_SCHEMA_RAW.md
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

TABLES_SQL = """
SELECT table_schema, table_name, table_type
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name;
"""

COLUMNS_SQL = """
SELECT table_schema, table_name, column_name, ordinal_position,
       data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name, ordinal_position;
"""

CONSTRAINTS_SQL = """
SELECT tc.table_schema, tc.table_name, tc.constraint_name, tc.constraint_type,
       kcu.column_name,
       ccu.table_schema AS foreign_table_schema,
       ccu.table_name AS foreign_table_name,
       ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
LEFT JOIN information_schema.key_column_usage AS kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
 AND tc.table_name = kcu.table_name
LEFT JOIN information_schema.constraint_column_usage AS ccu
  ON tc.constraint_type = 'FOREIGN KEY'
 AND tc.constraint_name = ccu.constraint_name
 AND tc.table_schema = ccu.table_schema
WHERE tc.table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY tc.table_schema, tc.table_name, tc.constraint_type, tc.constraint_name;
"""

INDEXES_SQL = """
SELECT schemaname AS table_schema, tablename AS table_name,
       indexname AS index_name, indexdef AS index_definition
FROM pg_indexes
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY schemaname, tablename, indexname;
"""


def build_schema_snapshot(
    tables: list[dict[str, Any]],
    columns: list[dict[str, Any]],
    constraints: list[dict[str, Any]],
    indexes: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble normalized schema metadata grouped by table."""
    grouped: dict[str, dict[str, Any]] = {}
    for row in tables:
        key = f"{row['table_schema']}.{row['table_name']}"
        grouped[key] = {
            "schema": row["table_schema"],
            "name": row["table_name"],
            "type": row["table_type"],
            "columns": [],
            "primary_keys": [],
            "foreign_keys": [],
            "constraints": [],
            "indexes": [],
        }

    for col in columns:
        key = f"{col['table_schema']}.{col['table_name']}"
        if key in grouped:
            grouped[key]["columns"].append(
                {
                    "name": col["column_name"],
                    "data_type": col["data_type"],
                    "is_nullable": col["is_nullable"] == "YES",
                    "default": col["column_default"],
                }
            )

    for c in constraints:
        key = f"{c['table_schema']}.{c['table_name']}"
        if key not in grouped:
            continue
        if c["constraint_type"] == "PRIMARY KEY" and c["column_name"]:
            if c["column_name"] not in grouped[key]["primary_keys"]:
                grouped[key]["primary_keys"].append(c["column_name"])
        elif c["constraint_type"] == "FOREIGN KEY" and c["column_name"]:
            grouped[key]["foreign_keys"].append(
                {
                    "constraint_name": c["constraint_name"],
                    "column": c["column_name"],
                    "references_table": (
                        f"{c['foreign_table_schema']}.{c['foreign_table_name']}"
                    ),
                    "references_column": c["foreign_column_name"],
                }
            )
        grouped[key]["constraints"].append(
            {
                "name": c["constraint_name"],
                "type": c["constraint_type"],
                "column": c["column_name"],
            }
        )

    for idx in indexes:
        key = f"{idx['table_schema']}.{idx['table_name']}"
        if key in grouped:
            grouped[key]["indexes"].append(
                {
                    "name": idx["index_name"],
                    "definition": idx["index_definition"],
                }
            )

    return {"table_count": len(grouped), "tables": list(grouped.values())}


def render_schema_markdown(snapshot: dict[str, Any]) -> str:
    """Render a schema snapshot dictionary into readable Markdown."""
    lines: list[str] = [
        "# Inspected Database Schema Snapshot",
        "",
        f"Total tables/views discovered: **{snapshot['table_count']}**",
        "",
    ]
    for table in snapshot["tables"]:
        lines.append(f"## `{table['schema']}.{table['name']}` ({table['type']})")
        lines.append("")
        if table["primary_keys"]:
            pk_list = ", ".join(f"`{pk}`" for pk in table["primary_keys"])
            lines.append(f"- **Primary Key:** {pk_list}")
        if table["foreign_keys"]:
            lines.append("- **Foreign Keys:**")
            for fk in table["foreign_keys"]:
                lines.append(
                    f"  - `{fk['column']}` -> `{fk['references_table']}.{fk['references_column']}`"
                    f" (`{fk['constraint_name']}`)"
                )
        lines.append("")
        lines.append("| Column | Type | Nullable | Default |")
        lines.append("|---|---|---|---|")
        for col in table["columns"]:
            nullable = "YES" if col["is_nullable"] else "NO"
            default = f"`{col['default']}`" if col["default"] is not None else "—"
            lines.append(f"| `{col['name']}` | `{col['data_type']}` | {nullable} | {default} |")
        if table["indexes"]:
            lines.append("")
            lines.append("**Indexes:**")
            for idx in table["indexes"]:
                lines.append(f"- `{idx['name']}`: `{idx['definition']}`")
        lines.append("")
    return "\n".join(lines)


def _fetch_dicts(cursor: Any, sql: str) -> list[dict[str, Any]]:
    cursor.execute(sql)
    col_names = [desc[0] for desc in cursor.description]
    return [dict(zip(col_names, row, strict=True)) for row in cursor.fetchall()]


def inspect_live_database(database_url: str) -> dict[str, Any]:
    """Connect to PostgreSQL in read-only mode and capture schema metadata."""
    import psycopg

    with psycopg.connect(database_url, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY;")
            tables = _fetch_dicts(cur, TABLES_SQL)
            columns = _fetch_dicts(cur, COLUMNS_SQL)
            constraints = _fetch_dicts(cur, CONSTRAINTS_SQL)
            indexes = _fetch_dicts(cur, INDEXES_SQL)
        conn.rollback()

    return build_schema_snapshot(tables, columns, constraints, indexes)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect Neon PostgreSQL schema (read-only).")
    parser.add_argument("--out-json", type=Path, help="Output path for schema JSON snapshot.")
    parser.add_argument("--out-md", type=Path, help="Output path for rendered Markdown report.")
    args = parser.parse_args()

    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print(
            "DATABASE_URL is not configured. Add read-only Neon credentials to your local .env "
            "file and re-run this script. No connection was attempted.",
            file=sys.stderr,
        )
        return 2

    snapshot = inspect_live_database(database_url)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(f"Wrote schema JSON to {args.out_json}")
    if args.out_md:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(render_schema_markdown(snapshot), encoding="utf-8")
        print(f"Wrote schema Markdown to {args.out_md}")
    if not args.out_json and not args.out_md:
        print(render_schema_markdown(snapshot))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
