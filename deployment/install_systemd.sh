#!/usr/bin/env bash
# =====================================================================
# نصب سرویس systemd برای سلامت‌یار (اجرای گونی‌کورن + شروع خودکار پس از ری‌بروت)
# اجرا:  sudo bash deployment/install_systemd.sh
# =====================================================================
set -euo pipefail

# مسیر ریشه پروژه = یک پوشه بالاتر از همین اسکریپت
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE_NAME="django_health.service"
PORT="8001"

# اگر با sudo اجرا شده باشد کاربر اصلی همان SUDO_USER است
RUN_USER="${SUDO_USER:-$(id -un)}"
RUN_GROUP="$(id -gn "$RUN_USER")"

# مسیر مفسر پایتون داخل venv پروژه (اگر venv نبود، پایتون سیستم)
PY="${PROJECT_DIR}/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"

cat > "/etc/systemd/system/${SERVICE_NAME}" <<EOF
# راه‌اندازی خودکار سلامت‌یار پس از ری‌بروت — تولید خودکار توسط install_systemd.sh
[Unit]
Description=سلامت‌یار (Salamatyar) health tracker - Django/gunicorn on :${PORT}
Wants=network-online.target
After=network.target network-online.target

[Service]
Type=simple
User=${RUN_USER}
Group=${RUN_GROUP}
WorkingDirectory=${PROJECT_DIR}
Environment="DJANGO_SETTINGS_MODULE=config.settings.prod"
Environment="PYTHONUNBUFFERED=1"
ExecStartPre=${PY} manage.py migrate --noinput
ExecStartPre=${PY} manage.py collectstatic --noinput
ExecStart=${PROJECT_DIR}/.venv/bin/gunicorn config.wsgi:application \\
    --name django_health \\
    --workers 3 \\
    --threads 2 \\
    --bind 0.0.0.0:${PORT} \\
    --access-logfile - \\
    --error-logfile -
Restart=always
RestartSec=5
TimeoutStartSec=90
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now "${SERVICE_NAME}"
echo ""
echo "✅ سرویس نصب و فعال شد:"
echo "   - unit file : /etc/systemd/system/${SERVICE_NAME}"
echo "   - venv      : ${PROJECT_DIR}/.venv"
echo "   - کاربر     : ${RUN_USER} (${RUN_GROUP})"
echo ""
echo "بررسی وضعیت:   systemctl status ${SERVICE_NAME}"
echo "بررسی پاسخ‌گویی:  curl -I http://193.151.151.247:${PORT}/  (از سرور) یا  curl -I http://127.0.0.1:${PORT}/"
