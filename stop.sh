#!/usr/bin/env bash
# =============================================================================
# سلامت‌یار — توقف سرویس gunicorn
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PIDFILE="run/gunicorn.pid"

if [ ! -f "$PIDFILE" ]; then
    echo "[ok] فایل PID وجود ندارد؛ سرویسی در حال اجرا نیست."
    exit 0
fi

PID="$(cat "$PIDFILE" 2>/dev/null || true)"
if [ -z "${PID}" ] || ! kill -0 "$PID" 2>/dev/null; then
    echo "[ok] سرویس در حال اجرا نیست (PID قدیمی پاک شد)."
    rm -f "$PIDFILE"
    exit 0
fi

echo "[info] توقف سرویس (PID $PID) ..."
kill -TERM "$PID" 2>/dev/null || true
for _ in $(seq 1 20); do
    if ! kill -0 "$PID" 2>/dev/null; then
        break
    fi
    sleep 0.5
done
if kill -0 "$PID" 2>/dev/null; then
    echo "[warn] سرویس به آرامی متوقف نشد؛ ارسال SIGKILL ..."
    kill -KILL "$PID" 2>/dev/null || true
fi
rm -f "$PIDFILE"
echo "[ok] سلامت‌یار متوقف شد."
