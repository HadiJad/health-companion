"""
تمپلیت‌فلترهای تاریخ شمسی — تنها نقطهٔ اتصال تمپلیت‌ها به ماژول مشترک apps.jalali_utils.

استفاده در تمپلیت:
    {% load jalali_tags %}
    {{ log.logged_at|jalali_datetime }}
    {{ profile.birth_date|jalali }}
    {{ value|fa_digits }}
هیچ تبدیل ad-hoc دیگری نباید در تمپلیت‌ها نوشته شود.
"""

from django import template

from apps.jalali_utils import (
    fa_weekday,
    jalali_date,
    jalali_datetime,
    jalali_input_date,
    jalali_input_text,
    jalali_short,
    to_persian_digits,
)
from apps.localization.dates import local_date, local_datetime, local_short_date
from apps.localization.formatting import local_digits

register = template.Library()

# فیلترهای |jalali و |jalali_datetime آگاه به زبان شده‌اند:
# فارسی → شمسی و انگلیسی → میلادی.
register.filter("jalali", local_date)
register.filter("jalali_datetime", local_datetime)
register.filter("jalali_short", local_short_date)
register.filter("fa_digits", local_digits)
register.filter("fa_weekday", fa_weekday)
# برای رِندر مقدار داخل input فرم (متقارن با پارسِ همان ماژول)
register.filter("jalali_input_text", jalali_input_text)
register.filter("jalali_input_date", jalali_input_date)

# دسترسی به توابع اصلی (برنامه‌نویسان قالب‌ها و آزمون‌ها)
register.filter("jalali_always", jalali_date)
register.filter("jalali_datetime_always", jalali_datetime)
register.filter("jalali_short_always", jalali_short)
register.filter("fa_digits_always", to_persian_digits)
