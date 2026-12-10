#!/usr/bin/env bash
# =============================================================================
# Health Companion - stop the gunicorn service
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PIDFILE="run/gunicorn.pid"

if [ ! -f "$PIDFILE" ]; then
    echo "[ok] PID file not found; the service is not running."
    exit 0
fi

PID="$(cat "$PIDFILE" 2>/dev/null || true)"
if [ -z "${PID}" ] || ! kill -0 "$PID" 2>/dev/null; then
    echo "[ok] The service is not running (stale PID file removed)."
    rm -f "$PIDFILE"
    exit 0
fi

echo "[info] Stopping the service (PID $PID) ..."
kill -TERM "$PID" 2>/dev/null || true
for _ in $(seq 1 20); do
    if ! kill -0 "$PID" 2>/dev/null; then
        break
    fi
    sleep 0.5
done
if kill -0 "$PID" 2>/dev/null; then
    echo "[warn] Graceful shutdown timed out; sending SIGKILL ..."
    kill -KILL "$PID" 2>/dev/null || true
fi
rm -f "$PIDFILE"
echo "[ok] Health Companion stopped."
