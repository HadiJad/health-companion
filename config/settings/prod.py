"""تنظیمات محیط واقعی (پروڈاکشن)."""

from .base import *  # noqa

DEBUG = False

# فایل‌های استاتیک فشرده و با اثر انگشت (hash) — WhiteNoise
STORAGES["staticfiles"] = {  # type: ignore[index]
    "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
}

# ریدایرکت خودکار به HTTPS (با متغیر محیطی SECURE_SSL_REDIRECT قابل کنترل است)
PROXY_SSL_HEADER = None
# توجه: بازه‌های امنیتی SECURE_SSL_REDIRECT / SESSION_COOKIE_SECURE /
# CSRF_COOKIE_SECURE در base.py از .env خوانده می‌شوند و در دیپلوی فقط-HTTPS
# روی True تنظیم شوند (هشدارهای check --deploy مربوط به همین‌ها است).

