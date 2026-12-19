"""Unit tests for the read-only schema inspector (mock metadata fixtures only)."""

import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "database" / "inspect_schema.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("inspect_schema", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_and_render_schema_snapshot_from_fixture() -> None:
    mod = _load_module()
    tables = [
        {"table_schema": "public", "table_name": "sample_events", "table_type": "BASE TABLE"},
        {
            "table_schema": "public",
            "table_name": "sample_registrations",
            "table_type": "BASE TABLE",
        },
    ]
    columns = [
        {
            "table_schema": "public",
            "table_name": "sample_events",
            "column_name": "id",
            "ordinal_position": 1,
            "data_type": "uuid",
            "is_nullable": "NO",
            "column_default": None,
        },
        {
            "table_schema": "public",
            "table_name": "sample_registrations",
            "column_name": "event_id",
            "ordinal_position": 1,
            "data_type": "uuid",
            "is_nullable": "NO",
            "column_default": None,
        },
    ]
    constraints = [
        {
            "table_schema": "public",
            "table_name": "sample_events",
            "constraint_name": "pk_sample_events",
            "constraint_type": "PRIMARY KEY",
            "column_name": "id",
            "foreign_table_schema": None,
            "foreign_table_name": None,
            "foreign_column_name": None,
        },
        {
            "table_schema": "public",
            "table_name": "sample_registrations",
            "constraint_name": "fk_event",
            "constraint_type": "FOREIGN KEY",
            "column_name": "event_id",
            "foreign_table_schema": "public",
            "foreign_table_name": "sample_events",
            "foreign_column_name": "id",
        },
    ]
    indexes = [
        {
            "table_schema": "public",
            "table_name": "sample_events",
            "index_name": "pk_sample_events",
            "index_definition": "CREATE UNIQUE INDEX pk_sample_events ON public.sample_events (id)",
        }
    ]

    snapshot = mod.build_schema_snapshot(tables, columns, constraints, indexes)
    assert snapshot["table_count"] == 2

    reg_table = next(t for t in snapshot["tables"] if t["name"] == "sample_registrations")
    assert len(reg_table["foreign_keys"]) == 1
    assert reg_table["foreign_keys"][0]["references_table"] == "public.sample_events"

    markdown = mod.render_schema_markdown(snapshot)
    assert "`public.sample_events`" in markdown
    assert "`event_id` -> `public.sample_events.id`" in markdown
    assert "Total tables/views discovered: **2**" in markdown
