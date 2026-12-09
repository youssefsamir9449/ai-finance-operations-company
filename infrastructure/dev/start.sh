#!/usr/bin/env bash
# The local stack without Docker: PostgreSQL + the API + the watchdog.
#
#   pip install -r backend/requirements-dev.txt   # pgserver rides along as a dev dep
#   cp backend/.env.example backend/.env          # fill in the identity values
#   infrastructure/dev/start.sh                   # ACOS_API_PORT=3000 to change the port
#
# Safe to re-run: boot.py is idempotent, a previous API process on the same
# port is replaced, and the watchdog is never started twice. The kill patterns
# are port-scoped, so a second stack on another port is left alone.
set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
BACKEND="$REPO/backend"
PY="$BACKEND/.venv/bin/python"
[ -x "$PY" ] || PY=$(command -v python3)

export ACOS_PGDATA="${ACOS_PGDATA:-$REPO/.pgdata}"
export ACOS_DATABASE="${ACOS_DATABASE:-acos}"
ACOS_API_PORT="${ACOS_API_PORT:-8000}"
SERVER_LOG="$REPO/dev-server.log"
WATCH_LOG="$REPO/dev-watchdog.log"
KILL_PATTERN="uvicorn app.main:app --host 0.0.0.0 --port $ACOS_API_PORT"

# 1. Database up + migrations + seed (idempotent).
"$PY" "$REPO/infrastructure/dev/boot.py"

# 2. Replace a previous API process on this port, if any.
if pkill -f "$KILL_PATTERN" 2>/dev/null; then
  sleep 2
fi

# 3. Serve. The connection URLs are exported so the app cannot drift from the
#    database boot.py just prepared, whatever backend/.env says.
cd "$BACKEND"
export DATABASE_URL="postgresql+psycopg2://acos_app:${ACOS_APP_PASSWORD:-acos_app}@/$ACOS_DATABASE?host=$ACOS_PGDATA"
export DATABASE_ADMIN_URL="postgresql+psycopg2://acos_owner:${ACOS_OWNER_PASSWORD:-acos_owner}@/$ACOS_DATABASE?host=$ACOS_PGDATA"
setsid nohup "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port "$ACOS_API_PORT" >> "$SERVER_LOG" 2>&1 < /dev/null &

sleep 5
if curl -sf "http://127.0.0.1:$ACOS_API_PORT/api/v1/health" > /dev/null; then
  echo "[start] API is up on :$ACOS_API_PORT"
  echo "[start] Dashboard: http://127.0.0.1:$ACOS_API_PORT/app"
  echo "[start] Swagger docs: http://127.0.0.1:$ACOS_API_PORT/docs"
else
  echo "[start] API did not answer yet; last log lines:"
  tail -n 30 "$SERVER_LOG"
  exit 1
fi

# 4. Watchdog: restarts the API or PostgreSQL when either falls over.
if pgrep -f "infrastructure/dev/watchdog.py" > /dev/null; then
  echo "[start] watchdog already running (pid $(pgrep -f "infrastructure/dev/watchdog.py" | head -1))"
else
  setsid nohup "$PY" "$REPO/infrastructure/dev/watchdog.py" >> "$WATCH_LOG" 2>&1 < /dev/null &
  sleep 1
  echo "[start] watchdog started (pid $(pgrep -f "infrastructure/dev/watchdog.py" | head -1))"
fi
