"""Dump a populated database and restore it into a fresh one.

The blueprint's acceptance bar is that the database survives a dump and restore
with its rows, its 81 seeded agent roles, its constraints and its row level
security policies intact. This runs the real ``pg_dump``/``psql`` pair from the
bundled server against the database the rest of the suite built and seeded.

Both sides are read as the server superuser: every tenant table has row level
security forced on, so an ordinary role would see an empty dump and the row
counts would prove nothing.
"""
from __future__ import annotations

import pathlib
import subprocess

import pgserver
from sqlalchemy import create_engine, text

from tests.conftest import _SERVER, _SOCKET

BIN = pathlib.Path(pgserver.__file__).parent / "pginstall" / "bin"
RESTORE_DB = "acos_restore"
EXCLUDED_SCHEMAS = ("pg_catalog", "information_schema")


def _state(dsn: str) -> dict:
    engine = create_engine(dsn)
    try:
        with engine.connect() as connection:
            tables = connection.execute(
                text(
                    """
                    SELECT table_schema, table_name
                      FROM information_schema.tables
                     WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
                       AND table_schema NOT LIKE 'pg_%'
                       AND table_type = 'BASE TABLE'
                     ORDER BY 1, 2
                    """
                )
            ).all()
            counts = {
                f"{schema}.{table}": connection.execute(
                    text(f'SELECT count(*) FROM "{schema}"."{table}"')
                ).scalar_one()
                for schema, table in tables
            }
            constraints = connection.execute(
                text(
                    """
                    SELECT count(*)
                      FROM pg_constraint c
                      JOIN pg_class t ON t.oid = c.conrelid
                      JOIN pg_namespace n ON n.oid = t.relnamespace
                     WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
                       AND n.nspname NOT LIKE 'pg_%'
                       AND c.contype IN ('c', 'f', 'u', 'p')
                    """
                )
            ).scalar_one()
            policies = connection.execute(
                text("SELECT count(*) FROM pg_policies")
            ).scalar_one()
            agent_roles = connection.execute(
                text("SELECT count(*) FROM core.agent_roles")
            ).scalar_one()
            functions = connection.execute(
                text(
                    """
                    SELECT count(*)
                      FROM pg_proc p
                      JOIN pg_namespace n ON n.oid = p.pronamespace
                     WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
                       AND n.nspname NOT LIKE 'pg_%'
                    """
                )
            ).scalar_one()
    finally:
        engine.dispose()
    return {
        "counts": counts,
        "constraints": constraints,
        "policies": policies,
        "agent_roles": agent_roles,
        "functions": functions,
    }


def test_dump_and_restore_preserves_rows_constraints_and_policies(tmp_path):
    source = _state(f"postgresql://postgres@/acos_test?host={_SOCKET}")
    # 81 seeded roles; other tests in the suite register a few more.
    assert source["agent_roles"] >= 81, "the seeded agent role registry is the acceptance anchor"

    dump_file = tmp_path / "acos.dump"
    dumped = subprocess.run(
        [
            str(BIN / "pg_dump"),
            "-h",
            _SOCKET,
            "-U",
            "postgres",
            "-d",
            "acos_test",
            "--no-owner",
            "--no-privileges",
            "-f",
            str(dump_file),
        ],
        capture_output=True,
        text=True,
    )
    assert dumped.returncode == 0, dumped.stderr
    assert dump_file.stat().st_size > 0

    _SERVER.psql(f"DROP DATABASE IF EXISTS {RESTORE_DB};")
    _SERVER.psql(f"CREATE DATABASE {RESTORE_DB} OWNER acos_owner;")

    restored = subprocess.run(
        [
            str(BIN / "psql"),
            "-h",
            _SOCKET,
            "-U",
            "postgres",
            "-d",
            RESTORE_DB,
            "-v",
            "ON_ERROR_STOP=1",
            "-q",
            "-f",
            str(dump_file),
        ],
        capture_output=True,
        text=True,
    )
    assert restored.returncode == 0, restored.stderr

    target = _state(f"postgresql://postgres@/{RESTORE_DB}?host={_SOCKET}")
    assert set(target["counts"]) == set(source["counts"])
    differing = {
        table: (source["counts"][table], target["counts"][table])
        for table in source["counts"]
        if source["counts"][table] != target["counts"][table]
    }
    assert differing == {}
    assert target["agent_roles"] == source["agent_roles"]
    assert target["constraints"] == source["constraints"]
    assert target["policies"] == source["policies"]
    assert target["policies"] > 0
    assert target["functions"] == source["functions"]
