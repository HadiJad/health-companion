#!/usr/bin/env bash
# =============================================================================
# Health Companion - shared service helpers
#
# Sourced by install.sh, start.sh, stop.sh and restart.sh. These helpers make
# sure that an old/orphaned gunicorn process (for example one left behind after
# the project directory was renamed or copied) can never keep port 8001 and
# serve "Server Error (500)" pages while a new instance silently fails to bind.
# =============================================================================

# Read a KEY=value from the project .env without executing it.
hc_env_value() {
    local key="${1:?key}" file="${2:-.env}" value=""
    [ -f "$file" ] || { printf ''; return 0; }
    value="$(grep -E "^${key}=" "$file" 2>/dev/null | tail -n 1 | cut -d= -f2- || true)"
    # Trim surrounding whitespace and optional quotes.
    value="$(printf '%s' "$value" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^["'\'']//' -e 's/["'\'']$//')"
    printf '%s' "$value"
}

# Update or append a KEY=value in the project .env without executing it.
hc_set_env_value() {
    local key="${1:?key}" value="${2:-}" file="${3:-.env}" tmp
    [ -f "$file" ] || { printf '%s=%s\n' "$key" "$value" >> "$file"; return 0; }
    tmp="$(mktemp "${file}.XXXXXX")" || return 1
    if grep -qE "^${key}=" "$file"; then
        awk -v k="$key" -v v="$value" '
            $0 ~ "^" k "=" {
                if (!done) { print k "=" v; done = 1 }
                next
            }
            { print }
        ' "$file" > "$tmp"
    else
        cat "$file" > "$tmp"
        printf '%s=%s\n' "$key" "$value" >> "$tmp"
    fi
    mv "$tmp" "$file"
}

# Make sure gunicorn listens on all interfaces so the server IP works.
# A loopback APP_HOST (for example from an older .env) makes the site reachable
# only at 127.0.0.1. install.sh calls this to normalize fresh/older installs.
hc_normalize_app_host() {
    local file="${1:-.env}" host
    [ -f "$file" ] || return 0
    host="$(hc_env_value APP_HOST "$file")"
    case "$host" in
        127.0.0.1|localhost|::1)
            echo "[warn] APP_HOST=$host only allows local access; setting APP_HOST=0.0.0.0 in $file." >&2
            hc_set_env_value APP_HOST 0.0.0.0 "$file"
            ;;
        "")
            hc_set_env_value APP_HOST 0.0.0.0 "$file"
            ;;
    esac
}

# Try to open the application port in ufw/firewalld without prompting.
# Prints a ready-to-run command when the firewall is active but needs root.
hc_open_firewall_port() {
    local port="${1:-8001}" sudo_cmd="" opened=0 ufw_out=""
    if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        sudo_cmd="sudo -n"
    fi

    if command -v ufw >/dev/null 2>&1; then
        if [ -n "$sudo_cmd" ]; then
            ufw_out="$($sudo_cmd ufw status 2>/dev/null || true)"
        elif [ "$(id -u)" -eq 0 ]; then
            ufw_out="$(ufw status 2>/dev/null || true)"
        else
            ufw_out="$(ufw status 2>/dev/null || true)"
        fi
        if printf '%s' "$ufw_out" | grep -qi '^Status: active'; then
            if [ "$(id -u)" -eq 0 ]; then
                ufw allow "${port}/tcp" >/dev/null 2>&1 || true
                opened=1
            elif [ -n "$sudo_cmd" ]; then
                $sudo_cmd ufw allow "${port}/tcp" >/dev/null 2>&1 || true
                opened=1
            fi
            if [ "$opened" -eq 1 ]; then
                echo "[ok] Firewall: allowed TCP ${port} (ufw)."
            else
                echo "[warn] ufw is active; allow the port with: sudo ufw allow ${port}/tcp"
            fi
        fi
    fi

    if [ "$opened" -eq 0 ] && command -v firewall-cmd >/dev/null 2>&1; then
        local fw_active=0
        if firewall-cmd --state >/dev/null 2>&1; then
            fw_active=1
        elif [ -n "$sudo_cmd" ] && $sudo_cmd firewall-cmd --state >/dev/null 2>&1; then
            fw_active=1
        fi
        if [ "$fw_active" -eq 1 ]; then
            if [ "$(id -u)" -eq 0 ]; then
                firewall-cmd --permanent --add-port="${port}/tcp" >/dev/null 2>&1 || true
                firewall-cmd --reload >/dev/null 2>&1 || true
                opened=1
            elif [ -n "$sudo_cmd" ]; then
                $sudo_cmd firewall-cmd --permanent --add-port="${port}/tcp" >/dev/null 2>&1 || true
                $sudo_cmd firewall-cmd --reload >/dev/null 2>&1 || true
                opened=1
            fi
            if [ "$opened" -eq 1 ]; then
                echo "[ok] Firewall: allowed TCP ${port} (firewalld)."
            else
                echo "[warn] firewalld is active; allow the port with: sudo firewall-cmd --permanent --add-port=${port}/tcp && sudo firewall-cmd --reload"
            fi
        fi
    fi
    return 0
}

