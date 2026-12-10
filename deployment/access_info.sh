#!/usr/bin/env bash
# =============================================================================
# Health Companion - shared access-info helper
#
# This file is sourced by install.sh and start.sh. It prints the URLs, the
# server IP, the port and the administrator credentials, and detects the LAN
# and public IP addresses without requiring any Python package.
# =============================================================================

detect_lan_ip() {
    local ip=""
    if command -v hostname >/dev/null 2>&1; then
        ip="$(hostname -I 2>/dev/null | awk '{
            for (i = 1; i <= NF; i++) {
                if ($i !~ /^127\./ && $i != "::1") { print $i; exit }
            }
        }')"
    fi
    if [ -z "$ip" ] && command -v ip >/dev/null 2>&1; then
        ip="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{
            for (i = 1; i <= NF; i++) if ($i == "src") { print $(i + 1); exit }
        }')"
    fi
    printf '%s' "$ip"
}

detect_public_ip() {
    local ip=""
    if command -v curl >/dev/null 2>&1; then
        ip="$(curl -fsS --max-time 4 https://api.ipify.org 2>/dev/null || true)"
    fi
    if [ -z "$ip" ] && command -v wget >/dev/null 2>&1; then
        ip="$(wget -qO- --timeout=4 https://api.ipify.org 2>/dev/null || true)"
    fi
    printf '%s' "$ip"
}

print_access_info() {
    local port="${1:-8001}"
    local admin_user="${2:-admin}"
    local admin_password="${3:-admin+123}"
    local lan_ip public_ip server_ip

    lan_ip="$(detect_lan_ip)"
    public_ip="$(detect_public_ip)"
    server_ip="${public_ip:-$lan_ip}"

    echo ""
    echo "=============================================================="
    echo " Health Companion is ready"
    echo "=============================================================="
    echo " Local URL    : http://127.0.0.1:${port}/"
    if [ -n "$lan_ip" ]; then
        echo " LAN URL      : http://${lan_ip}:${port}/"
    fi
    if [ -n "$public_ip" ] && [ "$public_ip" != "$lan_ip" ]; then
        echo " VPS URL      : http://${public_ip}:${port}/"
    elif [ -z "$public_ip" ]; then
        echo " VPS URL      : http://<server-public-ip>:${port}/"
    fi
    echo "--------------------------------------------------------------"
    echo " Server IP    : ${server_ip:-127.0.0.1}"
    echo " Port         : ${port}"
    echo " Admin user   : ${admin_user}"
    echo " Admin pass   : ${admin_password}"
    echo " Admin panel  : http://${server_ip:-127.0.0.1}:${port}/admin/"
    echo "=============================================================="
    echo " If the browser shows 'Bad Request (400)', make sure .env has:"
    echo "   DJANGO_ALLOWED_HOSTS=*"
    echo " then run ./restart.sh. For a VPS also allow the port in the firewall:"
    echo "   sudo ufw allow ${port}/tcp"
    echo ""
}
