#!/usr/bin/env bash
# =============================================================================
# Health Companion - start the gunicorn service (no internet required)
#
# The biorhythm charts and comparison data (including the dashboard biorhythm
# card layout and labels) are bundled/served locally, so the full app (including
# /biorhythm/ and /data.json) runs without any CDN.
# A loopback APP_HOST in .env is normalized to 0.0.0.0 before gunicorn starts.
#
# The script verifies that:
#   * no stale gunicorn instance still owns APP_PORT (older copies are stopped),
#   * the new master process actually stays alive,
#   * the application answers HTTP with a status below 500.
# A failed startup now exits with an error instead of reporting a false [ok].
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
# shellcheck disable=SC1091
. "$SCRIPT_DIR/deployment/service_utils.sh"

if [ ! -x ".venv/bin/gunicorn" ]; then
    echo "[error] Virtual environment or gunicorn not found. Run: bash install.sh" >&2
    exit 1
fi

# Older .env files may still contain a loopback APP_HOST (127.0.0.1/localhost),
# which makes the site reachable only locally. Normalize before loading .env so
# the server address works after start/restart/update.
if declare -F hc_normalize_app_host >/dev/null 2>&1; then
    hc_normalize_app_host "$SCRIPT_DIR/.env"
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

# ---------------------------------------------------------------------------
# 1) Already running?
# ---------------------------------------------------------------------------
if [ -f "$PIDFILE" ]; then
    OLD_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
    if [ -n "${OLD_PID}" ] && hc_pid_alive "$OLD_PID" && hc_pid_in_project "$OLD_PID" "$SCRIPT_DIR"; then
        if hc_http_ok "127.0.0.1" "$APP_PORT"; then
            echo "[ok] Health Companion is already running (PID $OLD_PID)."
            print_info
            exit 0
        fi
        echo "[warn] PID $OLD_PID is alive but the app does not respond; restarting it."
        hc_stop_project_service "$SCRIPT_DIR" "$PIDFILE" "$APP_PORT" || true
    else
        rm -f "$PIDFILE"
    fi
fi

# ---------------------------------------------------------------------------
# 2) Free the port from stale instances (old directory, orphaned gunicorn, ...)
# ---------------------------------------------------------------------------
if [ -n "$(printf '%s' "$(hc_port_pids "$APP_PORT")" | tr -d '[:space:]')" ]; then
    echo "[warn] Port ${APP_PORT} is already in use; checking for a stale instance ..."
    if ! hc_stop_project_service "$SCRIPT_DIR" "$PIDFILE" "$APP_PORT"; then
        echo "[error] Cannot start: port ${APP_PORT} is not available." >&2
        exit 1
    fi
fi

# ---------------------------------------------------------------------------
# 3) Start gunicorn
# ---------------------------------------------------------------------------
.venv/bin/gunicorn config.wsgi:application \
    --bind "${APP_HOST}:${APP_PORT}" \
    --workers "${GUNICORN_WORKERS}" \
    --timeout "${GUNICORN_TIMEOUT}" \
    --pid "$PIDFILE" \
    --daemon \
    --access-logfile logs/access.log \
    --error-logfile logs/error.log \
    --log-level "${GUNICORN_LOG_LEVEL}"

# ---------------------------------------------------------------------------
# 4) Verify that the master stayed alive and the site answers
# ---------------------------------------------------------------------------
NEW_PID=""
PORT_TOOL_AVAILABLE=0
for _tool in ss lsof fuser; do
    if command -v "$_tool" >/dev/null 2>&1; then
        PORT_TOOL_AVAILABLE=1
        break
    fi
done
for _ in $(seq 1 20); do
    if [ -f "$PIDFILE" ]; then
        NEW_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
    fi
    # The new master must be alive AND must own the listening socket. This
    # prevents a false [ok] when an old instance still answers on the port
    # while the new gunicorn master is busy failing to bind.
    if [ -n "${NEW_PID}" ] && hc_pid_alive "$NEW_PID"; then
        if [ "$PORT_TOOL_AVAILABLE" -eq 1 ]; then
            case " $(hc_port_pids "$APP_PORT") " in
                *" ${NEW_PID} "*) ;;
                *) sleep 0.5; continue ;;
            esac
        fi
        if hc_http_ok "127.0.0.1" "$APP_PORT"; then
            echo "[ok] Health Companion started (PID ${NEW_PID})."
            echo "     Error log: logs/error.log"
            print_info
            exit 0
        fi
    fi
    sleep 0.5
done

echo "[error] Startup failed; the service did not answer on port ${APP_PORT}." >&2
if [ -f logs/error.log ]; then
    echo "----- last lines of logs/error.log -----" >&2
    tail -n 15 logs/error.log >&2 || true
    echo "----------------------------------------" >&2
fi
hc_stop_pids "$(printf '%s' "${NEW_PID:-}")" >/dev/null 2>&1 || true
rm -f "$PIDFILE"
exit 1