hc_pid_alive() {
    kill -0 "${1:-0}" 2>/dev/null
}

hc_pid_cmdline() {
    tr '\0' ' ' < "/proc/${1:-0}/cmdline" 2>/dev/null || true
}

hc_pid_cwd() {
    local cwd
    cwd="$(readlink "/proc/${1:-0}/cwd" 2>/dev/null || true)"
    printf '%s' "${cwd% (deleted)}"
}

hc_pid_name() {
    cat "/proc/${1:-0}/comm" 2>/dev/null || true
}

# PIDs listening on a TCP port (ss -> lsof -> fuser), space separated.
hc_port_pids() {
    local port="${1:?port}" pids=""
    if command -v ss >/dev/null 2>&1; then
        pids="$(ss -ltnp 2>/dev/null \
            | awk -v suffix=":${port}" '$4 ~ suffix "$" { print }' \
            | grep -oE 'pid=[0-9]+' | cut -d= -f2 || true)"
    fi
    if [ -z "$pids" ] && command -v lsof >/dev/null 2>&1; then
        pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
    fi
    if [ -z "$pids" ] && command -v fuser >/dev/null 2>&1; then
        pids="$(fuser -n tcp "$port" 2>/dev/null || true)"
    fi
    printf '%s' "$(printf '%s\n' $pids | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ')"
}

