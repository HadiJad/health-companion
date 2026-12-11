#!/usr/bin/env bash
# =============================================================================
# Health Companion - stop the gunicorn service
#
# Stops the PID from run/gunicorn.pid, the project's own gunicorn workers and
# any stale gunicorn still holding APP_PORT (for example an instance left over
# from the old directory name, which would otherwise serve 500 pages).
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PIDFILE="run/gunicorn.pid"

# shellcheck disable=SC1091
. "$SCRIPT_DIR/deployment/service_utils.sh"

APP_PORT="$(hc_env_value APP_PORT "$SCRIPT_DIR/.env")"
APP_PORT="${APP_PORT:-8001}"

if hc_stop_project_service "$SCRIPT_DIR" "$PIDFILE" "$APP_PORT"; then
    exit 0
else
    exit $?
fi
