"""DBI-001 conformance, asserted against the migrated database itself.

The gap diff in ``docs/`` is generated from the same catalogue, but a document
is not a test: these assertions fail the suite if the schema drifts from
DBI-001.
"""
from __future__ import annotations

import json
import pathlib

import pytest
from sqlalchemy import text

SPEC = pathlib.Path(__file__).resolve().parents[2] / "docs" / "dbi-001-spec.json"


@pytest.fixture(scope="module")
def spec() -> dict:
    return json.loads(SPEC.read_text())


def _catalogue(session) -> dict[str, list[str]]:
    rows = session.execute(
        text(
            """
            SELECT table_schema, table_name, column_name
              FROM information_schema.columns
             WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
               AND table_schema NOT LIKE 'pg_%'
             ORDER BY table_schema, table_name, ordinal_position
            """
        )
    ).all()
    result: dict[str, list[str]] = {}
    for schema, table, column in rows:
        result.setdefault(f"{schema}.{table}", []).append(column)
    return result


def test_every_documented_table_and_column_exists(db, spec):
    catalogue = _catalogue(db)
    missing_tables = sorted(set(spec) - set(catalogue))
    assert missing_tables == [], f"tables DBI-001 names but the database lacks: {missing_tables}"
    missing_columns = {
        table: [c for c in (col[0] for col in spec[table]["columns"]) if c not in catalogue[table]]
        for table in spec
    }
    missing_columns = {t: cols for t, cols in missing_columns.items() if cols}
    assert missing_columns == {}, f"columns DBI-001 names but the database lacks: {missing_columns}"


def test_no_native_enum_types(db):
    """DBI-001 states VARCHAR with the allowed values in the text, not enum types."""
    count = db.execute(text("SELECT count(*) FROM pg_type WHERE typtype = 'e'")).scalar_one()
    assert count == 0


def test_status_columns_are_varchar_with_allowed_values(db):
    expected = {
        "ops.tasks": "status",
        "ops.workflow_runs": "status",
        "ops.workflow_steps": "status",
        "ops.approval_requests": "status",
        "core.agent_roles": "role_status",
        "core.clients": "status",
    }
    for table, column in expected.items():
        schema, name = table.split(".")
        row = db.execute(
            text(
                """
                SELECT data_type, character_maximum_length
                  FROM information_schema.columns
                 WHERE table_schema = :schema AND table_name = :table AND column_name = :column
                """
            ),
            {"schema": schema, "table": name, "column": column},
        ).one()
        assert row.data_type == "character varying", f"{table}.{column} is {row.data_type}"
        checks = db.execute(
            text(
                """
                SELECT pg_get_constraintdef(c.oid)
                  FROM pg_constraint c
                  JOIN pg_class t ON t.oid = c.conrelid
                  JOIN pg_namespace n ON n.oid = t.relnamespace
                 WHERE n.nspname = :schema AND t.relname = :table AND c.contype = 'c'
                """
            ),
            {"schema": schema, "table": name},
        ).scalars().all()
        assert any(column in definition for definition in checks), (
            f"{table}.{column} has no CHECK naming its allowed values: {checks}"
        )
