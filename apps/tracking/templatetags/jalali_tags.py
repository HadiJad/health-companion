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

register = template.Library()

register.filter("jalali", jalali_date)
register.filter("jalali_datetime", jalali_datetime)
register.filter("jalali_short", jalali_short)
register.filter("fa_digits", to_persian_digits)
register.filter("fa_weekday", fa_weekday)
# برای رِندر مقدار داخل input فرم (متقارن با پارسِ همان ماژول)
register.filter("jalali_input_text", jalali_input_text)
register.filter("jalali_input_date", jalali_input_date)
