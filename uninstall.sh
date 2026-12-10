#!/usr/bin/env bash
# =============================================================================
# Health Companion - complete uninstaller
#
# This script stops the service and permanently removes the project:
#   .venv, .env, database, media, logs, run files, static files, source code,
#   and the project directory itself. It also removes an installed systemd
#   service when the script is run with enough privileges.
#
# Usage:
#   bash uninstall.sh                 # asks for confirmation
#   bash uninstall.sh --yes           # no confirmation (automation)
#   bash uninstall.sh --keep-data     # back up database/media/.env, then remove
#
# Options:
#   -y, --yes        Do not ask for confirmation.
#   --keep-data      Copy db.sqlite3, media/ and .env to a backup directory
#                    in your home folder before deleting the project.
#   -h, --help       Show this help.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR"

SERVICE_NAMES=("health-companion.service" "django_health.service")
ASSUME_YES=0
KEEP_DATA=0

usage() {
    cat <<'EOF'
Health Companion uninstaller

Usage:
  bash uninstall.sh [options]

Options:
  -y, --yes        Do not ask for confirmation.
  --keep-data      Back up db.sqlite3, media/ and .env to your home folder
                   before deleting the project.
  -h, --help       Show this help.

WARNING: without --keep-data, all data and source files are deleted.
EOF
}

for arg in "$@"; do
    case "$arg" in
        -y|--yes)   ASSUME_YES=1 ;;
        --keep-data) KEEP_DATA=1 ;;
        -h|--help)  usage; exit 0 ;;
        *)
            echo "[error] Unknown option: $arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

log()  { printf '\033[1;36m[uninstall]\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m[ok]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[error]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# Safety checks: never delete a system directory or the home directory itself
# ---------------------------------------------------------------------------
[ -n "$PROJECT_DIR" ] || fail "Cannot determine the project directory."
case "$PROJECT_DIR" in
    "/"|"$HOME") fail "Refusing to delete unsafe path: $PROJECT_DIR" ;;
esac
[ -f "$PROJECT_DIR/manage.py" ] || fail "manage.py not found in $PROJECT_DIR; refusing to delete."
[ -f "$PROJECT_DIR/config/wsgi.py" ] || fail "This does not look like the Health Companion project; refusing to delete."

echo
echo "Health Companion will be removed from:"
echo "  $PROJECT_DIR"
echo
if [ "$KEEP_DATA" -eq 1 ]; then
    echo "A backup of the database, media files and .env will be created."
else
    echo "WARNING: All data (database, media, .env) will be deleted permanently."
fi
echo

if [ "$ASSUME_YES" -ne 1 ]; then
    read -r -p "Type 'yes' to continue: " ANSWER || true
    if [ "${ANSWER:-}" != "yes" ]; then
        echo "Cancelled."
        exit 1
    fi
fi

# ---------------------------------------------------------------------------
# 1) Stop the running application
# ---------------------------------------------------------------------------
if [ -x "$PROJECT_DIR/stop.sh" ] || [ -f "$PROJECT_DIR/stop.sh" ]; then
    log "Stopping the application ..."
    bash "$PROJECT_DIR/stop.sh" || warn "Could not stop the application cleanly."
fi

# ---------------------------------------------------------------------------
# 2) Remove installed systemd units (best effort)
# ---------------------------------------------------------------------------
run_as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        sudo "$@"
    else
        return 1
    fi
}

for unit in "${SERVICE_NAMES[@]}"; do
    if [ -f "/etc/systemd/system/$unit" ]; then
        log "Removing systemd unit $unit ..."
        if run_as_root systemctl disable --now "$unit" >/dev/null 2>&1; then
            run_as_root rm -f "/etc/systemd/system/$unit" || true
            run_as_root systemctl daemon-reload >/dev/null 2>&1 || true
            ok "Removed $unit"
        else
            warn "Insufficient privileges to remove $unit. Remove it manually with:"
            warn "  sudo systemctl disable --now $unit && sudo rm -f /etc/systemd/system/$unit"
        fi
    fi
done

# ---------------------------------------------------------------------------
# 3) Optional backup of user data
# ---------------------------------------------------------------------------
if [ "$KEEP_DATA" -eq 1 ]; then
    BACKUP_DIR="${BACKUP_DIR:-$HOME/health-companion-backup-$(date +%Y%m%d-%H%M%S)}"
    log "Creating backup in $BACKUP_DIR ..."
    mkdir -p "$BACKUP_DIR"
    [ -f "$PROJECT_DIR/.env" ] && cp -a "$PROJECT_DIR/.env" "$BACKUP_DIR/"
    [ -f "$PROJECT_DIR/db.sqlite3" ] && cp -a "$PROJECT_DIR/db.sqlite3" "$BACKUP_DIR/"
    [ -d "$PROJECT_DIR/media" ] && cp -a "$PROJECT_DIR/media" "$BACKUP_DIR/"
    ok "Backup created: $BACKUP_DIR"
fi

# ---------------------------------------------------------------------------
# 4) Delete the entire project directory
# ---------------------------------------------------------------------------
log "Deleting the project directory ..."
cd /

# Replace this shell with a clean process so removing the script's own folder
# does not interrupt the deletion.
exec bash -c 'rm -rf -- "$1"' _ "$PROJECT_DIR"
