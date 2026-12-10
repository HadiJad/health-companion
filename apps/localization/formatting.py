"""ارقام و اعداد وابسته به زبان.

در فارسی ارقام به صورت ۰۱۲۳۴۵۶۷۸۹ و در انگلیسی لاتین نمایش داده می‌شوند.
"""
from __future__ import annotations

from apps.jalali_utils import to_persian_digits

from .dates import is_english


def local_digits(value) -> str:
    """ارقام را مطابق زبان فعال تبدیل می‌کند."""
    text = str(value)
    return text if is_english() else to_persian_digits(text)


def local_number(value, digits: int | None = None) -> str:
    """عدد با تعداد رقم اعشار مشخص (بدون صفرهای بی‌فایده) و ارقام زبان فعال.

    `digits=None` یعنی مقدار را دست‌نخورده (مثل عدد صحیح) نگه دار.
    """
    if value is None or value == "":
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if digits is None:
        text = f"{number:.10f}".rstrip("0").rstrip(".")
        if text in ("", "-0"):
            text = "0"
    else:
        text = f"{number:.{digits}f}"
        if "." in text:
            text = text.rstrip("0").rstrip(".")
    return local_digits(text)
