#!/usr/bin/env bash
# =============================================================================
# Health Companion - complete offline installer
#
# This script works without internet access. All Python packages are installed
# from the local wheels/ directory, and every frontend asset (Bootstrap,
# Chart.js, HTMX, fonts, dashboard/biorhythm charts and CSS) is already bundled
# inside the project.
# Migrations include tracking meal plans and the biorhythm comparison table.
# collectstatic --clear guarantees the latest dashboard/biorhythm CSS/JS hashes
# are present even when installing offline.
# The script normalizes APP_HOST=0.0.0.0, tries to open the app port in the
# local firewall (ufw/firewalld) and starts the service at the end.
#
# Usage:
#   bash install.sh
#   bash install.sh --no-start
#   ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
#
# Requirements: Python 3.11+ and the venv module (Debian/Ubuntu: python3-venv)
# =============================================================================
set -euo pipefail

AUTO_START="${HC_AUTO_START:-1}"
for arg in "$@"; do
    case "$arg" in
        --no-start) AUTO_START=0 ;;
        -h|--help)
            cat <<'EOF'
Health Companion installer

Usage:
  bash install.sh [options]

Options:
  --no-start   Install files, migrate and collect static files, but do not
               start the service (run ./start.sh later).
  -h, --help   Show this help.

Environment overrides:
  ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL, PYTHON_BIN, VENV_DIR,
  DJANGO_SETTINGS_MODULE, HC_AUTO_START=0.
EOF
            exit 0 ;;
        *)
            echo "[error] Unknown option: $arg" >&2
            exit 2 ;;
    esac
done

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f "$SCRIPT_DIR/deployment/access_info.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/access_info.sh"
fi
if [ -f "$SCRIPT_DIR/deployment/service_utils.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/service_utils.sh"
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-.venv}"
DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}"
export DJANGO_SETTINGS_MODULE

