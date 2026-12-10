#!/usr/bin/env bash
# =============================================================================
# Health Companion - start the gunicorn service (no internet required)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PIDFILE="run/gunicorn.pid"
mkdir -p run logs

if [ -f "$SCRIPT_DIR/deployment/access_info.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/access_info.sh"
fi

if [ ! -x ".venv/bin/gunicorn" ]; then
    echo "[error] Virtual environment or gunicorn not found. Run: bash install.sh" >&2
    exit 1
fi

# Load environment variables (port, host, database, ...)
if [ -f .env ]; then
    set -a
    # shellcheck disable=SC1091
    . ./.env
    set +a
fi

APP_HOST="${APP_HOST:-0.0.0.0}"
APP_PORT="${APP_PORT:-8001}"
GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
GUNICORN_TIMEOUT="${GUNICORN_TIMEOUT:-120}"
GUNICORN_LOG_LEVEL="${GUNICORN_LOG_LEVEL:-info}"
ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin+123}"
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}"

print_info() {
    if declare -F print_access_info >/dev/null 2>&1; then
        print_access_info "$APP_PORT" "$ADMIN_USERNAME" "$ADMIN_PASSWORD"
    else
        echo "  URL: http://127.0.0.1:${APP_PORT}/"
        echo "  Admin user: ${ADMIN_USERNAME}"
        echo "  Admin password: ${ADMIN_PASSWORD}"
    fi
}

if [ -f "$PIDFILE" ]; then
    OLD_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
    if [ -n "${OLD_PID}" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "[ok] Health Companion is already running (PID $OLD_PID)."
        print_info
        exit 0
    fi
    rm -f "$PIDFILE"
fi

.venv/bin/gunicorn config.wsgi:application \
    --bind "${APP_HOST}:${APP_PORT}" \
    --workers "${GUNICORN_WORKERS}" \
    --timeout "${GUNICORN_TIMEOUT}" \
    --pid "$PIDFILE" \
    --daemon \
    --access-logfile logs/access.log \
    --error-logfile logs/error.log \
    --log-level "${GUNICORN_LOG_LEVEL}"

sleep 1
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "[ok] Health Companion started (PID $(cat "$PIDFILE"))."
    echo "     Error log: logs/error.log"
    print_info
else
    echo "[error] Startup failed; check logs/error.log." >&2
    exit 1
fi
