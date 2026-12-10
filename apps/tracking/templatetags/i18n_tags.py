"""فیلترهای قالب برای ترجمه و ارقام/تاریخ وابسته به زبان."""
from django import template

from apps.localization.dates import local_date, local_datetime, local_short_date
from apps.localization.formatting import local_digits, local_number
from apps.localization.translations import translate

register = template.Library()


@register.filter(name="tr")
def tr_filter(value):
    """ترجمهٔ یک رشته (شامل الگوهای مرکب) در حالت انگلیسی."""
    from apps.localization.dates import is_english
    from apps.localization.middleware import _translate_value

    text = str(value)
    if not is_english():
        return text
    return _translate_value(text)


@register.filter(name="localdate")
def local_date_filter(value):
    return local_date(value)


@register.filter(name="localdatetime")
def local_datetime_filter(value):
    return local_datetime(value)


@register.filter(name="localshort")
def local_short_filter(value):
    return local_short_date(value)


@register.filter(name="localdigits")
def local_digits_filter(value):
    return local_digits(value)


@register.filter(name="localnumber")
def local_number_filter(value, digits=None):
    if digits in (None, ""):
        digits = None
    else:
        digits = int(digits)
    return local_number(value, digits)
