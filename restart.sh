#!/usr/bin/env bash
# =============================================================================
# Health Companion - restart the service (stop + collectstatic + start)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Stops the tracked PID, the project's gunicorn workers and any stale instance
# still holding APP_PORT. Fails loudly if the port belongs to another program.
bash stop.sh

# Refresh collected static files (manifest storage fails with 500 when a
# template references a static file that has not been collected yet). This also
# refreshes local dashboard/biorhythm chart CSS/JS assets after UI updates.
if [ -x ".venv/bin/python" ]; then
    echo "[info] Collecting static files ..."
    DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}" \
        .venv/bin/python manage.py collectstatic --noinput >/dev/null
fi

bash start.sh
