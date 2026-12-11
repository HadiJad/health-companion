#!/usr/bin/env bash
# =============================================================================
# Health Companion - restart the service (stop + start)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

bash stop.sh || true

# Refresh collected static files (manifest storage fails with 500 when a
# template references a static file that has not been collected yet).
if [ -x ".venv/bin/python" ]; then
    echo "[info] Collecting static files ..."
    DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}" \
        .venv/bin/python manage.py collectstatic --noinput >/dev/null
fi

bash start.sh
