#!/usr/bin/env bash
# =============================================================================
# سلامت‌یار — نصب کامل و آفلاین
#
# این اسکریپت بدون نیاز به اینترنت کار می‌کند؛ همهٔ بسته‌های پایتون از پوشهٔ
# wheels/ نصب می‌شوند و همهٔ فایل‌های فرانت (Bootstrap, Chart.js, HTMX, فونت)
# از قبل داخل پروژه هستند.
#
# استفاده:
#   bash install.sh
#   ADMIN_USERNAME=admin ADMIN_PASSWORD='admin+123' bash install.sh
#
# پیش‌نیاز: Python 3.11+ و ماژول venv (روی Debian/Ubuntu: python3-venv)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-.venv}"
DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.prod}"
export DJANGO_SETTINGS_MODULE

log()  { printf '\033[1;36m[install]\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m[ok]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[error]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# ۱) بررسی پیش‌نیازها
# ---------------------------------------------------------------------------
command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "Python پیدا نشد. Python 3.11+ را نصب کنید."
"$PYTHON_BIN" - <<'PY' || fail "نسخهٔ Python باید 3.11 یا بالاتر باشد."
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
"$PYTHON_BIN" -m venv --help >/dev/null 2>&1 || fail "ماژول venv در دسترس نیست (python3-venv را نصب کنید)."

# ---------------------------------------------------------------------------
# ۲) ساخت محیط مجازی و نصب بسته‌ها (آفلاین از wheels/)
# ---------------------------------------------------------------------------
if [ ! -d "$VENV_DIR" ]; then
    log "ساخت محیط مجازی در $VENV_DIR ..."
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

if compgen -G "wheels/*.whl" >/dev/null 2>&1; then
    log "نصب بسته‌های پایتون از wheels/ (بدون اینترنت) ..."
    pip install --no-index --find-links=wheels -r requirements.txt
else
    warn "پوشهٔ wheels/ خالی یا موجود نیست؛ تلاش برای نصب آنلاین ..."
    pip install -r requirements.txt
fi

# ---------------------------------------------------------------------------
# ۳) فایل تنظیمات محیطی
# ---------------------------------------------------------------------------
if [ ! -f .env ]; then
    log "ساخت فایل .env از .env.example ..."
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
    ok "فایل .env ساخته شد (کلید امنیتی تصادفی)."
else
    ok "فایل .env از قبل موجود است؛ تغییر نکرد."
fi

mkdir -p media logs run

# ---------------------------------------------------------------------------
# ۴) آماده‌سازی پایگاه داده و فایل‌های استاتیک
# ---------------------------------------------------------------------------
log "اجرای مایگریشن‌ها ..."
python manage.py migrate --noinput

log "جمع‌آوری فایل‌های استاتیک (کاملاً محلی) ..."
python manage.py collectstatic --noinput --clear >/dev/null

# ---------------------------------------------------------------------------
# ۵) ساخت حساب مدیر پیش‌فرض
# ---------------------------------------------------------------------------
ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin+123}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@example.local}"
log "ساخت/بررسی حساب مدیر «$ADMIN_USERNAME» ..."
ADMIN_USERNAME="$ADMIN_USERNAME" ADMIN_PASSWORD="$ADMIN_PASSWORD" ADMIN_EMAIL="$ADMIN_EMAIL" \
    python manage.py create_admin

# ---------------------------------------------------------------------------
# ۶) آماده‌سازی اسکریپت‌های اجرا
# ---------------------------------------------------------------------------
chmod +x start.sh stop.sh restart.sh install.sh 2>/dev/null || true

cat <<EOF

$(printf '\033[1;32m')✅ نصب کامل شد.$(printf '\033[0m')

  اجرا:            ./start.sh
  توقف:            ./stop.sh
  اجرای مجدد:      ./restart.sh

  آدرس پیش‌فرض:    http://127.0.0.1:8001/
  کاربر مدیر:      $ADMIN_USERNAME
  گذرواژه مدیر:    $ADMIN_PASSWORD   (پس از ورود تغییر دهید)

  تنظیمات (پورت/میزبان/دیتابیس): فایل .env
  مستندات کامل:    docs/fa.md و docs/en.md

EOF
