#!/usr/bin/env bash
# =============================================================================
# سلامت‌یار — اجرای سرویس با gunicorn (بدون نیاز به اینترنت)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PIDFILE="run/gunicorn.pid"
mkdir -p run logs

if [ ! -x ".venv/bin/gunicorn" ]; then
    echo "[error] محیط مجازی یا gunicorn پیدا نشد. ابتدا: bash install.sh" >&2
    exit 1
fi

if [ -f "$PIDFILE" ]; then
    OLD_PID="$(cat "$PIDFILE" 2>/dev/null || true)"
    if [ -n "${OLD_PID}" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "[ok] سلامت‌یار از قبل در حال اجراست (PID $OLD_PID)."
        exit 0
    fi
    rm -f "$PIDFILE"
fi

# بارگذاری متغیرهای محیطی (پورت، میزبان، دیتابیس و…)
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
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}"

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
    echo "[ok] سلامت‌یار اجرا شد: http://${APP_HOST}:${APP_PORT}/  (PID $(cat "$PIDFILE"))"
    echo "     لاگ خطا: logs/error.log"
else
    echo "[error] اجرا ناموفق بود؛ logs/error.log را بررسی کنید." >&2
    exit 1
fi