# True when the PID belongs to this project (cwd or command line match).
hc_pid_in_project() {
    local pid="${1:?pid}" project_dir="${2:?project_dir}" cwd cmd
    cwd="$(hc_pid_cwd "$pid")"
    cmd="$(hc_pid_cmdline "$pid")"
    case "$cwd" in
        "$project_dir"|"$project_dir"/*) return 0 ;;
    esac
    case "$cmd" in
        *"$project_dir"*) return 0 ;;
    esac
    return 1
}

# True when the PID looks like a Python web server (safe to stop if it holds
# the port configured for this project). Matches the kernel process name so a
# shell whose command line merely mentions "gunicorn" is never targeted.
hc_pid_is_web_server() {
    local pid="${1:?pid}" name cmd
    name="$(hc_pid_name "$pid")"
    case "$name" in
        gunicorn|uvicorn|daphne|hypercorn|circusd|circus) return 0 ;;
        python|python3|python3.*)
            cmd="$(hc_pid_cmdline "$pid")"
            case "$cmd" in
                *"manage.py runserver"*) return 0 ;;
            esac
            ;;
    esac
    return 1
}

# Collect all PIDs that belong to this project's gunicorn instance.
hc_project_pids() {
    local project_dir="${1:?project_dir}" pid pids="" name
    if command -v pgrep >/dev/null 2>&1; then
        # pgrep -x matches the kernel process name (gunicorn/uvicorn/...), not
        # an arbitrary command line that happens to contain the word.
        for pid in $(pgrep -x 'gunicorn|uvicorn|daphne|hypercorn' 2>/dev/null || true); do
            if hc_pid_in_project "$pid" "$project_dir"; then
                pids="$pids $pid"
            fi
        done
        for pid in $(pgrep -f 'manage[.]py runserver' 2>/dev/null || true); do
            name="$(hc_pid_name "$pid")"
            case "$name" in
                python|python3|python3.*)
                    if hc_pid_in_project "$pid" "$project_dir"; then
                        pids="$pids $pid"
                    fi
                    ;;
            esac
        done
    fi
    printf '%s' "$(printf '%s\n' $pids | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ')"
}

# SIGTERM every PID, wait up to 10 seconds, then SIGKILL the survivors.
hc_stop_pids() {
    local list="${1:-}" pid alive="" i
    list="$(printf '%s\n' $list | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ')"
    [ -n "$list" ] || return 0
    for pid in $list; do
        if hc_pid_alive "$pid"; then
            echo "[info] Stopping PID $pid ..."
            kill -TERM "$pid" 2>/dev/null || true
        fi
    done
    for i in $(seq 1 20); do
        alive=""
        for pid in $list; do
            hc_pid_alive "$pid" && alive="$alive $pid"
        done
        [ -z "$alive" ] && return 0
        sleep 0.5
    done
    for pid in $alive; do
        echo "[warn] PID $pid did not stop gracefully; sending SIGKILL."
        kill -KILL "$pid" 2>/dev/null || true
    done
    sleep 0.5
    return 0
}

# Check that the app answers HTTP (following redirects). Any status below 500
# counts as healthy; connection errors and 5xx count as failures.
hc_http_ok() {
    local host="${1:-127.0.0.1}" port="${2:-8001}" py="${3:-.venv/bin/python}"
    [ -x "$py" ] || return 0
    "$py" - "$host" "$port" <<'PY'
import sys
import urllib.error
import urllib.request

host, port = sys.argv[1], sys.argv[2]
if host in ("0.0.0.0", "::", ""):
    host = "127.0.0.1"
try:
    with urllib.request.urlopen(f"http://{host}:{port}/", timeout=3) as response:
        sys.exit(0 if response.status < 500 else 1)
except urllib.error.HTTPError as exc:
    sys.exit(0 if exc.code < 500 else 1)
except Exception:
    sys.exit(1)
PY
}

# Wait until the app answers HTTP. Usage: hc_wait_http host port python attempts
hc_wait_http() {
    local host="${1:-127.0.0.1}" port="${2:-8001}" py="${3:-.venv/bin/python}" attempts="${4:-20}" i
    for i in $(seq 1 "$attempts"); do
        hc_http_ok "$host" "$port" "$py" && return 0
        sleep 0.5
    done
    return 1
}

# Stop the project's own gunicorn instance plus any stale web server that holds
# the project's port. Returns:
#   0  nothing was running, or everything stopped
#   2  the port is held by an unrelated process (left untouched)
#   3  some processes are still holding the port after the stop attempt
hc_stop_project_service() {
    local project_dir="${1:?project_dir}"
    local pidfile="${2:-$project_dir/run/gunicorn.pid}"
    local port="${3:-8001}"
    local project_pids port_pids stop_list pid foreign=""

    project_pids="$(hc_project_pids "$project_dir")"
    if [ -f "$pidfile" ]; then
        pid="$(cat "$pidfile" 2>/dev/null || true)"
        if [ -n "$pid" ] && hc_pid_alive "$pid"; then
            project_pids="$(printf '%s\n%s\n' "$project_pids" "$pid" | tr ' ' '\n' | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ')"
        fi
    fi

    port_pids="$(hc_port_pids "$port")"
    for pid in $port_pids; do
        if hc_pid_is_web_server "$pid"; then
            project_pids="$(printf '%s\n%s\n' "$project_pids" "$pid" | tr ' ' '\n' | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ')"
        else
            foreign="$foreign $pid"
        fi
    done

    if [ -n "$foreign" ]; then
        echo "[error] Port ${port} is used by an unrelated process (PID:$(printf '%s' "$foreign"))." >&2
        echo "        Stop it, or change APP_PORT in .env, then try again." >&2
        echo "        Inspect it with: ss -ltnp | grep ':${port}'" >&2
        return 2
    fi

    stop_list="$project_pids"
    if [ -z "$(printf '%s' "$stop_list" | tr -d '[:space:]')" ]; then
        rm -f "$pidfile"
        echo "[ok] The service is not running."
        return 0
    fi

    hc_stop_pids "$stop_list"
    rm -f "$pidfile"

    port_pids="$(hc_port_pids "$port")"
    if [ -n "$(printf '%s' "$port_pids" | tr -d '[:space:]')" ]; then
        echo "[error] Port ${port} is still in use (PID: ${port_pids})." >&2
        return 3
    fi
    echo "[ok] Health Companion stopped."
    return 0
}
