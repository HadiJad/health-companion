"""مقادیر مشترک همهٔ قالب‌ها: تاریخ/ساعت امروز و اطلاعات زبان."""
from __future__ import annotations

from django.utils import timezone, translation

from .dates import is_english, local_date, local_datetime
from .formatting import local_digits


def app_globals(request):
    now = timezone.localtime()
    language = translation.get_language() or "fa"
    return {
        "APP_LANG": language,
        "APP_IS_ENGLISH": is_english(),
        # نام برند وابسته به زبان: در فارسی «سلامت یار» و در انگلیسی Health Companion
        "APP_NAME": "Health Companion" if is_english() else "سلامت یار",
        "APP_TAGLINE": "Personal health tracker" if is_english() else "ردیاب جامع شخصی سلامت",
        # مقدار اولیه ساعت/تاریخ سربرگ؛ جاوااسکریپت هر ثانیه تازه‌اش می‌کند
        "CURRENT_DATE_DISPLAY": local_date(now),
        "CURRENT_TIME_DISPLAY": local_digits(now.strftime("%H:%M:%S")),
        "CURRENT_DATETIME_DISPLAY": local_datetime(now),
    }
