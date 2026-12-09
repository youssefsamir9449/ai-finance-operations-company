"""Development watchdog: keep the bundled PostgreSQL and the API alive.

``infrastructure/dev/start.sh`` starts this alongside the API. Every
``CHECK_INTERVAL`` seconds it opens a real connection to the database and asks
the API for ``/api/v1/health``:

* PostgreSQL down -> it is restarted through ``pgserver`` on ``ACOS_PGDATA``,
  and the API is restarted too, so its pooled connections reach a live server.
* API down -> any leftover process is replaced with a fresh uvicorn. The kill
  pattern is scoped to ``--port $ACOS_API_PORT``, so two stacks serving two
  ports never fight over each other's processes.

Flapping guards: a freshly started API gets ``API_GRACE_SECONDS`` before it is
judged again, and the API is never restarted twice within
``MIN_RESTART_INTERVAL``.

Reads the same environment ``start.sh`` exports (defaults match ``boot.py``):
``ACOS_PGDATA``, ``ACOS_API_PORT``, ``ACOS_API_HOST``, ``ACOS_DATABASE``,
``ACOS_OWNER_PASSWORD``, ``ACOS_APP_PASSWORD``. Logs to stdout.
"""
from __future__ import annotations

import http.client
import logging
import os
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]
BACKEND = REPO / "backend"

API_HOST = os.environ.get("ACOS_API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("ACOS_API_PORT", "8000"))
DATABASE = os.environ.get("ACOS_DATABASE", "acos")
PGDATA = pathlib.Path(os.environ.get("ACOS_PGDATA", str(REPO / ".pgdata")))
OWNER_PASSWORD = os.environ.get("ACOS_OWNER_PASSWORD", "acos_owner")
APP_PASSWORD = os.environ.get("ACOS_APP_PASSWORD", "acos_app")

CHECK_INTERVAL = 10
API_GRACE_SECONDS = 30
MIN_RESTART_INTERVAL = 30
HEARTBEAT_CYCLES = 30

# Port-scoped on purpose: an unqualified "uvicorn app.main:app" would kill every
# stack on the machine, including one this watchdog does not own.
KILL_PATTERN = f"uvicorn app.main:app --host 0.0.0.0 --port {API_PORT}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("watchdog")

_api_proc: subprocess.Popen | None = None
_api_started_at = 0.0
_last_api_restart = 0.0


def api_healthy() -> bool:
    """True when GET /api/v1/health answers 200. Direct TCP, no proxy."""
    try:
        conn = http.client.HTTPConnection(API_HOST, API_PORT, timeout=5)
        conn.request("GET", "/api/v1/health")
        resp = conn.getresponse()
        ok = resp.status == 200
        resp.read()
        conn.close()
        return ok
    except Exception:
        return False


def pg_alive() -> bool:
    """True when a real connection as the runtime role succeeds."""
    try:
        import psycopg2

        conn = psycopg2.connect(
            dbname=DATABASE,
            user="acos_app",
            password=APP_PASSWORD,
            host=str(PGDATA),
            connect_timeout=3,
        )
        conn.close()
        return True
    except Exception:
        return False


def start_postgres() -> None:
    import pgserver

    pgserver.get_server(PGDATA, cleanup_mode=None)
    log.info("postgres restarted (or attached) on %s", PGDATA)


def kill_leftover_api() -> None:
    subprocess.run(["pkill", "-f", KILL_PATTERN], capture_output=True, check=False)
    time.sleep(2)


def start_api() -> None:
    global _api_proc, _api_started_at, _last_api_restart

    env = os.environ.copy()
    env["DATABASE_URL"] = (
        f"postgresql+psycopg2://acos_app:{APP_PASSWORD}@/{DATABASE}?host={PGDATA}"
    )
    env["DATABASE_ADMIN_URL"] = (
        f"postgresql+psycopg2://acos_owner:{OWNER_PASSWORD}@/{DATABASE}?host={PGDATA}"
    )
    _api_proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "0.0.0.0", "--port", str(API_PORT),
        ],
        cwd=str(BACKEND),
        env=env,
        stdout=sys.stdout,
        stderr=sys.stderr,
        start_new_session=True,  # survive the process that started this watchdog
    )
    _api_started_at = time.time()
    _last_api_restart = time.time()
    log.info("API started, pid %s", _api_proc.pid)


def main() -> None:
    log.info(
        "watchdog started (pid %s), api=%s:%s pgdata=%s",
        os.getpid(), API_HOST, API_PORT, PGDATA,
    )
    cycle = 0
    while True:
        cycle += 1
        try:
            pg_restarted = False

            # PostgreSQL first: the API cannot be healthy without it.
            if not pg_alive():
                log.warning("postgres is down - restarting")
                start_postgres()
                time.sleep(3)
                if pg_alive():
                    log.info("postgres is back up")
                    pg_restarted = True
                else:
                    log.error("postgres did not come up; retrying next cycle")

            if not api_healthy():
                fresh = (
                    _api_proc is not None
                    and _api_proc.poll() is None
                    and time.time() - _api_started_at < API_GRACE_SECONDS
                )
                too_soon = time.time() - _last_api_restart < MIN_RESTART_INTERVAL
                if fresh:
                    pass  # still booting; give it time
                elif too_soon and not pg_restarted:
                    log.warning("API unhealthy but restart too recent; waiting")
                else:
                    log.warning(
                        "API unhealthy - restarting (postgres_restarted=%s)", pg_restarted
                    )
                    kill_leftover_api()
                    start_api()

            if cycle % HEARTBEAT_CYCLES == 0:
                log.info(
                    "heartbeat: api=%s pg=%s",
                    "ok" if api_healthy() else "down",
                    "ok" if pg_alive() else "down",
                )
        except Exception:
            log.exception("watchdog cycle failed")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
