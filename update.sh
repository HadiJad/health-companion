#!/usr/bin/env bash
# =============================================================================
# Health Companion - update from GitHub without losing user data
#
# Fetches the latest code from:
#   https://github.com/HadiJad/health-companion
# (branch: main by default), then updates dependencies, applies migrations
# (including meal-plan and biorhythm comparison tables), refreshes static files
# (including local dashboard/biorhythm charts, CSS and JS) and restarts the
# service. It also normalizes a loopback APP_HOST to 0.0.0.0 so the server IP
# stays reachable. The update works with the bundled wheels/ assets offline
# (only fetching code from GitHub needs internet).
#
# User data is never deleted or reset:
#   .env, db.sqlite3, media/, logs/, run/ and .venv/ are preserved.
# Before changing files, .env and db.sqlite3 are copied to backups/update-*.
# Only tracked source files are replaced; no "git clean" is used.
#
# Usage:
#   bash update.sh
#   ./update.sh --no-restart
#   UPDATE_BRANCH=main ./update.sh
#
# Options:
#   --branch NAME   Git branch to update from (default: main)
#   --repo URL      Repository URL (default: HadiJad/health-companion)
#   --no-restart    Update code/migrations/static files but do not start service
#   -h, --help      Show this help.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f "$SCRIPT_DIR/deployment/service_utils.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/service_utils.sh"
fi
if [ -f "$SCRIPT_DIR/deployment/access_info.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/access_info.sh"
fi

REPO_URL="${UPDATE_REPO_URL:-https://github.com/HadiJad/health-companion.git}"
BRANCH="${UPDATE_BRANCH:-main}"
RESTART_SERVICE=1
SYSTEMD_UNIT="health-companion.service"

usage() {
    cat <<'EOF'
Health Companion updater

Fetches the latest code from GitHub and updates the project in place while
preserving .env, db.sqlite3, media/, logs/, run/ and .venv/. Applies new
migrations (meal plans, biorhythm comparison), refreshes collected static files
(including dashboard/biorhythm chart CSS/JS) and leaves saved comparison birth
dates intact.

Usage:
  bash update.sh [options]

Options:
  --branch NAME   Git branch to update from (default: main)
  --repo URL      Repository URL
                  (default: https://github.com/HadiJad/health-companion.git)
  --no-restart    Do not start the service after updating
  -h, --help      Show this help.

Before the update, .env and db.sqlite3 (if present) are backed up under
backups/update-YYYYMMDD-HHMMSS/. User data is never removed.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --branch)
            [ "$#" -ge 2 ] || { echo "[error] --branch needs a value." >&2; exit 2; }
            BRANCH="$2"; shift 2 ;;
        --branch=*)
            BRANCH="${1#*=}"; shift ;;
        --repo)
            [ "$#" -ge 2 ] || { echo "[error] --repo needs a value." >&2; exit 2; }
            REPO_URL="$2"; shift 2 ;;
        --repo=*)
            REPO_URL="${1#*=}"; shift ;;
        --no-restart)
            RESTART_SERVICE=0; shift ;;
        -h|--help)
            usage; exit 0 ;;
        *)
            echo "[error] Unknown option: $1" >&2
            usage >&2
            exit 2 ;;
    esac
done

log()  { printf '\033[1;36m[update]\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m[ok]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[error]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1) Prerequisites
# ---------------------------------------------------------------------------
[ -f "$SCRIPT_DIR/manage.py" ] || fail "manage.py not found in $SCRIPT_DIR."
[ -f "$SCRIPT_DIR/config/wsgi.py" ] || fail "This does not look like the Health Companion project."
command -v git >/dev/null 2>&1 || fail "git is required to update from GitHub."
[ -x "$SCRIPT_DIR/.venv/bin/python" ] || fail "Virtual environment not found. Run 'bash install.sh' first."

# Load environment values for the service port and admin display (read only).
# Normalize a loopback APP_HOST (from an older .env) to 0.0.0.0 first so the
# server address works after the update restarts the service.
if declare -F hc_normalize_app_host >/dev/null 2>&1; then
    hc_normalize_app_host "$SCRIPT_DIR/.env"
fi
if [ -f "$SCRIPT_DIR/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/.env"
    set +a
fi
APP_PORT="${APP_PORT:-8001}"
ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin+123}"
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}"

# Detect a systemd-managed service when we have permission to control it.
SYSTEMD_MODE=0
SUDO_CMD=""
if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet "$SYSTEMD_UNIT" 2>/dev/null; then
    if [ "$(id -u)" -eq 0 ]; then
        SYSTEMD_MODE=1
    elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        SYSTEMD_MODE=1
        SUDO_CMD="sudo"
    fi
fi

# ---------------------------------------------------------------------------
# 2) Stop the running application before touching code or copying the DB
# ---------------------------------------------------------------------------
log "Stopping the running service ..."
if [ "$SYSTEMD_MODE" -eq 1 ]; then
    $SUDO_CMD systemctl stop "$SYSTEMD_UNIT" || warn "Could not stop $SYSTEMD_UNIT; continuing."
else
    bash "$SCRIPT_DIR/stop.sh" || warn "Could not stop the service cleanly; continuing update."
fi

