"""
تابع‌های کمکی تاریخ شمسی (جلالی) — فقط سمت سرور.

- نمایش: از پکیج jdatetime برای تبدیل میلادی→شمسی استفاده می‌کنیم و ماه‌ها/ارقام فارسی تولید می‌شوند.
- ورودی فرم‌ها و فیلتر گزارش‌ها: jalali_to_gregorian و parse_jalali_* رشتهٔ «۱۴۰۳/۰۵/۱۲» را
  به تاریخ/دات‌تایم میلادیِ آگاه-به‌منطقه تبدیل می‌کنند (پایگاه داده همیشه میلادی می‌ماند).
- خطاهای تاریخ نامعتبر (مثلاً روز ۳۱ در ماه ۳۰ روزه) با پیام فارسی و دلیل دقیق پرتاب می‌شوند
  و در تمپلیت‌فلتر |jalali و |jalali_datetime هم قابل استفاده‌اند.
"""
from __future__ import annotations

import re
from datetime import date, datetime, time as dtime

import jdatetime
from django.utils import timezone

# نام ماه‌های شمسی
FA_MONTHS: dict[int, str] = {
    1: "فروردین",
    2: "اردیبهشت",
    3: "خرداد",
    4: "تیر",
    5: "مرداد",
    6: "شهریور",
    7: "مهر",
    8: "آبان",
    9: "آذر",
    10: "دی",
    11: "بهمن",
    12: "اسفند",
}

# نام روزهای هفته (ISO weekday: شنبه = 6)
FA_WEEKDAYS: dict[int, str] = {
    1: "دوشنبه",
    2: "سه‌شنبه",
    3: "چهارشنبه",
    4: "پنجشنبه",
    5: "جمعه",
    6: "شنبه",
    7: "یکشنبه",
}


def to_persian_digits(text: str) -> str:
    """تبدیل ارقام لاتین به ارقام فارسی برای نمایش روان‌تر."""
    table = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    return str(text).translate(table)


def _aware_local(value: datetime) -> datetime:
    """دات‌تایم‌های ناآگاه (بدون منطقه‌زمانی) را به وقت تهران فرض می‌کنیم."""
    if timezone.is_naive(value):
        return timezone.make_aware(value)
    return timezone.localtime(value)


def to_jalali(value: date | datetime) -> jdatetime.date:
    """تبدیل تاریخ/دیت‌تایم میلادی به jdatetime.date (به وقت تهران)."""
    if isinstance(value, datetime):
        value = timezone.localdate(_aware_local(value))
    return jdatetime.date.fromgregorian(date=value)


def jalali_date(value: date | datetime) -> str:
    """مثلاً: '۲۵ مهر ۱۴۰۴'"""
    if value is None:
        return "—"
    j = to_jalali(value)
    return to_persian_digits(f"{j.day} {FA_MONTHS[j.month]} {j.year}")


def jalali_datetime(value: datetime | date) -> str:
    """مثلاً: '۲۵ مهر ۱۴۰۴، ساعت ۱۴:۰۵' — ناآگاه‌ها به وقت تهران فرض می‌شوند؛
    اگر فقط date بدهند (مشابه birth_date) ساعت حذف می‌شود."""
    if value is None:
        return "—"
    if not isinstance(value, datetime):
        return jalali_date(value)
    local = _aware_local(value)
    j = to_jalali(local)
    hm = local.strftime("%H:%M")
    return to_persian_digits(f"{j.day} {FA_MONTHS[j.month]} {j.year}، ساعت {hm}")


def jalali_short(value: date | datetime) -> str:
    """برچسب کوتاه نمودارها: '۲۵ مهر'"""
    if value is None:
        return ""
    j = to_jalali(value)
    return to_persian_digits(f"{j.day} {FA_MONTHS[j.month]}")


def fa_weekday(value: date | datetime) -> str:
    """نام روز هفته."""
    d = value.date() if isinstance(value, datetime) else value
    return FA_WEEKDAYS.get(d.isoweekday(), "")


# ===========================================================================
# ورودی فرم‌ها و فیلترهای گزارش: شمسی → میلادی (پایگاه داده همیشه میلادی است)
# تنها محل پیاده‌سازی ورودی شمسی است؛ جاهای دیگر از همین توابع استفاده می‌کنند.
# ===========================================================================
_ARABIC_DIGIT_TABLE = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_FA_DIGIT_TABLE = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# «۱۴۰۳/۰۵/۱۲» یا «۱۴۰۳-۵-۱۲» (+ بخش اختیاری ساعت 14:05 یا 14:05:30 — جداکنندهٔ T یا فاصله)
_JALALI_RE = re.compile(
    r"^\s*(\d{3,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,2})"
    r"(?:\s*[Tt]?\s*(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?\s*$"
)


def to_latin_digits(value: str) -> str:
    """ارقام فارسی/عربی به لاتین — برای پارس کردن ورودی کاربر."""
    return str(value).translate(_ARABIC_DIGIT_TABLE)


def _fa_digits(number: int | str) -> str:
    """ارقام لاتین به فارسی — برای پیام‌های خطا."""
    return str(number).translate(_FA_DIGIT_TABLE)


def _is_leap_jalali(jy: int) -> bool:
    """کبیسه بودن سال شمسی."""
    return jdatetime.date(jy, 1, 1).isleap()