log()  { printf '\033[1;36m[install]\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m[ok]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[error]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1) Check prerequisites
# ---------------------------------------------------------------------------
command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "Python not found. Please install Python 3.11 or newer."
"$PYTHON_BIN" - <<'PY' || fail "Python 3.11 or newer is required."
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
"$PYTHON_BIN" -m venv --help >/dev/null 2>&1 || fail "The venv module is not available (install python3-venv)."

# ---------------------------------------------------------------------------
# 2) Create the virtual environment and install packages (offline from wheels/)
# ---------------------------------------------------------------------------
if [ ! -d "$VENV_DIR" ]; then
    log "Creating virtual environment in $VENV_DIR ..."
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

if compgen -G "wheels/*.whl" >/dev/null 2>&1; then
    log "Installing Python packages from wheels/ (offline) ..."
    pip install --no-index --find-links=wheels -r requirements.txt
else
    warn "wheels/ is empty or missing; trying an online installation ..."
    pip install -r requirements.txt
fi

# ---------------------------------------------------------------------------
# 3) Environment configuration file
# ---------------------------------------------------------------------------
if [ ! -f .env ]; then
    log "Creating .env from .env.example ..."
    cp .env.example .env
    SECRET="$("$PYTHON_BIN" -c 'import secrets; print(secrets.token_urlsafe(50))')"
    if grep -q '^DJANGO_SECRET_KEY=' .env; then
        "$PYTHON_BIN" - "$SECRET" <<'PY'
import pathlib, sys
path = pathlib.Path(".env")
secret = sys.argv[1]
lines = []
for line in path.read_text(encoding="utf-8").splitlines():
    if line.startswith("DJANGO_SECRET_KEY="):
        line = f"DJANGO_SECRET_KEY={secret}"
    lines.append(line)
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
    fi
    chmod 600 .env 2>/dev/null || true
    ok "Created .env with a random secret key."
else
    ok ".env already exists; leaving it unchanged."
fi

# ---------------------------------------------------------------------------
# 3b) Guarantee that ALLOWED_HOSTS cannot trigger "Bad Request (400)"
# ---------------------------------------------------------------------------
if grep -q '^DJANGO_ALLOWED_HOSTS=' .env; then
    ALLOWED_HOSTS_VALUE="$(grep '^DJANGO_ALLOWED_HOSTS=' .env | tail -n 1 | cut -d= -f2- | tr -d '[:space:]' || true)"
    if [ -z "$ALLOWED_HOSTS_VALUE" ]; then
        "$PYTHON_BIN" - <<'PY'
import pathlib

path = pathlib.Path(".env")
lines = path.read_text(encoding="utf-8").splitlines()
for index, line in enumerate(lines):
    if line.startswith("DJANGO_ALLOWED_HOSTS="):
        lines[index] = "DJANGO_ALLOWED_HOSTS=*"
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
        ok "DJANGO_ALLOWED_HOSTS was empty; set it to '*'."
    fi
else
    printf '\nDJANGO_ALLOWED_HOSTS=*\n' >> .env
    ok "Added DJANGO_ALLOWED_HOSTS=* to .env."
fi

# ---------------------------------------------------------------------------
# 3b-2) Bind gunicorn to all interfaces so LAN/VPS addresses work after install
# ---------------------------------------------------------------------------
if declare -F hc_normalize_app_host >/dev/null 2>&1; then
    hc_normalize_app_host "$SCRIPT_DIR/.env"
fi

mkdir -p media logs run

# ---------------------------------------------------------------------------
# 3c) Stop an instance that is already running
#
# Reinstalling or moving the project directory can leave an old gunicorn
# process bound to APP_PORT. It keeps serving stale code and returns
# "Server Error (500)" while the new instance cannot bind. Stop both the
# tracked PID and any stale gunicorn still holding the port.
# ---------------------------------------------------------------------------
APP_PORT_VALUE="$(hc_env_value APP_PORT "$SCRIPT_DIR/.env")"
APP_PORT_VALUE="${APP_PORT_VALUE:-8001}"

log "Stopping any running instance on port ${APP_PORT_VALUE} ..."
if ! hc_stop_project_service "$SCRIPT_DIR" "$SCRIPT_DIR/run/gunicorn.pid" "$APP_PORT_VALUE"; then
    warn "Port ${APP_PORT_VALUE} is held by another program; installation will continue,"
    warn "but the service cannot start until that port is free or APP_PORT is changed."
fi

# Try to allow the app port in the active firewall (ufw/firewalld). If root is
# required, a ready-to-run command is printed instead of failing the install.
if declare -F hc_open_firewall_port >/dev/null 2>&1; then
    hc_open_firewall_port "$APP_PORT_VALUE"
fi

# ---------------------------------------------------------------------------
# 4) Prepare the database and static files
# ---------------------------------------------------------------------------
log "Running migrations ..."
python manage.py migrate --noinput

log "Collecting static files (fully local) ..."
python manage.py collectstatic --noinput --clear >/dev/null

# ---------------------------------------------------------------------------
# 5) Create the default administrator account
# ---------------------------------------------------------------------------
ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin+123}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@example.local}"
log "Creating/checking administrator account '$ADMIN_USERNAME' ..."
ADMIN_USERNAME="$ADMIN_USERNAME" ADMIN_PASSWORD="$ADMIN_PASSWORD" ADMIN_EMAIL="$ADMIN_EMAIL" \
    python manage.py create_admin

# ---------------------------------------------------------------------------
# 5b) Sanity check the configured environment
# ---------------------------------------------------------------------------
log "Running Django system checks ..."
python manage.py check

# ---------------------------------------------------------------------------
# 6) Make the runtime scripts executable
# ---------------------------------------------------------------------------
chmod +x start.sh stop.sh restart.sh update.sh install.sh uninstall.sh deployment/*.sh 2>/dev/null || true

cat <<EOF

$(printf '\033[1;32m')Installation complete.$(printf '\033[0m')

  Start:          ./start.sh
  Stop:           ./stop.sh
  Restart:        ./restart.sh   (re-collects static files, then starts)
  Update:         ./update.sh    (pulls latest code from GitHub, keeps data)
  Uninstall:      ./uninstall.sh

  Django settings: config.settings.prod
  Configuration:   .env
  Full documentation: docs/fa.md and docs/en.md

EOF

# ---------------------------------------------------------------------------
# 7) Start the service unless --no-start was given
# ---------------------------------------------------------------------------
if [ "$AUTO_START" -eq 1 ]; then
    log "Starting the service ..."
    if ! bash "$SCRIPT_DIR/start.sh"; then
        fail "Installation finished, but the service could not start. Check logs/error.log and run ./start.sh."
    fi
else
    warn "Service not started because of --no-start. Run ./start.sh when ready."
    if declare -F print_access_info >/dev/null 2>&1; then
        print_access_info "$APP_PORT_VALUE" "$ADMIN_USERNAME" "$ADMIN_PASSWORD"
    else
        cat <<EOF
  Default URL:    http://127.0.0.1:${APP_PORT_VALUE}/
  Admin user:     ${ADMIN_USERNAME}
  Admin password: ${ADMIN_PASSWORD}   (change it after the first login)
EOF
    fi
fi
