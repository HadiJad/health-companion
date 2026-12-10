"""
فیلدهای فرمِ تاریخ — مشترک بین فرم‌های ثبت سریع (tracking) و فیلترهای گزارش (reports).

قواعد:
- نمایش/خواندن وابسته به زبان: فارسی شمسی («۱۴۰۴/۰۸/۱۹ ۱۴:۳۵»)، انگلیسی میلادی
  («2026-12-10 14:35») — هر دو با تقویم بازشوندهٔ تاریخ+ساعت.
- تبدیل به میلادیِ آگاه-به-وقت تهران داخل clean() و قبل از هر کوئری/ذخیره
- تاریخ نامعتبر (مثلاً روز ۳۱ در ماه ۳۰ روزه) → خطای اعتبارسنجی فارسی
- نقطهٔ واحد پیاده‌سازی: منطق پارس در apps/jalali_utils است و اینجا فقط لایهٔ فرم است.
"""
from __future__ import annotations

from datetime import date, datetime

from django import forms
from django.utils import timezone

from apps.jalali_utils import JalaliParseError, parse_jalali


class JalaliDateTimeInput(forms.TextInput):
    """input متنی با نمایش شمسی (فارسی) یا میلادی (انگلیسی).

    در هر دو حالت یک ویجت بازشوندهٔ تاریخ + ساعت دارد:
    - فارسی: تقویم جلالی و مقدار «۱۴۰۴/۰۸/۱۹ ۱۴:۳۵»
    - انگلیسی: تقویم میلادی و مقدار «YYYY-MM-DD HH:MM»
    """

    def __init__(self, *, date_only: bool = False, **kwargs):
        self.date_only = date_only
        attrs = kwargs.pop("attrs", {})
        # ویژگی‌های ثابت؛ ویژگی‌های وابسته به زبان در get_context ساخته می‌شوند
        # تا ویجت مشترک بین درخواست‌ها در حالت انگلیسی/فارسی تداخل نکند.
        attrs.setdefault("class", "form-control")
        attrs.setdefault("dir", "ltr")
        attrs.setdefault("autocomplete", "off")
        attrs.setdefault("inputmode", "numeric")
        super().__init__(attrs, **kwargs)

    def _language_attrs(self) -> dict:
        """ویژگی‌های تازهٔ input بر اساس زبان فعال — بدون تغییر وضعیت مشترک ویجت."""
        from apps.localization.dates import is_english

        if is_english():
            attrs = {
                "class": "form-control gregorian-input",
                "data-gregorian-datepicker": "1",
                "data-picker-mode": "gregorian",
                "dir": "ltr",
                "placeholder": "YYYY-MM-DD" if self.date_only else "YYYY-MM-DD HH:MM",
            }
        else:
            attrs = {
                "class": "form-control jalali-input",
                "data-jalali-datepicker": "1",
                "data-picker-mode": "jalali",
                "dir": "ltr",
                "placeholder": (
                    "مثلاً ۱۴۰۴/۰۸/۱۹"
                    if self.date_only
                    else "مثلاً ۱۴۰۴/۰۸/۱۹ ۱۴:۳۵"
                ),
            }
        if self.date_only:
            attrs["data-date-only"] = "1"
        return attrs

    def get_context(self, name, value, attrs):
        # ویژگی‌های زبان روی attrs همین رندر اعمال می‌شوند (نه روی self.attrs).
        render_attrs = {**self._language_attrs(), **(attrs or {})}
        return super().get_context(name, value, render_attrs)

    def format_value(self, value):
        """نمایش وابسته به زبان: شمسی در فارسی، میلادی در انگلیسی."""
        from django.utils import timezone

        from apps.localization.dates import is_english
        from apps.jalali_utils import jalali_input_date, jalali_input_text

        if is_english():
            if value in (None, ""):
                return None
            if isinstance(value, datetime):
                local = timezone.localtime(value)
                return (
                    local.strftime("%Y-%m-%d")
                    if self.date_only
                    else local.strftime("%Y-%m-%d %H:%M")
                )
            return str(value)

        if value in (None, ""):
            return None
        if isinstance(value, (date, datetime)):
            return jalali_input_date(value) if self.date_only else jalali_input_text(value)
        return str(value)


class JalaliDateTimeField(forms.Field):
    """
    فیلد تاریخ/ساعت. در فارسی شمسی و در انگلیسی میلادی است.

    - خروجی همیشه datetimeِ آگاه-به-تهران است (بدون ساعت → شروع همان روز).
    - whole_day_end=True (برای فیلترهای «تا تاریخ»): بدون جزء ساعت → ۲۳:۵۹:۵۹
      تا کل روزِ پایانی در بازه بیاید.
    """

    widget = JalaliDateTimeInput
    default_error_messages = {"invalid": "تاریخ واردشده نامعتبر است."}

    def __init__(self, *, whole_day_end: bool = False, **kwargs):
        self.whole_day_end = whole_day_end
        super().__init__(**kwargs)

    def prepare_value(self, value):
        return value  # ویجت مقدار شمسی می‌سازد

    def _start_of_day(self, day: date) -> datetime:
        return timezone.make_aware(datetime.combine(day, datetime.min.time()))

    def to_python(self, value):
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return timezone.localtime(value)
        if isinstance(value, date):
            return self._start_of_day(value)
        try:
            result = parse_jalali(value, end_of_day=self.whole_day_end)
        except JalaliParseError as error:
            raise forms.ValidationError(str(error), code="invalid_jalali") from error
        if isinstance(result, date) and not isinstance(result, datetime):
            return self._start_of_day(result)
        return result


class JalaliDateField(JalaliDateTimeField):
    """فقط تاریخ («۱۴۰۴/۰۸/۱۹» در فارسی یا «2026-12-10» در انگلیسی)؛ برای birth_date و مانند آن."""

    widget = JalaliDateTimeInput(date_only=True)

    def to_python(self, value):
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return timezone.localdate(value)
        if isinstance(value, date):
            return value
        try:
            result = parse_jalali(value)
        except JalaliParseError as error:
            raise forms.ValidationError(str(error), code="invalid_jalali") from error
        return timezone.localdate(result) if isinstance(result, datetime) else result
