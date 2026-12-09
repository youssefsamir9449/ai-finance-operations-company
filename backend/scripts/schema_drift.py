"""Compare the ORM metadata with the schema the migrations actually produce.

Phase 1 of BFB-001 asks whether the models and the migrations tell the same
story. They are two independent descriptions of one database: the migrations are
what a deployed system runs, the models are what the application believes. Drift
between them is silent until a query asks for a column that is not there, or
writes one that is, and then it fails in production rather than here.

This builds a database from the migrations, imports every model, and reports:

* tables the models declare that the migrations never create (hard),
* tables the migrations create that no model knows about (hard: nothing can
  read or write them through the ORM),
* columns in one and not the other (hard),
* nullability disagreements (hard: the database will reject a write the model
  allows, or accept one the model treats as impossible),
* index and unique-constraint differences (reported, judged per case: a unique
  constraint enforced only in the database is a real guarantee, and one enforced
  only in the model is not enforced at all).

Exit status is 1 when anything hard is found, so it can be a check rather than a
report someone has to read.
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

API_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(API_ROOT))

_DATA_DIR = pathlib.Path(tempfile.mkdtemp(prefix="acos-drift-pg-"))
_SOCKET = str(_DATA_DIR)

import pgserver  # noqa: E402

_SERVER = pgserver.get_server(_DATA_DIR, cleanup_mode=None)


def _psql(sql: str) -> None:
    _SERVER.psql(sql)


_psql(
    """
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='acos_owner') THEN
            CREATE ROLE acos_owner LOGIN PASSWORD 'acos_owner';
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='acos_app') THEN
            CREATE ROLE acos_app LOGIN PASSWORD 'acos_app'
                NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
        END IF;
    END $$;
    """
)
_psql("DROP DATABASE IF EXISTS acos_drift;")
_psql("CREATE DATABASE acos_drift OWNER acos_owner;")

os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=f"postgresql+psycopg2://acos_app@/acos_drift?host={_SOCKET}",
    DATABASE_ADMIN_URL=f"postgresql+psycopg2://acos_owner@/acos_drift?host={_SOCKET}",
    JWT_SECRET="drift-check-secret-not-used-anywhere",
    AUTH_PROVIDER="local",
    DOCUMENT_STORAGE_PATH=tempfile.mkdtemp(prefix="acos-drift-docs-"),
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect  # noqa: E402

from app.core.database import Base  # noqa: E402
import app.shared.models  # noqa: E402,F401  (registers every table)


def main() -> int:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(os.environ["DATABASE_ADMIN_URL"])
    inspector = inspect(engine)

    live: dict[tuple[str, str], dict] = {}
    for schema in inspector.get_schema_names():
        if schema in {"information_schema", "pg_catalog", "pg_toast"} or schema.startswith("pg_"):
            continue
        for table in inspector.get_table_names(schema=schema):
            live[(schema, table)] = {
                "columns": {c["name"]: c for c in inspector.get_columns(table, schema=schema)},
                "indexes": {i["name"]: i for i in inspector.get_indexes(table, schema=schema)},
                "uniques": {
                    u["name"]: u for u in inspector.get_unique_constraints(table, schema=schema)
                },
            }

    modelled: dict[tuple[str, str], dict] = {}
    for table in Base.metadata.sorted_tables:
        modelled[(table.schema, table.name)] = {
            "columns": {c.name: c for c in table.columns},
            "indexes": {i.name: i for i in table.indexes},
            "uniques": {u.name: u for u in table.constraints if u.__class__.__name__ == "UniqueConstraint"},
        }

    hard: list[str] = []
    soft: list[str] = []

    def key(schema: str | None, table: str) -> tuple[str, str]:
        # A model without a schema lives in the search path's first schema, which
        # is public here; the database always names it.
        return (schema or "public", table)

    live = {key(s, t): v for (s, t), v in live.items()}
    modelled = {key(s, t): v for (s, t), v in modelled.items()}
    live.pop(("public", "alembic_version"), None)  # alembic's own bookkeeping

    for entry in sorted(set(modelled) - set(live)):
        hard.append(f"table {entry[0]}.{entry[1]}: declared by the models, never created by a migration")
    for entry in sorted(set(live) - set(modelled)):
        hard.append(f"table {entry[0]}.{entry[1]}: created by a migration, no model declares it")

    def by_columns(items) -> dict[frozenset, str]:
        grouped: dict[frozenset, str] = {}
        for name, columns in items:
            grouped.setdefault(frozenset(columns), name)
        return grouped

    for entry in sorted(set(modelled) & set(live)):
        name = f"{entry[0]}.{entry[1]}"
        m_cols, l_cols = modelled[entry]["columns"], live[entry]["columns"]
        for column in sorted(set(m_cols) - set(l_cols)):
            hard.append(f"{name}.{column}: in the model, missing from the database")
        for column in sorted(set(l_cols) - set(m_cols)):
            hard.append(f"{name}.{column}: in the database, missing from the model")
        for column in sorted(set(m_cols) & set(l_cols)):
            if bool(m_cols[column].nullable) != bool(l_cols[column]["nullable"]):
                hard.append(
                    f"{name}.{column}: model says nullable={m_cols[column].nullable}, "
                    f"database says nullable={l_cols[column]['nullable']}"
                )

        # Indexes and unique constraints are compared by the columns they cover,
        # not by name: the same guarantee under two names is the same guarantee,
        # and a name that matches while the columns differ is not.
        primary_key = frozenset(l_cols) & frozenset(
            c.name for c in Base.metadata.tables.get(f"{entry[0]}.{entry[1]}", None).primary_key
        ) if f"{entry[0]}.{entry[1]}" in Base.metadata.tables else frozenset()

        m_idx = by_columns(
            (i, [c.name for c in i.columns]) for i in modelled[entry]["indexes"].values()
        )
        l_idx = by_columns(
            (i["name"], i["column_names"]) for i in live[entry]["indexes"].values()
            if not i.get("duplicates_constraint")
        )
        for columns, index in sorted(m_idx.items(), key=lambda kv: sorted(kv[0])):
            if columns in l_idx or columns == primary_key:
                continue
            soft.append(
                f"{name}: model declares an index on {sorted(columns)} ({index}) that the "
                "database does not have, so the query it was meant to speed up is not indexed"
            )
        for columns, index in sorted(l_idx.items(), key=lambda kv: sorted(kv[0])):
            if columns in m_idx or columns == primary_key:
                continue
            soft.append(f"{name}: index {index} on {sorted(columns)} in the database only")

        l_pk = frozenset(
            inspector.get_pk_constraint(entry[1], schema=entry[0])["constrained_columns"]
        )
        m_uq = by_columns(
            (u.name or ",".join(sorted(c.name for c in u.columns)), [c.name for c in u.columns])
            for u in modelled[entry]["uniques"].values()
        )
        # A unique index enforces exactly what a unique constraint does; the
        # catalogue keys are enforced by indexes because a nullable column cannot
        # carry a table constraint that treats several NULLs as distinct.
        l_uq = by_columns(
            [(u["name"], u["column_names"]) for u in live[entry]["uniques"].values()]
            + [
                (i["name"], i["column_names"])
                for i in live[entry]["indexes"].values()
                if i.get("unique")
            ]
        )
        # A unique constraint on a narrower set already enforces uniqueness on
        # every wider set containing it, and so does a primary key over the same
        # columns. Both count as the guarantee the model is claiming.
        enforced = list(l_uq) + ([frozenset(l_pk)] if l_pk else [])
        for columns, constraint in sorted(m_uq.items(), key=lambda kv: sorted(kv[0])):
            if any(candidate <= columns for candidate in enforced):
                continue
            hard.append(
                f"{name}: unique on {sorted(columns)} ({constraint}) is declared by the model but "
                "not enforced by the database, so a duplicate passes"
            )
        for columns, constraint in sorted(l_uq.items(), key=lambda kv: sorted(kv[0])):
            if columns not in m_uq:
                soft.append(f"{name}: unique {constraint} on {sorted(columns)} in the database only")

    print(f"tables modelled: {len(modelled)}, tables in the migrated database: {len(live)}")
    print(f"hard findings: {len(hard)}")
    for entry in hard:
        print(f"  HARD  {entry}")
    print(f"soft findings: {len(soft)}")
    for entry in soft:
        print(f"  soft  {entry}")
    print("verdict:", "DRIFT" if hard else "models and migrations agree on tables, columns and nullability")
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())