# ---------------------------------------------------------------------------
# 3) Back up user configuration and SQLite database (never delete data)
# ---------------------------------------------------------------------------
mkdir -p media logs run
BACKUP_DIR="$SCRIPT_DIR/backups/update-$(date +%Y%m%d-%H%M%S)"
if [ -f "$SCRIPT_DIR/.env" ] || [ -f "$SCRIPT_DIR/db.sqlite3" ]; then
    mkdir -p "$BACKUP_DIR"
    if [ -f "$SCRIPT_DIR/.env" ]; then
        cp -a "$SCRIPT_DIR/.env" "$BACKUP_DIR/.env"
    fi
    if [ -f "$SCRIPT_DIR/db.sqlite3" ]; then
        cp -a "$SCRIPT_DIR/db.sqlite3" "$BACKUP_DIR/db.sqlite3"
    fi
    ok "User data backup created: $BACKUP_DIR"
else
    BACKUP_DIR="(none)"
fi

# ---------------------------------------------------------------------------
# 4) Prepare git repository (supports an existing clone or a copied project)
# ---------------------------------------------------------------------------
HAD_GIT=0
if [ -d "$SCRIPT_DIR/.git" ]; then
    HAD_GIT=1
else
    log "Initializing git repository (existing data files are left untouched) ..."
    git init -q
    if ! git remote get-url origin >/dev/null 2>&1; then
        git remote add origin "$REPO_URL"
    fi
fi

if ! git remote get-url origin >/dev/null 2>&1; then
    git remote add origin "$REPO_URL"
fi

# Save any tracked local source changes in a git stash instead of discarding
# them. Untracked/ignored user data is never touched.
STASHED=0
if [ "$HAD_GIT" -eq 1 ] && git rev-parse --verify -q HEAD >/dev/null 2>&1; then
    if ! git diff --quiet 2>/dev/null || ! git diff --cached --quiet 2>/dev/null; then
        STASH_MSG="health-companion update autostash $(date +%Y%m%d-%H%M%S)"
        log "Saving local source changes to git stash ..."
        git stash push -m "$STASH_MSG" >/dev/null
        STASHED=1
    fi
fi

OLD_SHA="$(git rev-parse --short HEAD 2>/dev/null || true)"

# ---------------------------------------------------------------------------
# 5) Fetch and apply the latest source from GitHub
# ---------------------------------------------------------------------------
log "Fetching $REPO_URL (branch: $BRANCH) ..."
if ! git fetch --prune "$REPO_URL" "$BRANCH"; then
    fail "Could not fetch from GitHub. Check the internet connection/repository URL."
fi
TARGET_SHA="$(git rev-parse FETCH_HEAD)"
CURRENT_BRANCH="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"

if [ "$CURRENT_BRANCH" = "$BRANCH" ] && [ "$HAD_GIT" -eq 1 ]; then
    git reset --hard "$TARGET_SHA"
else
    # -f replaces project source files from the repository; untracked/ignored
    # user data (.env, db.sqlite3, media, logs, .venv, ...) is preserved.
    git checkout -f -B "$BRANCH" "$TARGET_SHA"
fi
ok "Source updated to $BRANCH ($(git rev-parse --short HEAD))."

if [ "$STASHED" -eq 1 ]; then
    if git stash pop >/dev/null 2>&1; then
        ok "Local source changes restored from git stash."
    else
        # Keep the updated tree clean; the local changes remain safely in stash.
        git reset --hard "$TARGET_SHA" >/dev/null 2>&1 || true
        warn "Local source changes could not be re-applied and remain in git stash."
        warn "Inspect them with: git stash list && git stash show -p stash@{0}"
    fi
fi

# ---------------------------------------------------------------------------
# 6) Update Python packages (prefer local wheels/, then online fallback)
# ---------------------------------------------------------------------------
if compgen -G "wheels/*.whl" >/dev/null 2>&1; then
    log "Updating Python packages from wheels/ (offline) ..."
    .venv/bin/python -m pip install --disable-pip-version-check \
        --no-index --find-links=wheels -r requirements.txt
else
    warn "wheels/ is empty or missing; trying an online installation ..."
    .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
fi

# ---------------------------------------------------------------------------
# 7) Apply database migrations and refresh static files (data is preserved)
# ---------------------------------------------------------------------------
log "Applying database migrations (existing data is preserved) ..."
.venv/bin/python manage.py migrate --noinput

log "Collecting static files ..."
.venv/bin/python manage.py collectstatic --noinput >/dev/null

log "Running Django system checks ..."
.venv/bin/python manage.py check

ok "Code updated: ${OLD_SHA:-new} -> $(git rev-parse --short HEAD)"

# ---------------------------------------------------------------------------
# 8) Restart the service
# ---------------------------------------------------------------------------
if [ "$RESTART_SERVICE" -eq 0 ]; then
    ok "Update complete (service not restarted because of --no-restart)."
else
    log "Restarting the service ..."
    if [ "$SYSTEMD_MODE" -eq 1 ]; then
        $SUDO_CMD systemctl restart "$SYSTEMD_UNIT"
        ok "Health Companion restarted via systemd."
    else
        bash "$SCRIPT_DIR/restart.sh"
    fi
fi

cat <<EOF

$(printf '\033[1;32m')Update complete.$(printf '\033[0m')
  Preserved data : .env, db.sqlite3, media/, logs/, run/, .venv/
  Backup         : ${BACKUP_DIR}
  Documentation  : docs/fa.md and docs/en.md

EOF

if [ "$RESTART_SERVICE" -eq 1 ] && [ "$SYSTEMD_MODE" -eq 1 ] && [ -f "$SCRIPT_DIR/deployment/access_info.sh" ]; then
    # shellcheck disable=SC1091
    . "$SCRIPT_DIR/deployment/access_info.sh"
    if declare -F print_access_info >/dev/null 2>&1; then
        print_access_info "$APP_PORT" "$ADMIN_USERNAME" "$ADMIN_PASSWORD"
    fi
fi
