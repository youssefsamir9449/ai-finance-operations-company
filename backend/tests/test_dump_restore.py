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
            digests = {
                f"{schema}.{table}": connection.execute(
                    text(
                        f'SELECT coalesce(md5(string_agg(t::text, \'|\' ORDER BY t::text)), \'empty\') '
                        f'FROM "{schema}"."{table}" t'
                    )
                ).scalar_one()
                for schema, table in tables
            }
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
        "digests": digests,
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
    # Same rows is not the same content: compare a digest of every row in every
    # table, so a restore that keeps the counts and loses the values fails here.
    differing_content = {
        table: source["digests"][table]
        for table in source["digests"]
        if source["digests"][table] != target["digests"][table]
    }
    assert differing_content == {}, f"content differs after restore: {sorted(differing_content)[:5]}"
    assert source["digests"], "no table digests were computed"

    assert target["agent_roles"] == source["agent_roles"]
    assert target["constraints"] == source["constraints"]
    assert target["policies"] == source["policies"]
    assert target["policies"] > 0
    assert target["functions"] == source["functions"]


def test_the_restored_database_still_enforces_row_level_security(tmp_path):
    """A restore that brings the data back but drops the policies is not a restore.

    The check runs as the runtime role with no tenant scope set: if the forced
    policy survived, that role sees no tenant rows at all.
    """
    dump_file = tmp_path / "acos-rls.dump"
    dumped = subprocess.run(
        # Privileges are kept here on purpose: a restore that drops the grants
    # leaves a database the runtime role cannot read at all. That is a finding
    # worth a test, not a flag to hide.
    [str(BIN / "pg_dump"), "-h", _SOCKET, "-U", "postgres", "-d", "acos_test",
         "--no-owner", "-f", str(dump_file)],
        capture_output=True, text=True,
    )
    assert dumped.returncode == 0, dumped.stderr

    restore_db = "acos_restore_rls"
    _SERVER.psql(f"DROP DATABASE IF EXISTS {restore_db};")
    _SERVER.psql(f"CREATE DATABASE {restore_db} OWNER acos_owner;")
    restored = subprocess.run(
        [str(BIN / "psql"), "-h", _SOCKET, "-U", "postgres", "-d", restore_db,
         "-v", "ON_ERROR_STOP=1", "-q", "-f", str(dump_file)],
        capture_output=True, text=True,
    )
    assert restored.returncode == 0, restored.stderr

    engine = create_engine(f"postgresql://acos_app@/{restore_db}?host={_SOCKET}")
    try:
        with engine.connect() as connection:
            # No app.tenant_id and no corporate scope: the policy must hide every row.
            visible = connection.execute(text("SELECT count(*) FROM core.clients")).scalar_one()
            assert visible == 0, "a restored database let the runtime role read tenant rows unscoped"
            policies = connection.execute(
                text("SELECT count(*) FROM pg_policies WHERE schemaname = 'core'")
            ).scalar_one()
            assert policies > 0
            granted = connection.execute(
                text("SELECT has_table_privilege('acos_app', 'core.clients', 'SELECT')")
            ).scalar_one()
            assert granted is True, "the restore dropped the runtime role's grants"
    finally:
        engine.dispose()
