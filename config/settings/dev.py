"""تنظیمات مخصوص توسعه (پیش‌فرض manage.py)."""

from .base import *  # noqa

DEBUG = True

TEMPLATES[0]["OPTIONS"]["debug"] = True  # type: ignore[index]