def _jalali_date_error(jy: int, jm: int, jd: int) -> str | None:
    """پیام خطای فارسی در صورت نامعتبر بودن اجزای تاریخ شمسی؛ وگرنه None."""
    if not (jdatetime.MINYEAR <= jy <= jdatetime.MAXYEAR):
        return f"سال باید بین {_fa_digits(jdatetime.MINYEAR)} و {_fa_digits(jdatetime.MAXYEAR)} باشد."
    if not (1 <= jm <= 12):
        return "ماه باید بین ۱ تا ۱۲ باشد."
    days_in_month = jdatetime.j_days_in_month[jm - 1]
    if jm == 12 and _is_leap_jalali(jy):
        days_in_month = 30
    if not (1 <= jd <= days_in_month):
        return f"ماه {FA_MONTHS[jm]} فقط {_fa_digits(days_in_month)} روز دارد؛ تاریخ واردشده نامعتبر است."
    return None


class JalaliParseError(ValueError):
    """خطای تاریخ/ساعت شمسی نامعتبر — پیام انسانی فارسی دارد ('raises ValueError')."""


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    """تبدیل اجزای تاریخ شمسی به date میلادی — با اعتبارسنجی و پیام خطای فارسی."""
    year, month, day = int(jy), int(jm), int(jd)
    invalid = _jalali_date_error(year, month, day)
    if invalid:
        raise JalaliParseError(invalid)
    return jdatetime.date(year, month, day).togregorian()


def parse_jalali(value: str, *, end_of_day: bool = False) -> date | datetime:
    """
    رشتهٔ تاریخ/ساعت شمسی («۱۴۰۳/۰۵/۱۲ ۱۴:۰۵»؛ ارقام فارسی هم) را به میلادی تبدیل می‌کند.

    - بدون جزء ساعت: خروجی date (یا اگر end_of_day=True، دات‌تایمِ ۲۳:۵۹:۵۹ برای فیلتر «تا تاریخ»).
    - سال بزرگ‌تر از ۱۶۰۰ به‌عنوان ورود میلادیِ پنجرهٔ مرورگر هم پذیرفته می‌شود.
    خطا: JalaliParseError با پیام فارسی.
    """
    if isinstance(value, (date, datetime)):
        return value  # قبلاً پاک‌سازی شده (مثلاً فراخوانی دوم)
    if value is None or str(value).strip() == "":
        raise JalaliParseError("تاریخ را وارد کنید؛ مثل ۱۴۰۳/۰۵/۱۲ یا ۱۴۰۳/۰۵/۱۲ ۱۴:۰۵")
    text = to_latin_digits(str(value)).strip()

    match = _JALALI_RE.match(text)
    if not match:
        raise JalaliParseError("قالب تاریخ نامعتبر است؛ مثل ۱۴۰۳/۰۵/۱۲ و برای ساعت ۱۴:۰۵")

    year, month, day, hour, minute, second = match.groups()
    year, month, day = int(year), int(month), int(day)

    if year > 1600:  # ورود میلادی از input مرورگر (اختیاری؛ کاربر عادی شمسی می‌نویسد)
        from django.utils.dateparse import parse_date as parse_iso

        gregorian = parse_iso(f"{year:04d}-{month:02d}-{day:02d}")
        if gregorian is None:
            raise JalaliParseError("تاریخ میلادی واردشده نامعتبر است.")
    else:
        gregorian = jalali_to_gregorian(year, month, day)

    if hour is None:
        if end_of_day and isinstance(gregorian, date):
            return timezone.make_aware(datetime.combine(gregorian, dtime(23, 59, 59)))
        return gregorian

    h, mi, se = int(hour), int(minute), int(second or 0)
    if not (0 <= h <= 23):
        raise JalaliParseError("ساعت باید بین ۰ تا ۲۳ باشد.")
    if not (0 <= mi <= 59):
        raise JalaliParseError("دقیقه باید بین ۰ تا ۵۹ باشد.")
    if not (0 <= se <= 59):
        raise JalaliParseError("ثانیه باید بین ۰ تا ۵۹ باشد.")
    return timezone.make_aware(datetime.combine(gregorian, dtime(h, mi, se)))


def parse_jalali_datetime(value: str) -> datetime:
    """مثل parse_jalali اما خروجی همیشه datetimeِ آگاه به وقت تهران (بدون ساعت → شروع روز)."""
    result = parse_jalali(value)
    if isinstance(result, datetime):
        return result
    return timezone.make_aware(datetime.combine(result, dtime.min))


def jalali_input_text(value: date | datetime | None, *, time_part: bool = True) -> str:
    """
    مقدار آماده برای داخل input تاریخ شمسی:
    «۱۴۰۴/۰۸/۱۹» یا «۱۴۰۴/۰۸/۱۹ ۱۴:۳۵» — round-trip با parse_jalali.
    """
    if value in (None, ""):
        return ""
    if time_part and isinstance(value, datetime):
        local = _aware_local(value)
        j = to_jalali(local)
        return to_persian_digits(f"{j.year}/{j.month:02}/{j.day:02} {local:%H:%M}")
    return jalali_input_date(value)


def jalali_input_date(value: date | datetime | None) -> str:
    """«۱۴۰۴/۰۸/۱۹» — فقط تاریخ شمسی برای input از نوع تاریخ."""
    if value in (None, ""):
        return ""
    j = to_jalali(value)
    return to_persian_digits(f"{j.year}/{j.month:02}/{j.day:02}")
