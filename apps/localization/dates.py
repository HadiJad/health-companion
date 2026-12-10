"""نمایش تاریخ و ساعت بر اساس زبان فعال.

- فارسی (`fa`): تاریخ شمسی جلالی با نام ماه فارسی و ارقام فارسی.
- انگلیسی (`en`): تاریخ میلادی با قالب زبان انگلیسی و ارقام لاتین.
"""
from __future__ import annotations

from datetime import date, datetime

from django.utils import formats, timezone, translation

from apps.jalali_utils import jalali_date, jalali_datetime, jalali_short


def is_english() -> bool:
    """آیا زبان فعال انگلیسی است؟"""
    language = (translation.get_language() or "fa").lower()
    return language.startswith("en")


def _localize(value: date | datetime) -> date | datetime:
    if isinstance(value, datetime):
        if timezone.is_naive(value):
            value = timezone.make_aware(value)
        return timezone.localtime(value)
    return value


def local_date(value: date | datetime | None) -> str:
    """تاریخ برای نمایش: شمسی در فارسی، میلادی در انگلیسی."""
    if value is None or value == "":
        return "—"
    local = _localize(value)
    if is_english():
        day = local.date() if isinstance(local, datetime) else local
        return formats.date_format(day, "DATE_FORMAT")
    return jalali_date(local)


def local_datetime(value: date | datetime | None) -> str:
    """تاریخ و ساعت برای نمایش: شمسی/میلادی + ساعت."""
    if value is None or value == "":
        return "—"
    local = _localize(value)
    if not isinstance(local, datetime):
        return local_date(local)
    if is_english():
        return formats.date_format(local, "DATETIME_FORMAT")
    return jalali_datetime(local)


def local_short_date(value: date | datetime | None) -> str:
    """برچسب کوتاه نمودارها: «۲۵ مهر» در فارسی و «Oct 17» در انگلیسی."""
    if value is None or value == "":
        return ""
    local = _localize(value)
    if is_english():
        day = local.date() if isinstance(local, datetime) else local
        return formats.date_format(day, "M j")
    return jalali_short(local)
