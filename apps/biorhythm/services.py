"""محاسبات پیشرفتهٔ بیوریتم — کاملاً محلی و آفلاین.

تعریف‌ها:
- چرخه‌های اصلی: فیزیکی (۲۳ روز)، عاطفی (۲۸ روز)، ذهنی (۳۳ روز)
- چرخه‌های فرعی: معنوی (۵۳)، آگاهی (۴۸)، زیبایی‌شناسی (۴۳)، شهودی (۳۸)
- میانگین: میانگین سه چرخهٔ اصلی

فرمول هر چرخه:
    value = sin(2π × days_since_birth / cycle_days) × 100
مقدارها بین ۱۰۰− تا ۱۰۰+ درصد هستند؛ میانگین سه چرخهٔ اصلی هم به همین شکل
محاسبه می‌شود. هیچ‌کدام از مقادیر در پایگاه داده ذخیره نمی‌شوند و همه در لحظه
بر اساس تاریخ تولد و تاریخ هدف محاسبه می‌شوند.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Iterable

from django.utils import timezone

from apps.localization.dates import local_date, local_short_date
from apps.localization.formatting import local_digits, local_number
from apps.localization.translations import tr

PRIMARY_KEYS: tuple[str, ...] = ("physical", "emotional", "intellectual")
SECONDARY_KEYS: tuple[str, ...] = ("spiritual", "awareness", "aesthetic", "intuitive")
AVERAGE_KEY = "average"
ALL_KEYS: tuple[str, ...] = PRIMARY_KEYS + SECONDARY_KEYS + (AVERAGE_KEY,)

PAST_DAYS = 30
DEFAULT_FUTURE_DAYS = 30
ALLOWED_FUTURE_DAYS: tuple[int, ...] = (30, 60, 90)


@dataclass(frozen=True)
class CycleDefinition:
    key: str
    days: int | None
    group: str
    icon: str
    color: str
    label: str
    description: str
    positive_advice: str
    negative_advice: str
    critical_advice: str


CYCLE_DEFINITIONS: tuple[CycleDefinition, ...] = (
    CycleDefinition(
        key="physical",
        days=23,
        group="primary",
        icon="🏃",
        color="#0d9488",
        label="فیزیکی",
        description=(
            "چرخهٔ فیزیکی ۲۳ روزه است و بر انرژی بدن، قدرت، استقامت، هماهنگی چشم و دست، "
            "سلامت جسمی و توانایی تحمل فعالیت‌های بدنی اثر می‌گذارد."
        ),
        positive_advice=(
            "انرژی و توان بدنی شما در نیمهٔ مثبت چرخه است؛ روز مناسبی برای ورزش، تمرین "
            "و فعالیت‌هایی است که به قدرت و استقامت نیاز دارند."
        ),
        negative_advice=(
            "توان بدنی در نیمهٔ منفی چرخه پایین‌تر است؛ تغذیهٔ سالم، خواب کافی، استراحت "
            "و پرهیز از فشار شدید بدنی را در اولویت بگذارید."
        ),
        critical_advice=(
            "امروز موج فیزیکی از خط صفر عبور می‌کند؛ فعالیت بدنی را با گرم‌کردن و آمادگی "
            "بیشتر انجام دهید و از تصمیم‌های ناگهانی دربارهٔ توان بدنی پرهیز کنید."
        ),
    ),
    CycleDefinition(
        key="emotional",
        days=28,
        group="primary",
        icon="❤️",
        color="#ef4444",
        label="عاطفی",
        description=(
            "چرخهٔ عاطفی ۲۸ روزه است (هم‌ریتم با چرخهٔ ماه) و بر ثبات هیجانی، احساسات، "
            "روابط، خلاقیت و گرایش به خوش‌بینی یا بدبینی اثر می‌گذارد."
        ),
        positive_advice=(
            "در نیمهٔ مثبت چرخهٔ عاطفی معمولاً گرم‌تر، خلاق‌تر و پذیراتر هستید؛ فرصت "
            "مناسبی برای ارتباط، همدلی و کارهای خلاقانه است."
        ),
        negative_advice=(
            "در نیمهٔ منفی ممکن است زودرنج‌تر یا محتاط‌تر شوید؛ شتاب‌زدگی در تصمیم‌ها و "
            "واکنش‌های احساسی را کنار بگذارید و با خود و دیگران مدارای بیشتری داشته باشید."
        ),
        critical_advice=(
            "امروز نقطهٔ عبور عاطفی از صفر است؛ احساسات ممکن است نوسان بیشتری داشته باشند. "
            "مکث کنید، تصمیم‌های مهم را به فردا موکول کنید و با گفت‌وگوی آرام شرایط را روشن نگه دارید."
        ),
    ),
    CycleDefinition(
        key="intellectual",
        days=33,
        group="primary",
        icon="🧠",
        color="#3b82f6",
        label="ذهنی",
        description=(
            "چرخهٔ ذهنی ۳۳ روزه است و با توانایی‌های فکری، حافظه، سرعت یادگیری، تمرکز، "
            "استدلال، دقت محاسبه و حل مسئله ارتباط دارد."
        ),
        positive_advice=(
            "در نیمهٔ مثبت چرخهٔ ذهنی، ذهن شما آماده‌تر است؛ زمان خوبی برای یادگیری مطالب "
            "تازه، تحلیل، برنامه‌ریزی و حل مسئله است."
        ),
        negative_advice=(
            "در نیمهٔ منفی ممکن است تمرکز و سرعت پردازش کمتر شود؛ کارهای پیچیده را به "
            "گام‌های کوچک‌تر تقسیم کنید، یادداشت بردارید و در محاسبات دقت بیشتری کنید."
        ),
        critical_advice=(
            "امروز موج ذهنی از صفر عبور می‌کند؛ برای کارهای حساس و محاسبات مهم بازبینی "
            "دوباره انجام دهید و در یادگیری مطالب جدید عجله نکنید."
        ),
    ),
    CycleDefinition(
        key="spiritual",
        days=53,
        group="secondary",
        icon="✨",
        color="#8b5cf6",
        label="معنوی",
        description=(
            "چرخهٔ معنوی ۵۳ روزه است و به حس معنا، آرامش درونی، تعادل روحی، تمرکز و "
            "ارتباط با ارزش‌های شخصی مربوط می‌شود."
        ),
        positive_advice=(
            "در نیمهٔ مثبت این چرخه، حس آرامش و معنا پررنگ‌تر است؛ زمان مناسبی برای "
            "مراقبه، مطالعهٔ عمیق، سپاس‌گزاری و بازبینی مسیر زندگی است."
        ),
        negative_advice=(
            "شاید کمی بی‌انگیزه‌تر یا پراکنده‌تر باشید؛ با سکوت، طبیعت، نیایش یا گفت‌وگو "
            "با فرد مورد اعتماد به بازیابی تعادل درونی کمک کنید."
        ),
        critical_advice=(
            "امروز نقطهٔ چرخش این چرخه است؛ به احساسات درونی و نیازهای معنوی خود توجه "
            "کنید و از تصمیم‌های عجولانه فاصله بگیرید."
        ),
    ),
    CycleDefinition(
        key="awareness",
        days=48,
        group="secondary",
        icon="👁️",
        color="#f59e0b",
        label="آگاهی",
        description=(
            "چرخهٔ آگاهی ۴۸ روزه است و بر خودآگاهی، توجه به لحظه، درک موقعیت، همدلی و "
            "شناخت نیازهای خود و دیگران تمرکز دارد."
        ),
        positive_advice=(
            "در نیمهٔ مثبت این چرخه، توجه و درک شما شفاف‌تر است؛ فرصت خوبی برای "
            "خودبازبینی، گفت‌وگوی صادقانه و تصمیم‌گیری آگاهانه است."
        ),
        negative_advice=(
            "ممکن است توجه شما به جزئیات کمتر شود یا راحت‌تر از نشانه‌ها غافل شوید؛ "
            "سرعت را کم کنید و قبل از واکنش، موقعیت را دوباره بسنجید."
        ),
        critical_advice=(
            "امروز این چرخه از خط صفر می‌گذرد؛ نسبت به احساسات و نشانه‌های محیطی حساس‌تر "
            "باشید و در تفسیر رفتار دیگران عجله نکنید."
        ),
    ),
    CycleDefinition(
        key="aesthetic",
        days=43,
        group="secondary",
        icon="🎨",
        color="#ec4899",
        label="زیبایی‌شناسی",
        description=(
            "چرخهٔ زیبایی‌شناسی ۴۳ روزه است و با حساسیت به زیبایی، ذوق هنری، خلاقیت "
            "بصری، تناسب و لذت بردن از هنر و طبیعت مرتبط است."
        ),
        positive_advice=(
            "در نیمهٔ مثبت این چرخه، ذوق و خلاقیت هنری شما پررنگ‌تر است؛ زمان مناسبی "
            "برای طراحی، عکاسی، موسیقی، چیدمان و آفرینش‌های زیبا است."
        ),
        negative_advice=(
            "ممکن است ذوق هنری کم‌رنگ‌تر شود یا زودتر از کارهای خلاقانه خسته شوید؛ به "
            "جای اجبار، با الهام‌گیری از آثار هنری و طبیعت ذهنتان را تازه کنید."
        ),
        critical_advice=(
            "امروز این چرخه از صفر عبور می‌کند؛ در کارهای هنری و سلیقه‌ای بازبینی "
            "بیشتری داشته باشید و نظر دیگران را هم بشنوید."
        ),
    ),
    CycleDefinition(
        key="intuitive",
        days=38,
        group="secondary",
        icon="🔮",
        color="#10b981",
        label="شهودی",
        description=(
            "چرخهٔ شهودی ۳۸ روزه است و به بصیرت درونی، حس ششم، تصمیم‌گیری سریع و درک "
            "ناگهانی موقعیت‌ها مربوط می‌شود."
        ),
        positive_advice=(
            "در نیمهٔ مثبت این چرخه، شهود و بصیرت شما فعال‌تر است؛ به جرقه‌های ذهنی "
            "توجه کنید، اما تصمیم نهایی را با بررسی منطقی همراه کنید."
        ),
        negative_advice=(
            "شاید حس درونی شما کم‌رنگ‌تر یا پراکنده‌تر باشد؛ برای تصمیم‌های مهم فقط به "
            "حدس اکتفا نکنید و از داده‌ها و مشورت دیگران هم استفاده کنید."
        ),
        critical_advice=(
            "امروز این چرخه از خط صفر می‌گذرد؛ برداشت‌های آنی ممکن است دقیق نباشند. "
            "مکث کنید و پیش از تصمیم‌گیری، اطلاعات را دوباره بررسی کنید."
        ),
    ),
    CycleDefinition(
        key=AVERAGE_KEY,
        days=None,
        group="average",
        icon="📊",
        color="#64748b",
        label="میانگین",
        description=(
            "چرخهٔ میانگین، میانگین سه چرخهٔ اصلی (فیزیکی، عاطفی و ذهنی) است و تصویری "
            "کلی از تعادل روزانهٔ شما ارائه می‌دهد."
        ),
        positive_advice=(
            "میانگین سه چرخهٔ اصلی مثبت است؛ نمای کلی روز شما متعادل و رو به بالا است. "
            "از این هماهنگی برای پیشبرد کارهای مهم استفاده کنید."
        ),
        negative_advice=(
            "میانگین سه چرخهٔ اصلی منفی است؛ نمای کلی روز نیازمند احتیاط و بازیابی است. "
            "انرژی را برای اولویت‌های اصلی نگه دارید."
        ),
        critical_advice=(
            "میانگین سه چرخهٔ اصلی نزدیک خط صفر است؛ امروز روز گذار و بازتنظیم است. "
            "تعادل بین کار، استراحت و احساسات را جدی بگیرید."
        ),
    ),
)

CYCLE_BY_KEY: dict[str, CycleDefinition] = {item.key: item for item in CYCLE_DEFINITIONS}

STATE_LABELS = {
    "positive": "مثبت",
    "negative": "منفی",
    "critical": "بحرانی",
}
DIRECTION_LABELS = {
    "ascending": "رو به افزایش",
    "descending": "رو به کاهش",
}
CRITICAL_DIRECTION_LABELS = {
    "ascending": "عبور صعودی از صفر",
    "descending": "عبور نزولی از صفر",
}
RELATION_LABELS = {
    "very_close": "بسیار نزدیک",
    "close": "نزدیک",
    "noticeable": "تفاوت محسوس",
    "large": "تفاوت زیاد",
    "opposite": "واگرایی شدید",
}

_EPS = 1e-9


# ---------------------------------------------------------------------------
# کمکی‌های قالب‌بندی
# ---------------------------------------------------------------------------
def _round1(value: float) -> float:
    rounded = round(float(value), 1)
    if abs(rounded) < 0.05:
        return 0.0
    return rounded


def format_percent(value: float | None, *, signed: bool = True, digits: int = 1) -> str:
    """نمایش درصد وابسته به زبان؛ مثلاً «+۴۲٫۵٪» یا «−۱۸٪»."""
    if value is None:
        return "—"
    rounded = _round1(value) if digits == 1 else round(float(value), digits)
    sign = ""
    if signed:
        if rounded > 0:
            sign = "+"
        elif rounded < 0:
            sign = "−"
    number = local_number(abs(rounded) if signed else rounded, digits)
    return f"{sign}{number}{tr('٪')}"


def format_score(value: float, digits: int = 0) -> str:
    """نمایش درصد شباهت/هم‌فازی بدون علامت."""
    rounded = round(float(value), digits)
    return f"{local_number(rounded, digits)}{tr('٪')}"


def days_since_birth(birth_date: date, target_date: date) -> int:
    """تعداد روزهای سپری‌شده از تولد تا تاریخ هدف."""
    return (target_date - birth_date).days


def _raw_cycle_for_definition(
    definition: CycleDefinition, birth_date: date, target_date: date
) -> float:
    if definition.key == AVERAGE_KEY:
        values = [
            _raw_cycle_for_definition(CYCLE_BY_KEY[key], birth_date, target_date)
            for key in PRIMARY_KEYS
        ]
        return sum(values) / len(values)
    days = days_since_birth(birth_date, target_date)
    return math.sin(math.tau * days / definition.days) * 100.0


def raw_cycle_value(key: str, birth_date: date, target_date: date) -> float:
    """مقدار خام (بدون گِرد کردن) یک چرخه برای تاریخ مشخص."""
    return _raw_cycle_for_definition(CYCLE_BY_KEY[key], birth_date, target_date)


# ---------------------------------------------------------------------------
# وضعیت روز، روز بحرانی و جهت موج
# ---------------------------------------------------------------------------
def _is_critical_day(prev_raw: float, raw: float, next_raw: float) -> bool:
    """
    تشخیص روز بحرانی (عبور موج از خط صفر) روی نمونه‌های روزانه.

    برای چرخه‌های فرد (مثل ۲۳)، نقطهٔ عبور بین دو روز می‌افتد؛ روزی که به صفر
    نزدیک‌تر است (و در تساوی روز قبل از عبور) به عنوان روز بحرانی انتخاب می‌شود
    تا برای هر عبور فقط یک روز علامت بخورد.
    """
    if abs(raw) <= _EPS:
        return True
    if (prev_raw < -_EPS and raw > _EPS) or (prev_raw > _EPS and raw < -_EPS):
        if abs(raw) < abs(prev_raw) - _EPS:
            return True
    if (raw < -_EPS and next_raw > _EPS) or (raw > _EPS and next_raw < -_EPS):
        if abs(raw) <= abs(next_raw) + _EPS:
            return True
    return False


def _wave_direction(
    prev_raw: float, raw: float, next_raw: float, *, critical: bool
) -> str:
    if critical:
        slope = next_raw - prev_raw
        if abs(slope) <= _EPS:
            slope = next_raw - raw
        return "ascending" if slope > 0 else "descending"
    delta = next_raw - raw
    if abs(delta) <= _EPS:
        delta = raw - prev_raw
    if abs(delta) <= _EPS:
        return "ascending" if raw >= 0 else "descending"
    return "ascending" if delta > 0 else "descending"


def cycle_day_info(key: str, birth_date: date, target_date: date) -> dict[str, Any]:
    """اطلاعات خام یک چرخه در یک روز (مقدار، وضعیت، جهت، روز چرخه)."""
    definition = CYCLE_BY_KEY[key]
    raw = _raw_cycle_for_definition(definition, birth_date, target_date)
    prev_raw = _raw_cycle_for_definition(definition, birth_date, target_date - timedelta(days=1))
    next_raw = _raw_cycle_for_definition(definition, birth_date, target_date + timedelta(days=1))
    critical = _is_critical_day(prev_raw, raw, next_raw)
    if critical:
        state = "critical"
    elif raw > 0:
        state = "positive"
    elif raw < 0:
        state = "negative"
    else:
        state = "critical"
    direction = _wave_direction(prev_raw, raw, next_raw, critical=critical)
    cycle_day = None
    if definition.days:
        cycle_day = (days_since_birth(birth_date, target_date) % definition.days) + 1
    value = _round1(raw)
    return {
        "key": key,
        "date": target_date,
        "raw": raw,
        "value": value,
        "critical": critical,
        "state": state,
        "direction": direction,
        "cycle_day": cycle_day,
    }


def present_cycle_info(info: dict[str, Any]) -> dict[str, Any]:
    """افزودن برچسب‌ها و متن‌های نمایشی وابسته به زبان به اطلاعات خام."""
    definition = CYCLE_BY_KEY[info["key"]]
    state = info["state"]
    critical = info["critical"]
    if critical:
        direction_label = tr(CRITICAL_DIRECTION_LABELS[info["direction"]])
    else:
        direction_label = tr(DIRECTION_LABELS[info["direction"]])
    if definition.days:
        cycle_day_text = tr("روز {day} از {days}").format(
            day=local_digits(info["cycle_day"]), days=local_digits(definition.days)
        )
        days_text = f"{local_digits(definition.days)} {tr('روز')}"
    else:
        cycle_day_text = tr("میانگین سه چرخه اصلی")
        days_text = tr("میانگین سه چرخه اصلی")
    return {
        **info,
        "date_display": local_date(info["date"]),
        "short_date": local_short_date(info["date"]),
        "value_text": format_percent(info["value"]),
        "state_label": tr(STATE_LABELS[state]),
        "direction_label": direction_label,
        "cycle_day_text": cycle_day_text,
        "days_text": days_text,
        "meter_pos": round(50 + (info["value"] / 2.0), 1),
    }


def _advice_for_state(definition: CycleDefinition, state: str) -> str:
    if state == "critical":
        return tr(definition.critical_advice)
    if state == "positive":
        return tr(definition.positive_advice)
    return tr(definition.negative_advice)


# ---------------------------------------------------------------------------
# بازهٔ تاریخ و گزینه‌های نمایش
# ---------------------------------------------------------------------------
def parse_future_days(value: Any) -> int:
    """تبدیل مقدار ورودی بازه به روزهای آیندهٔ مجاز (پیش‌فرض ۳۰)."""
    try:
        days = int(str(value).strip())
    except (TypeError, ValueError):
        return DEFAULT_FUTURE_DAYS
    return days if days in ALLOWED_FUTURE_DAYS else DEFAULT_FUTURE_DAYS


def range_bounds(future_days: int, today: date | None = None) -> tuple[date, date]:
    """بازهٔ نمودار: ۳۰ روز گذشته تا future_days روز آینده (شامل امروز)."""
    today = today or timezone.localdate()
    return today - timedelta(days=PAST_DAYS), today + timedelta(days=future_days)


def range_dates(start: date, end: date) -> list[date]:
    total = (end - start).days
    return [start + timedelta(days=offset) for offset in range(total + 1)]


def range_options() -> list[dict[str, str]]:
    return [
        {
            "value": "30",
            "label": tr("یک ماه گذشته تا یک ماه آینده (پیش‌فرض)"),
        },
        {
            "value": "60",
            "label": tr("یک ماه گذشته تا دو ماه آینده"),
        },
        {
            "value": "90",
            "label": tr("یک ماه گذشته تا سه ماه آینده"),
        },
    ]


def range_label(future_days: int) -> str:
    labels = {
        30: "یک ماه گذشته تا یک ماه آینده (پیش‌فرض)",
        60: "یک ماه گذشته تا دو ماه آینده",
        90: "یک ماه گذشته تا سه ماه آینده",
    }
    return tr(labels.get(future_days, labels[DEFAULT_FUTURE_DAYS]))


def cycle_options() -> list[dict[str, str]]:
    return [
        {"value": definition.key, "label": f"{definition.icon} {tr(definition.label)}"}
        for definition in CYCLE_DEFINITIONS
    ]


# ---------------------------------------------------------------------------
# سری‌های نمودار
# ---------------------------------------------------------------------------
def chart_series_for_keys(
    birth_date: date,
    cycle_keys: Iterable[str],
    start: date,
    end: date,
) -> dict[str, Any]:
    """دادهٔ آمادهٔ Chart.js برای چند چرخه در بازهٔ مشخص."""
    days = range_dates(start, end)
    labels = [local_short_date(day) for day in days]
    full_dates = [local_date(day) for day in days]
    datasets = []
    for key in cycle_keys:
        definition = CYCLE_BY_KEY[key]
        values = [
            _round1(_raw_cycle_for_definition(definition, birth_date, day))
            for day in days
        ]
        datasets.append(
            {
                "key": definition.key,
                "label": tr(definition.label),
                "icon": definition.icon,
                "color": definition.color,
                "data": values,
            }
        )
    return {
        "labels": labels,
        "full_dates": full_dates,
        "datasets": datasets,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }


# ---------------------------------------------------------------------------
# کارت‌های تحلیل و گزارش کامل کاربر
# ---------------------------------------------------------------------------
def _build_cycle_card(
    definition: CycleDefinition,
    birth_date: date,
    target_date: date,
    start: date,
    end: date,
) -> dict[str, Any]:
    days = range_dates(start, end)
    daily = [cycle_day_info(definition.key, birth_date, day) for day in days]
    today_raw = cycle_day_info(definition.key, birth_date, target_date)
    today = present_cycle_info(today_raw)

    min_info = min(daily, key=lambda item: item["raw"])
    max_info = max(daily, key=lambda item: item["raw"])
    critical_days = [item for item in daily if item["critical"]]
    upcoming = [item for item in critical_days if item["date"] >= target_date]
    next_critical_info = upcoming[0] if upcoming else None
    next_critical = None
    if next_critical_info is not None:
        presented = present_cycle_info(next_critical_info)
        next_critical = {
            "date": presented["date"],
            "date_display": presented["date_display"],
            "direction": presented["direction"],
            "direction_label": presented["direction_label"],
        }

    min_presented = present_cycle_info(min_info)
    max_presented = present_cycle_info(max_info)
    return {
        "key": definition.key,
        "label": tr(definition.label),
        "icon": definition.icon,
        "color": definition.color,
        "group": definition.group,
        "days": definition.days,
        "days_text": (
            f"{local_digits(definition.days)} {tr('روز')}"
            if definition.days
            else tr("میانگین سه چرخه اصلی")
        ),
        "description": tr(definition.description),
        "advice": _advice_for_state(definition, today["state"]),
        "today": today,
        "min": {
            "value": min_presented["value"],
            "value_text": min_presented["value_text"],
            "date": min_presented["date"],
            "date_display": min_presented["date_display"],
        },
        "max": {
            "value": max_presented["value"],
            "value_text": max_presented["value_text"],
            "date": max_presented["date"],
            "date_display": max_presented["date_display"],
        },
        "critical_count": len(critical_days),
        "critical_days": [
            {
                "date": item["date"],
                "date_display": local_date(item["date"]),
                "direction": item["direction"],
                "direction_label": (
                    tr(CRITICAL_DIRECTION_LABELS[item["direction"]])
                    if item["critical"]
                    else tr(DIRECTION_LABELS[item["direction"]])
                ),
            }
            for item in critical_days
        ],
        "next_critical": next_critical,
    }


def user_biorhythm_report(
    birth_date: date,
    *,
    target_date: date | None = None,
    future_days: int = DEFAULT_FUTURE_DAYS,
) -> dict[str, Any]:
    """گزارش کامل صفحهٔ بیوریتم: کارت‌ها، تحلیل کلی، بازه و دادهٔ نمودار."""
    today = target_date or timezone.localdate()
    future_days = parse_future_days(future_days)
    start, end = range_bounds(future_days, today)
    days = range_dates(start, end)

    cards = [
        _build_cycle_card(definition, birth_date, today, start, end)
        for definition in CYCLE_DEFINITIONS
    ]
    by_key = {card["key"]: card for card in cards}
    primary_cards = [by_key[key] for key in PRIMARY_KEYS]
    secondary_cards = [by_key[key] for key in SECONDARY_KEYS]
    average_card = by_key[AVERAGE_KEY]

    primary_states = [card["today"]["state"] for card in primary_cards]
    positive_count = primary_states.count("positive")
    negative_count = primary_states.count("negative")
    critical_count = primary_states.count("critical")
    average_today = average_card["today"]
    average_state = average_today["state"]

    if average_state == "positive":
        overall_guidance = tr(
            "روند کلی امروز رو به بالا و مساعد است؛ از این هماهنگی برای کارهای مهم و "
            "فعالیت‌های چالش‌برانگیز استفاده کنید."
        )
    elif average_state == "critical":
        overall_guidance = tr(
            "روند کلی امروز متعادل است؛ برنامه‌ها را با احتیاط پیش ببرید و به نشانه‌های "
            "بدن و احساسات خود توجه کنید."
        )
    else:
        overall_guidance = tr(
            "روند کلی امروز پایین‌تر از میانگین است؛ انرژی را برای اولویت‌های اصلی نگه "
            "دارید، استراحت کنید و از فشار بیش از حد پرهیز کنید."
        )

    strongest = max(primary_cards, key=lambda card: card["today"]["value"])
    weakest = min(primary_cards, key=lambda card: card["today"]["value"])
    overall = {
        "average_value_text": average_today["value_text"],
        "average_state": average_state,
        "average_state_label": average_today["state_label"],
        "positive_count": positive_count,
        "negative_count": negative_count,
        "critical_count": critical_count,
        "summary": tr(
            "امروز میانگین سه چرخهٔ اصلی {value} است: {positive} چرخه مثبت، {negative} "
            "چرخه منفی و {critical} چرخه در وضعیت بحرانی."
        ).format(
            value=average_today["value_text"],
            positive=local_digits(positive_count),
            negative=local_digits(negative_count),
            critical=local_digits(critical_count),
        ),
        "guidance": overall_guidance,
        "strongest_text": tr("قوی‌ترین چرخهٔ اصلی امروز: {cycle} ({value})").format(
            cycle=f"{strongest['icon']} {strongest['label']}",
            value=strongest["today"]["value_text"],
        ),
        "weakest_text": tr("ضعیف‌ترین چرخهٔ اصلی امروز: {cycle} ({value})").format(
            cycle=f"{weakest['icon']} {weakest['label']}",
            value=weakest["today"]["value_text"],
        ),
    }

    chart = chart_series_for_keys(birth_date, ALL_KEYS, start, end)
    return {
        "available": True,
        "birth_date": birth_date,
        "birth_date_display": local_date(birth_date),
        "target_date": today,
        "target_date_display": local_date(today),
        "range_start": start,
        "range_end": end,
        "range_start_display": local_date(start),
        "range_end_display": local_date(end),
        "range_display": f"{local_date(start)} – {local_date(end)}",
        "range_days": len(days),
        "future_days": future_days,
        "range_label": range_label(future_days),
        "cards": cards,
        "primary_cards": primary_cards,
        "secondary_cards": secondary_cards,
        "average_card": average_card,
        "overall": overall,
        "chart": chart,
    }


# ---------------------------------------------------------------------------
# مقایسه با شخص دیگر
# ---------------------------------------------------------------------------
def _relation_for(diff: float) -> str:
    magnitude = abs(diff)
    if magnitude <= 5:
        return "very_close"
    if magnitude <= 25:
        return "close"
    if magnitude <= 60:
        return "noticeable"
    if magnitude <= 120:
        return "large"
    return "opposite"


def phase_alignment(user_birth: date, other_birth: date, key: str) -> float:
    """
    هم‌فازی موج دو نفر در یک چرخه (۰ تا ۱۰۰٪).

    دو موج سینوسی با طول دورهٔ یکسان، اختلاف فاز ثابتی دارند؛ کسینوس اختلاف فاز
    میزان هم‌جهتی آن‌ها را می‌سنجد (تاریخ تولد یکسان = ۱۰۰٪).
    """
    if key == AVERAGE_KEY:
        values = [phase_alignment(user_birth, other_birth, primary) for primary in PRIMARY_KEYS]
        return round(sum(values) / len(values), 1)
    cycle_days = CYCLE_BY_KEY[key].days
    delta = math.tau * days_since_birth(user_birth, other_birth) / cycle_days
    return round((math.cos(delta) + 1.0) / 2.0 * 100.0, 1)


def _comparison_guidance(relation_key: str) -> str:
    if relation_key in ("very_close", "close"):
        return tr(
            "در این چرخه حال شما و شخص مقابل نزدیک است؛ می‌توانید انتظارات و "
            "برنامه‌های مشترک را هماهنگ کنید."
        )
    if relation_key == "noticeable":
        return tr(
            "تفاوت محسوس است؛ برای همراهی در این حوزه، زمان‌بندی و انتظارات را با هم "
            "مرور کنید و به تفاوت‌ها احترام بگذارید."
        )
    if relation_key == "large":
        return tr(
            "فاصلهٔ زیادی بین دو حالت وجود دارد؛ همدلی و شفاف‌سازی انتظارات می‌تواند "
            "از سوءتفاهم جلوگیری کند."
        )
    return tr(
        "دو نفر در این چرخه تقریباً در دو سوی مخالف موج قرار دارند؛ گفت‌وگو، صبر و "
        "در نظر گرفتن حال یکدیگر اهمیت بیشتری دارد."
    )


def compare_biorhythms(
    user_birth: date,
    other_birth: date,
    *,
    target_date: date | None = None,
    future_days: int = DEFAULT_FUTURE_DAYS,
    selected_cycle: str = "physical",
    other_name: str = "",
) -> dict[str, Any]:
    """تحلیل مقایسه‌ای کامل کاربر با شخص دیگر و دادهٔ نمودار مقایسه."""
    today = target_date or timezone.localdate()
    future_days = parse_future_days(future_days)
    start, end = range_bounds(future_days, today)
    days = range_dates(start, end)
    if selected_cycle not in CYCLE_BY_KEY:
        selected_cycle = "physical"
    other_label = other_name.strip() or tr("شخص مقابل")

    cards: list[dict[str, Any]] = []
    for definition in CYCLE_DEFINITIONS:
        key = definition.key
        user_today = present_cycle_info(cycle_day_info(key, user_birth, today))
        other_today = present_cycle_info(cycle_day_info(key, other_birth, today))
        diff = _round1(user_today["value"] - other_today["value"])
        relation_key = _relation_for(diff)
        opposite = (user_today["value"] * other_today["value"]) < 0

        user_raw = [_raw_cycle_for_definition(definition, user_birth, day) for day in days]
        other_raw = [_raw_cycle_for_definition(definition, other_birth, day) for day in days]
        mean_abs_diff = sum(abs(a - b) for a, b in zip(user_raw, other_raw)) / len(days)
        similarity = round(max(0.0, 100.0 - mean_abs_diff / 2.0), 1)
        alignment = phase_alignment(user_birth, other_birth, key)

        cards.append(
            {
                "key": key,
                "label": tr(definition.label),
                "icon": definition.icon,
                "color": definition.color,
                "group": definition.group,
                "description": tr(definition.description),
                "user": user_today,
                "other": other_today,
                "diff": diff,
                "diff_text": format_percent(diff),
                "relation_key": relation_key,
                "relation_label": tr(RELATION_LABELS[relation_key]),
                "opposite": opposite,
                "opposite_label": tr("فاز مخالف") if opposite else "",
                "similarity": similarity,
                "similarity_text": format_score(similarity, 0),
                "alignment": alignment,
                "alignment_text": format_score(alignment, 0),
            }
        )

    by_key = {card["key"]: card for card in cards}
    selected = by_key[selected_cycle]
    selected_definition = CYCLE_BY_KEY[selected_cycle]

    user_series = [
        _round1(_raw_cycle_for_definition(selected_definition, user_birth, day))
        for day in days
    ]
    other_series = [
        _round1(_raw_cycle_for_definition(selected_definition, other_birth, day))
        for day in days
    ]
    diff_series = [
        _round1(user_value - other_value)
        for user_value, other_value in zip(user_series, other_series)
    ]
    diff_colors = [
        "rgba(13, 148, 136, 0.50)" if diff_value >= 0 else "rgba(239, 68, 68, 0.50)"
        for diff_value in diff_series
    ]
    chart = {
        "labels": [local_short_date(day) for day in days],
        "full_dates": [local_date(day) for day in days],
        "user": {
            "label": tr("شما"),
            "data": user_series,
            "color": selected_definition.color,
        },
        "other": {
            "label": other_label,
            "data": other_series,
            "color": "#f97316",
        },
        "difference": {
            "label": tr("تفاوت (شما − شخص مقابل)"),
            "data": diff_series,
            "colors": diff_colors,
        },
        "cycle": selected_cycle,
        "cycle_label": selected["label"],
        "user_birth_display": local_date(user_birth),
        "other_birth_display": local_date(other_birth),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }

    seven_cards = [card for card in cards if card["key"] != AVERAGE_KEY]
    overall_alignment = round(
        sum(card["alignment"] for card in seven_cards) / len(seven_cards), 1
    )
    overall_similarity = round(
        sum(card["similarity"] for card in seven_cards) / len(seven_cards), 1
    )
    biggest = max(cards, key=lambda card: abs(card["diff"]))

    analysis = {
        "title": tr("تحلیل مقایسه‌ای چرخهٔ {cycle}").format(cycle=selected["label"]),
        "summary": tr(
            "امروز در چرخهٔ {cycle}، مقدار شما {user} و مقدار شخص مقابل {other} است؛ "
            "تفاوت {diff} ({relation})."
        ).format(
            cycle=selected["label"],
            user=selected["user"]["value_text"],
            other=selected["other"]["value_text"],
            diff=selected["diff_text"],
            relation=selected["relation_label"],
        ),
        "range": tr(
            "در بازهٔ انتخابی، میانگین شباهت عددی این چرخه {similarity} و هم‌فازی موج "
            "آن {alignment} است."
        ).format(
            similarity=selected["similarity_text"],
            alignment=selected["alignment_text"],
        ),
        "guidance": _comparison_guidance(selected["relation_key"]),
    }

    return {
        "available": True,
        "other_name": other_label,
        "other_birth_date": other_birth,
        "other_birth_display": local_date(other_birth),
        "user_birth_display": local_date(user_birth),
        "target_date": today,
        "target_date_display": local_date(today),
        "range_start": start,
        "range_end": end,
        "range_start_display": local_date(start),
        "range_end_display": local_date(end),
        "range_display": f"{local_date(start)} – {local_date(end)}",
        "range_days": len(days),
        "future_days": future_days,
        "range_label": range_label(future_days),
        "cards": cards,
        "selected_cycle": selected_cycle,
        "selected": selected,
        "chart": chart,
        "overall_alignment": overall_alignment,
        "overall_alignment_text": format_score(overall_alignment, 0),
        "overall_similarity": overall_similarity,
        "overall_similarity_text": format_score(overall_similarity, 0),
        "biggest": biggest,
        "analysis": analysis,
    }


# ---------------------------------------------------------------------------
# دادهٔ کارت داشبورد
# ---------------------------------------------------------------------------
def dashboard_biorhythm_data(user, target_date: date | None = None) -> dict[str, Any]:
    """دادهٔ سبک نمودار بیوریتم برای صفحهٔ اصلی (سه چرخهٔ اصلی، بازهٔ ±۳۰ روز)."""
    profile = getattr(user, "profile", None)
    birth_date = getattr(profile, "birth_date", None)
    if not birth_date:
        return {
            "available": False,
            "message": tr(
                "برای مشاهدهٔ نمودار بیوریتم، ابتدا تاریخ تولد خود را در پروفایل ثبت کنید."
            ),
        }

    today = target_date or timezone.localdate()
    start = today - timedelta(days=PAST_DAYS)
    end = today + timedelta(days=PAST_DAYS)
    chart = chart_series_for_keys(birth_date, PRIMARY_KEYS, start, end)
    today_items = []
    for key in PRIMARY_KEYS:
        definition = CYCLE_BY_KEY[key]
        info = present_cycle_info(cycle_day_info(key, birth_date, today))
        today_items.append(
            {
                "key": key,
                "label": tr(definition.label),
                "icon": definition.icon,
                "color": definition.color,
                "value": info["value"],
                "value_text": info["value_text"],
                "state": info["state"],
                "state_label": info["state_label"],
                "direction": info["direction"],
                "direction_label": info["direction_label"],
            }
        )
    return {
        "available": True,
        "birth_date_display": local_date(birth_date),
        "target_date_display": local_date(today),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "labels": chart["labels"],
        "full_dates": chart["full_dates"],
        "datasets": chart["datasets"],
        "today": today_items,
    }


# ---------------------------------------------------------------------------
# محتوای آموزشی صفحه
# ---------------------------------------------------------------------------
def education_content() -> list[dict[str, Any]]:
    """بخش‌های راهنمای کامل بیوریتم (همه با tr برای دو‌زبانه بودن)."""
    return [
        {
            "icon": "📖",
            "title": tr("بیوریتم چیست و چگونه محاسبه می‌شود؟"),
            "paragraphs": [
                tr(
                    "بیوریتم به معنای ریتم‌های زیستی، الگوهای تکرارشوندهٔ جسمی و روانی "
                    "انسان است. نظریهٔ رایج بیوریتم می‌گوید از لحظهٔ تولد، سه چرخهٔ اصلی "
                    "جسمی، عاطفی و ذهنی در قالب موج‌های سینوسی تکرار می‌شوند و هر چرخه "
                    "می‌تواند در نیمهٔ مثبت (انرژی و توان بیشتر) یا نیمهٔ منفی (نیاز به "
                    "بازیابی و احتیاط) باشد."
                ),
                tr(
                    "برای محاسبه، تعداد روزهای سپری‌شده از تاریخ تولد تا هر تاریخ محاسبه "
                    "می‌شود و مقدار هر چرخه با فرمول «سینوس(۲π × روزهای سپری‌شده ÷ طول "
                    "چرخه) × ۱۰۰» به دست می‌آید. نتیجه بین ۱۰۰− درصد تا ۱۰۰+ درصد است و "
                    "چرخهٔ میانگین از میانگین سه چرخهٔ اصلی محاسبه می‌شود."
                ),
            ],
        },
        {
            "icon": "🧩",
            "title": tr("چرخه‌های اصلی"),
            "paragraphs": [
                tr(
                    "چرخهٔ فیزیکی (۲۳ روز): انرژی بدن، قدرت، استقامت، هماهنگی و مقاومت "
                    "جسمی. در نیمهٔ مثبت برای ورزش و فعالیت‌های پرتحرک مناسب‌ترید؛ در "
                    "نیمهٔ منفی به تغذیه، خواب و استراحت بیشتر توجه کنید."
                ),
                tr(
                    "چرخهٔ عاطفی (۲۸ روز، هم‌ریتم با چرخهٔ ماه): ثبات هیجانی، روابط، "
                    "خلاقیت و احساسات. در نیمهٔ مثبت گرم‌تر و خلاق‌ترید و در نیمهٔ منفی "
                    "بهتر است از تصمیم‌های احساسی عجولانه پرهیز کنید."
                ),
                tr(
                    "چرخهٔ ذهنی (۳۳ روز): حافظه، تمرکز، سرعت یادگیری، استدلال و حل "
                    "مسئله. در نیمهٔ مثبت برای یادگیری و تحلیل مناسب‌ترید و در نیمهٔ "
                    "منفی کارهای پیچیده را به گام‌های کوچک‌تر تقسیم کنید."
                ),
            ],
        },
        {
            "icon": "✨",
            "title": tr("چرخه‌های فرعی و میانگین"),
            "paragraphs": [
                tr(
                    "چرخهٔ معنوی (۵۳ روز) به معنا، آرامش درونی و تعادل روحی؛ چرخهٔ آگاهی "
                    "(۴۸ روز) به خودآگاهی، توجه و درک موقعیت؛ چرخهٔ زیبایی‌شناسی (۴۳ روز) "
                    "به ذوق هنری، زیبایی و خلاقیت بصری؛ و چرخهٔ شهودی (۳۸ روز) به بصیرت "
                    "درونی و حس ششم مربوط است."
                ),
                tr(
                    "چرخهٔ میانگین، میانگین سه چرخهٔ اصلی است تا نمای کلی تعادل روزانه "
                    "را نشان دهد. این چرخه‌ها در کنار سه چرخهٔ اصلی برای تحلیل دقیق‌تر و "
                    "خودشناسی بیشتر نمایش داده می‌شوند."
                ),
            ],
        },
        {
            "icon": "📈",
            "title": tr("چگونه نمودار را بخوانیم؟"),
            "paragraphs": [
                tr(
                    "مقادیر بالای خط صفر (مثبت) یعنی ظرفیت و انرژی بیشتر و مقادیر زیر "
                    "خط صفر (منفی) یعنی نیاز به احتیاط و بازیابی. جهت موج مهم است: ۴۰+ "
                    "درصد در حال افزایش با ۴۰+ درصد در حال کاهش تجربهٔ متفاوتی دارد."
                ),
                tr(
                    "روز بحرانی روزی است که موج از خط صفر عبور می‌کند. عبور نزولی از "
                    "مثبت به منفی معمولاً حساس‌تر است و عبور صعودی آغاز دورهٔ بازیابی "
                    "انرژی است. اگر چند چرخهٔ اصلی هم‌زمان بحرانی باشند، آن روز اهمیت "
                    "بیشتری دارد."
                ),
                tr(
                    "کمینه و بیشینهٔ هر چرخه در بازهٔ انتخابی، کمترین و بیشترین مقدار "
                    "محاسبه‌شده برای تاریخ تولد شما در آن بازه است. این دو عدد نشان "
                    "می‌دهند در روزهای پیش رو تا چه اندازه به قلهٔ انرژی یا درهٔ افت "
                    "نزدیک می‌شوید."
                ),
            ],
        },
        {
            "icon": "🔁",
            "title": tr("مقایسه با شخص دیگر"),
            "paragraphs": [
                tr(
                    "در بخش مقایسه، تاریخ تولد شخص دیگری را وارد و ذخیره کنید. سامانه "
                    "برای هر دو نفر مقادیر چرخه‌ها را در همان بازه محاسبه می‌کند، نمودار "
                    "شما و شخص مقابل را روی هم می‌آورد و میله‌های تفاوت (شما منهای شخص "
                    "مقابل) را نشان می‌دهد."
                ),
                tr(
                    "شاخص «شباهت بازه» از روی میانگین اختلاف مطلق دو منحنی در طول بازه "
                    "و شاخص «هم‌فازی موج» از روی اختلاف فاز دو چرخه به دست می‌آید؛ عدد "
                    "۱۰۰٪ یعنی هم‌فازی کامل و عدد کمتر یعنی تفاوت بیشتر در آن چرخه."
                ),
                tr(
                    "این مقایسه برای درک تفاوت‌ها و هماهنگی بهتر در روابط، برنامه‌ریزی "
                    "مشترک و گفت‌وگو مفید است؛ نه برای قضاوت دربارهٔ افراد."
                ),
            ],
        },
        {
            "icon": "🧭",
            "title": tr("نکات عملی، تاریخچه و نگاه علمی"),
            "paragraphs": [
                tr(
                    "در روزهای مثبت از انرژی برای تمرین، یادگیری و کارهای مهم استفاده "
                    "کنید؛ در روزهای منفی استراحت، تغذیهٔ سالم و تقسیم کارها به گام‌های "
                    "کوچک را در اولویت بگذارید و در روزهای بحرانی تصمیم‌های مهم را با "
                    "تأمل و بازبینی بیشتری بگیرید."
                ),
                tr(
                    "تاریخچهٔ این ایده به مشاهدات کهن دربارهٔ ریتم‌های بدن (مانند تنفس، "
                    "ضربان قلب و چرخهٔ ماهانه) بازمی‌گردد؛ در قرن بیستم آلفرد تلچر "
                    "دربارهٔ الگوی ۳۳ روزهٔ ذهنی پژوهش کرد و ویلهلم فلیس و هرمان سوبودا "
                    "نظریهٔ چرخه‌های زیستی را صورت‌بندی کردند."
                ),
                tr(
                    "از نظر علمی، شواهد قابل‌اتکایی وجود ندارد که نشان دهد این چرخه‌ها "
                    "عملکرد واقعی انسان را پیش‌بینی می‌کنند. بنابراین بیوریتم را "
                    "به‌عنوان ابزاری برای خودشناسی، انگیزهٔ مثبت و مشاهدهٔ شخصی ببینید، "
                    "نه پیش‌بینی قطعی یا توصیهٔ پزشکی."
                ),
            ],
        },
        {
            "icon": "❓",
            "title": tr("پرسش‌های متداول"),
            "paragraphs": [
                tr(
                    "آیا برای استفاده به اینترنت نیاز است؟ خیر. همهٔ محاسبات و نمودارها "
                    "به‌صورت محلی و آفلاین انجام می‌شوند و اطلاعات شما در همین سامانه می‌ماند."
                ),
                tr(
                    "آیا می‌توانم چند تاریخ تولد را هم‌زمان مقایسه کنم؟ در این نسخه یک "
                    "تاریخ تولد مقایسه برای هر کاربر ذخیره می‌شود؛ می‌توانید آن را ویرایش "
                    "یا حذف کنید و تاریخ جدیدی ثبت کنید."
                ),
                tr(
                    "چرا بعضی روزها چند چرخه هم‌زمان بحرانی‌اند؟ چون طول چرخه‌ها متفاوت "
                    "است و گاهی نقاط عبور از صفر آن‌ها روی یک روز می‌افتند؛ این هم‌زمانی "
                    "در تحلیل با علامت بحرانی نمایش داده می‌شود."
                ),
                tr(
                    "اگر تاریخ تولد من درست نباشد چه؟ تاریخ تولد محاسبات را تغییر می‌دهد؛ "
                    "آن را از صفحهٔ پروفایل ویرایش کنید تا نمودارها و تحلیل‌ها به‌روز شوند."
                ),
            ],
        },
    ]
