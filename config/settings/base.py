"""
تنظیمات پایه پروژه Health Companion.
تقسیم تنظیمات: dev.py برای توسعه و prod.py برای محیط واقعی.
"""
import socket
from pathlib import Path

import environ

# BASE_DIR = ریشه پروژه (این فایل در config/settings/base.py است)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# بارگذاری متغیرهای محیطی از فایل .env در ریشه پروژه
env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_SECRET_KEY=(str, "unsafe-dev-secret-key-change-me"),
    DJANGO_ALLOWED_HOSTS=(list, ["*"]),
    CSRF_TRUSTED_ORIGINS=(list, []),
    SECURE_SSL_REDIRECT=(bool, False),
    CSRF_COOKIE_SECURE=(bool, False),
    SESSION_COOKIE_SECURE=(bool, False),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY: str = env("DJANGO_SECRET_KEY")


def _local_ip_addresses() -> list[str]:
    """Return the machine's non-loopback IPv4/IPv6 addresses (best effort)."""
    addresses: set[str] = set()
    for name in (socket.gethostname(), socket.getfqdn()):
        try:
            for info in socket.getaddrinfo(name, None, proto=socket.IPPROTO_TCP):
                addresses.add(info[4][0])
        except OSError:
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            # connect() on a UDP socket does not send any packet; it only asks
            # the OS which local address would be used for an outside route.
            sock.connect(("8.8.8.8", 80))
            addresses.add(sock.getsockname()[0])
    except OSError:
        pass
    return sorted(
        address for address in addresses if address and address not in {"127.0.0.1", "::1"}
    )


ALLOWED_HOSTS: list[str] = [
    host.strip() for host in env("DJANGO_ALLOWED_HOSTS") if host and host.strip()
]
# An empty DJANGO_ALLOWED_HOSTS (for example "DJANGO_ALLOWED_HOSTS=") would make
# every request fail with "Bad Request (400)". Fall back to allowing all hosts so
# installation on a LAN or a VPS always works out of the box.
if not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ["*"]

# Add the server's own LAN addresses automatically so the app is reachable from
# other devices even when the administrator configured an explicit host list.
if "*" not in ALLOWED_HOSTS:
    for _host in _local_ip_addresses():
        if _host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(_host)

# Trust the same hosts for CSRF so logins work when the site is opened through
# an IP address, a LAN hostname or a VPS domain.
CSRF_TRUSTED_ORIGINS: list[str] = env("CSRF_TRUSTED_ORIGINS")
if "*" not in ALLOWED_HOSTS:
    for _host in ALLOWED_HOSTS:
        for _scheme in ("http", "https"):
            _origin = f"{_scheme}://{_host}"
            if _origin not in CSRF_TRUSTED_ORIGINS:
                CSRF_TRUSTED_ORIGINS.append(_origin)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # پکیج‌های شخص ثالث
    "django_filters",
    # اپلیکیشن‌های پروژه
    "apps.accounts",
    "apps.tracking",
    "apps.dashboard",
    "apps.reports",
    "apps.biorhythm",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise برای سرو کردن فایل‌های استاتیک بدون دپندنسی خارجی
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    # تشخیص زبان از کشور IP (در نبود انتخاب دستی کاربر) — باید قبل از LocaleMiddleware باشد
    "apps.localization.geo.GeoLanguageMiddleware",
    # انتخاب زبان (فارسی/انگلیسی) از سشن یا کوکی django_language
    "django.middleware.locale.LocaleMiddleware",
    # ترجمهٔ خودکار متن‌های HTML در حالت انگلیسی (باید بعد از LocaleMiddleware باشد)
    "apps.localization.middleware.LocalizationMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # LANGUAGE_CODE / LANGUAGE_BIDI برای جهت و زبان صفحه
                "django.template.context_processors.i18n",
                # تاریخ/ساعت امروز برای ساعت سربرگ
                "apps.localization.context_processors.app_globals",
            ],
        },
    },
]

# پشتیبانی همزمان از SQLite (توسعه) و PostgreSQL (محیط واقعی) از طریق DATABASE_URL
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
    ),
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=0)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------
# بومی‌سازی — دو‌زبانه (فارسی پیش‌فرض / انگلیسی) و تاریخ تهران
# ---------------------------------------------------------------
LANGUAGE_CODE = "fa"
LANGUAGES = [
    ("fa", "Persian"),
    ("en", "English"),
]
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True
# زبان انتخابی در سشن و کوکی نگهداری می‌شود
LANGUAGE_COOKIE_NAME = "django_language"
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365
LOCALE_PATHS = [BASE_DIR / "locale"]
# انتخاب خودکار زبان بر اساس کشور IP (ایران → فارسی، غیرایران → انگلیسی)
GEO_LANGUAGE_ENABLED = env.bool("GEO_LANGUAGE_ENABLED", default=True)
GEO_LANGUAGE_IRAN = "fa"
GEO_LANGUAGE_OTHER = "en"
GEO_LANGUAGE_DEFAULT = "fa"

# ---------------------------------------------------------------
# Static / Media
# ---------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# ---------------------------------------------------------------
# امنیت
# ---------------------------------------------------------------
X_FRAME_OPTIONS = "DENY"
SECURE_SSL_REDIRECT = env("SECURE_SSL_REDIRECT")
CSRF_COOKIE_SECURE = env("CSRF_COOKIE_SECURE")
SESSION_COOKIE_SECURE = env("SESSION_COOKIE_SECURE")
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True

# ---------------------------------------------------------------
# احراز هویت
# ---------------------------------------------------------------
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/accounts/login/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
