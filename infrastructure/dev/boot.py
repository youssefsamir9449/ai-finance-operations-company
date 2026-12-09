"""Start a real PostgreSQL, create the roles and database, migrate and seed.

The no-Docker local stack (see ``backend/README.md``). The test suite already
brings its own server through the ``pgserver`` dev dependency; this uses the
same wheel to run PostgreSQL 16 on a unix socket inside the repository, so a
laptop needs neither Docker, nor a system PostgreSQL, nor root.

In order:

  1. start (or attach to) the server on the socket in ``ACOS_PGDATA``
     (default ``<repo>/.pgdata``);
  2. create the ``acos_owner`` and ``acos_app`` roles if they are missing
     (passwords: ``ACOS_OWNER_PASSWORD`` / ``ACOS_APP_PASSWORD``; the
     development defaults are the role names, and the migration role keeps
     ``NOSUPERUSER NOBYPASSRLS`` off the runtime role, as ACOS-001 Part 7.3
     requires);
  3. create the ``acos`` database if it is missing;
  4. run ``alembic upgrade head`` as the owner role;
  5. seed the foundation (``python -m app.shared.seed.bootstrap``).

The two connection URLs are exported to the migration and seed subprocesses, so
they match the server this script just started whatever ``backend/.env`` says;
``start.sh`` exports the same values to the API process for the same reason.

Run it with the virtualenv that has ``requirements-dev.txt`` installed:

    python infrastructure/dev/boot.py

Every step is idempotent: an existing server, roles, database and seed are all
reused, so a re-run on every start is safe.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
BACKEND = REPO / "backend"

OWNER_PASSWORD = os.environ.get("ACOS_OWNER_PASSWORD", "acos_owner")
APP_PASSWORD = os.environ.get("ACOS_APP_PASSWORD", "acos_app")
DATABASE = os.environ.get("ACOS_DATABASE", "acos")
PGDATA = pathlib.Path(os.environ.get("ACOS_PGDATA", str(REPO / ".pgdata")))


def main() -> int:
    PGDATA.mkdir(parents=True, exist_ok=True)

    import pgserver
    import psycopg2

    pgserver.get_server(PGDATA, cleanup_mode=None)
    socket = str(PGDATA)

    admin = psycopg2.connect(f"postgresql://postgres@/postgres?host={socket}")
    admin.autocommit = True
    cursor = admin.cursor()

    def scalar(sql: str, params: tuple = ()) -> object | None:
        cursor.execute(sql, params)
        row = cursor.fetchone()
        return row[0] if row else None

    if scalar("SELECT 1 FROM pg_roles WHERE rolname='acos_owner'") is None:
        cursor.execute("CREATE ROLE acos_owner LOGIN PASSWORD %s", (OWNER_PASSWORD,))
        print("[boot] role acos_owner created")
    if scalar("SELECT 1 FROM pg_roles WHERE rolname='acos_app'") is None:
        cursor.execute(
            "CREATE ROLE acos_app LOGIN PASSWORD %s "
            "NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE",
            (APP_PASSWORD,),
        )
        print("[boot] role acos_app created")

    if scalar("SELECT 1 FROM pg_database WHERE datname=%s", (DATABASE,)) is None:
        cursor.execute(f'CREATE DATABASE "{DATABASE}" OWNER acos_owner')
        print(f"[boot] database {DATABASE} created")
    admin.close()

    env = os.environ.copy()
    env["DATABASE_URL"] = (
        f"postgresql+psycopg2://acos_app:{APP_PASSWORD}@/{DATABASE}?host={socket}"
    )
    env["DATABASE_ADMIN_URL"] = (
        f"postgresql+psycopg2://acos_owner:{OWNER_PASSWORD}@/{DATABASE}?host={socket}"
    )

    for name, command in (
        ("migrations", [sys.executable, "-m", "alembic", "upgrade", "head"]),
        ("seed", [sys.executable, "-m", "app.shared.seed.bootstrap"]),
    ):
        print(f"[boot] running {name} ...")
        result = subprocess.run(command, cwd=str(BACKEND), env=env)
        if result.returncode != 0:
            print(f"[boot] {name} failed with exit code {result.returncode}")
            return result.returncode
        print(f"[boot] {name} applied")

    print("[boot] database ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
