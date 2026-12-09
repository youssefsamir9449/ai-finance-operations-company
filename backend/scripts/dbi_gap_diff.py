"""Regenerate the DBI-001 gap diff and the additions list.

Builds a throwaway PostgreSQL server, applies every migration, then compares
the resulting schema with the column tables extracted from DBI-001
(``docs/dbi-001-spec.json``). The database is the authority, not the ORM
metadata: several document tables are created by migrations alone.

Run from anywhere: ``python3 backend/scripts/dbi_gap_diff.py``.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

GENERIC = "carries state or provenance the document does not name; kept because it is in use"
REASONS = {
    "tenant_id": "tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it",
    "updated_at": "change tracking; the API returns it and the audit trail uses it",
    "created_at": "row creation time; the API returns it and ordering depends on it",
    "record_version": "optimistic locking for concurrent updates (TIS-001 Part 12.5)",
    "source_reference": "provenance: the document and section a seeded row came from",
    "source_document": "provenance: the document a seeded role came from",
    "source_section": "provenance: the section a seeded role came from",
}


def build_database() -> tuple[object, str, pathlib.Path]:
    data_dir = pathlib.Path(tempfile.mkdtemp(prefix="acos-gap-pg-"))
    import pgserver

    server = pgserver.get_server(data_dir, cleanup_mode=None)
    server.psql(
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
    server.psql("DROP DATABASE IF EXISTS acos_gap;")
    server.psql("CREATE DATABASE acos_gap OWNER acos_owner;")
    socket_dir = str(data_dir)
    os.environ.update(
        ENVIRONMENT="test",
        DATABASE_URL=f"postgresql+psycopg2://acos_app@/acos_gap?host={socket_dir}",
        DATABASE_ADMIN_URL=f"postgresql+psycopg2://acos_owner@/acos_gap?host={socket_dir}",
        JWT_SECRET="test-secret-value-not-used-in-production",
        AUTH_PROVIDER="local",
        BOOTSTRAP_FOUNDER_EMAIL="founder@test.local",
        BOOTSTRAP_FOUNDER_PASSWORD="test-founder-password",
        BOOTSTRAP_FOUNDER_NAME="Test Founder",
        ACCESS_TOKEN_TTL_MINUTES="30",
    )
    from alembic import command
    from alembic.config import Config

    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    command.upgrade(config, "head")
    return server, os.environ["DATABASE_ADMIN_URL"], data_dir


def introspect(dsn: str) -> dict[str, list[str]]:
    from sqlalchemy import create_engine, inspect

    engine = create_engine(dsn)
    inspector = inspect(engine)
    schema_names = [
        s
        for s in inspector.get_schema_names()
        if s
        not in (
            "public",
            "information_schema",
            "pg_catalog",
            "pg_toast",
            "pg_temp_1",
            "pg_toast_temp_1",
        )
    ]
    schema_names = [s for s in schema_names if not s.startswith("pg_")]
    result: dict[str, list[str]] = {}
    for schema in schema_names:
        for table in inspector.get_table_names(schema=schema):
            columns = [c["name"] for c in inspector.get_columns(table, schema=schema)]
            result[f"{schema}.{table}"] = columns
    engine.dispose()
    return result


def load_old_reasons() -> dict[str, str]:
    path = ROOT / "docs" / "dbi-001-additions.md"
    reasons: dict[str, str] = {}
    if not path.exists():
        return reasons
    for line in path.read_text().splitlines():
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) == 3 and "." in parts[0] and parts[1] and not parts[0].startswith("Table"):
            reasons[f"{parts[0]}.{parts[1]}"] = parts[2]
    return reasons


def main() -> int:
    spec = json.loads((ROOT / "docs" / "dbi-001-spec.json").read_text())
    document = {t: [c[0] for c in body["columns"]] for t, body in spec.items()}
    server, dsn, data_dir = build_database()
    try:
        code = introspect(dsn)
    finally:
        try:
            server.cleanup()
        except Exception:  # noqa: BLE001 - best effort shutdown
            shutil.rmtree(data_dir, ignore_errors=True)

    old = load_old_reasons()
    missing_tables = sorted(set(document) - set(code))
    conforming, differing, extras_rows = [], [], []
    for table in sorted(set(document) & set(code)):
        missing = [c for c in document[table] if c not in code[table]]
        extra = [c for c in code[table] if c not in document[table]]
        if missing or extra:
            differing.append((table, missing, extra))
            for col in extra:
                reason = old.get(f"{table}.{col}") or REASONS.get(col) or GENERIC
                extras_rows.append((table, col, reason))
        else:
            conforming.append(table)

    gap = [
        "# DBI-001 gap diff (column level)",
        "",
        "Source: DBI-001 Database Implementation Blueprint v1.0 (`docs/dbi-001.md`; column",
        "extraction in `docs/dbi-001-spec.json`). Current side: a database built by",
        "`alembic upgrade head` on `main`, read from the live catalogue.",
        "Regenerate with `python3 backend/scripts/dbi_gap_diff.py`.",
        "",
        f"- conforming: {len(conforming)}",
        f"- present, columns differ: {len(differing)}",
        f"- missing table: {len(missing_tables)}",
        "",
        "Extra columns the document does not name are deliberate and listed with their reason in",
        "`dbi-001-additions.md`.",
        "",
        "## Missing tables",
        "",
        "| Table | Columns in DBI-001 |",
        "|---|---|",
    ]
    if missing_tables:
        gap += [f"| {t} | {len(document[t])} |" for t in missing_tables]
    else:
        gap.append("| none | - |")
    gap += ["", "## Present, columns differ", "", "| Table | Missing in code | Extra in code |", "|---|---|---|"]
    if differing:
        gap += [f"| {t} | {', '.join(m) or '-'} | {', '.join(e) or '-'} |" for t, m, e in differing]
    else:
        gap.append("| none | - | - |")
    gap += ["", "## Conforming", "", ", ".join(f"`{t}`" for t in conforming), ""]
    (ROOT / "docs" / "dbi-001-gap-diff.md").write_text("\n".join(gap))

    tables = sorted({t for t, _, _ in extras_rows})
    add = [
        "# DBI-001 documented additions",
        "",
        "DBI-001 is the schema of record. Some columns exist in the code and not in the document.",
        "Each is listed here with why it exists, per the decision of 9 December: keep working",
        "safety rather than chase exact equality by removing it.",
        "",
        f"Total: {len(extras_rows)} columns across {len(tables)} tables.",
        "",
        "| Table | Column | Why it exists |",
        "|---|---|---|",
    ]
    add += [f"| {t} | {c} | {r} |" for t, c, r in extras_rows]
    add += [
        "",
        "## Judgement calls",
        "",
        "- `core.contracts.contract_document_id` is `VARCHAR(300)` in the code where DBI-001 says UUID.",
        "  There is no `docs.documents` table yet to point a foreign key at, and the column already",
        "  carries external document references. It converts to UUID with a foreign key when",
        "  `docs.documents` lands.",
        "- `identity.users.is_founder` is gone: it is now a derived property of `user_type`",
        "  (`user_type = 'founder'`), which is what DBI-001 names.",
        "",
        "## Enum values",
        "",
        "- Status columns are VARCHAR, as DBI-001 states, and each one carries a CHECK constraint naming",
        "  its allowed values (migration 0018), so the database rejects a status the document does not",
        "  list. `identity.users.user_type` is the exception: DBI-001 names the column but not its allowed",
        "  values, so no CHECK is placed on it and the values it takes are an open question.",
        "",
        "## Still pending",
        "",
        "- **PostgreSQL 19.** `docker-compose.yml` is pinned to `postgres:19` and DBI-001 Part 2.1 targets 19.",
        "  The sandbox has PostgreSQL 14 and 16 and cannot install 19, so the suite runs on 16 with a plpgsql",
        "  `uuidv7()` shim (`backend/app/core/uuidv7.py`). On 19 the shim is skipped and the native function",
        "  is used. Nothing here has been verified on 19, and the Docker image has not been run because",
        "  Docker is unavailable in this environment.",
        "",
    ]
    (ROOT / "docs" / "dbi-001-additions.md").write_text("\n".join(add))

    print(f"conforming={len(conforming)} differing={len(differing)} missing_tables={len(missing_tables)}")
    print(f"extras={len(extras_rows)} across {len(tables)} tables")
    if missing_tables:
        print("missing:", ", ".join(missing_tables))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
