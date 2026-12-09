"""What the models promise, the migrated database must actually enforce.

Phase 1 of BFB-001 found the two descriptions of this database had drifted. The
dangerous direction is the one that fails at runtime: a model declaring a table,
column or unique constraint the database does not have, so a query asks for
something that is not there or a duplicate passes that the model calls
impossible. That direction is empty now and this test keeps it empty.

``scripts/schema_drift.py`` reports the full picture, including the direction
that is still open: columns the migrations create that no model maps. Those do
not fail a request; they are an inventory to work through.
"""
from __future__ import annotations

from sqlalchemy import inspect

from app.core.database import Base, get_admin_engine
import app.shared.models  # noqa: F401  (registers every table)


def _inspector():
    return inspect(get_admin_engine())


def _key(schema: str | None, table: str) -> tuple[str, str]:
    return (schema or "public", table)


def test_every_modelled_table_exists_in_the_migrated_database():
    inspector = _inspector()
    missing = []
    for table in Base.metadata.sorted_tables:
        if not inspector.has_table(table.name, schema=table.schema):
            missing.append(f"{table.schema}.{table.name}")
    assert missing == [], missing


def test_every_modelled_column_exists_in_the_migrated_database():
    inspector = _inspector()
    missing = []
    for table in Base.metadata.sorted_tables:
        live = {c["name"] for c in inspector.get_columns(table.name, schema=table.schema)}
        for column in table.columns:
            if column.name not in live:
                missing.append(f"{table.schema}.{table.name}.{column.name}")
    assert missing == [], missing


def test_every_unique_constraint_a_model_declares_is_enforced():
    """A uniqueness claim only the application believes is not a guarantee."""
    inspector = _inspector()
    unenforced = []
    for table in Base.metadata.sorted_tables:
        declared = [
            frozenset(c.name for c in constraint.columns)
            for constraint in table.constraints
            if constraint.__class__.__name__ == "UniqueConstraint"
        ]
        if not declared:
            continue
        enforced = [
            frozenset(entry["column_names"])
            for entry in inspector.get_unique_constraints(table.name, schema=table.schema)
        ]
        enforced += [
            frozenset(entry["column_names"])
            for entry in inspector.get_indexes(table.name, schema=table.schema)
            if entry.get("unique")
        ]
        primary_key = frozenset(
            inspector.get_pk_constraint(table.name, schema=table.schema)["constrained_columns"]
        )
        if primary_key:
            enforced.append(primary_key)
        for columns in declared:
            # A unique constraint on a narrower set, or a primary key over the
            # same columns, enforces uniqueness on this wider set too.
            if not any(candidate <= columns for candidate in enforced):
                unenforced.append(f"{table.schema}.{table.name}: {sorted(columns)}")
    assert unenforced == [], unenforced


def test_no_nullability_disagreement_remains():
    """A model that permits what the database refuses is a 500 where 422 belongs."""
    inspector = _inspector()
    disagreements = []
    for table in Base.metadata.sorted_tables:
        live = {
            c["name"]: c["nullable"]
            for c in inspector.get_columns(table.name, schema=table.schema)
        }
        for column in table.columns:
            if column.name in live and bool(column.nullable) != bool(live[column.name]):
                disagreements.append(
                    f"{table.schema}.{table.name}.{column.name}: model nullable={column.nullable}, "
                    f"database nullable={live[column.name]}"
                )
    assert disagreements == [], disagreements
