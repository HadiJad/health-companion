#!/usr/bin/env bash
# =============================================================================
# Health Companion - restart the service (stop + start)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

bash stop.sh || true
bash start.sh
