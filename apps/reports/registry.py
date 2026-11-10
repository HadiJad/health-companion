"""ثبت مشخصات گزارش‌ها — عنوان، FilterSet، ستون‌ها و query پایه."""

from __future__ import annotations

from typing import Callable, Any

from apps.jalali_utils import jalali_date, jalali_datetime, to_persian_digits
from apps.tracking.models import (
    ExerciseLog,
    FoodLog,
    Ingredient,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)

from .filters import (
    ExerciseReportFilter,
    FoodReportFilter,
    IngredientReportFilter,
    SleepReportFilter,
    StressReportFilter,
    SupplementReportFilter,
    WaterReportFilter,
    WeightReportFilter,
)


def _num(value: Any) -> Any:
    """قریب به واقع فرمت عدد با ارقام فارسی و حذف صفرهای بی‌فایده."""
    if value is None or value == "":
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    return to_persian_digits(text)


def _display(obj, attr: str) -> Any:
    """خواندن مقدار ستون: property هم پشتیبانی می‌شود."""
    value = obj
    for part in attr.split("__"):
        value = getattr(value, part)
    return value() if callable(value) else value


def _col(label: str, attr: str = "", fmt: str = "text", value=None) -> dict:
    """تعریف یک ستون جدول/CSV.

    fmt: text | number | jalali_date | jalali_datetime
    value (اختیاری): callable برای مقادیر محاسبه‌ای/متنی خاص.
    """
    return {"label": label, "attr": attr, "fmt": fmt, "value": value}


def _display_text(getter: Callable):
    return lambda obj: getter(obj)


REPORTS: dict[str, dict] = {
    "weight": {
        "title": "⚖️ گزارش وزن",
        "filter": WeightReportFilter,
        "qs": lambda user: WeightLog.objects.filter(user=user),
        "csv_name": "weight-log.csv",
        "columns": [
            _col("زمان", "measured_at", "jalali_datetime"),
            _col("وزن (کیلوگرم)", "weight_kg", "number"),
            _col("BMI", "bmi", "number"),
        ],
    },
    "water": {
        "title": "💧 گزارش آب",
        "filter": WaterReportFilter,
        "qs": lambda user: WaterLog.objects.filter(user=user),
        "csv_name": "water-log.csv",
        "columns": [
            _col("زمان", "logged_at", "jalali_datetime"),
            _col("مقدار (میلی‌لیتر)", "amount_ml", "number"),
        ],
    },
    "food": {
        "title": "🍲 گزارش غذا",
        "filter": FoodReportFilter,
        "qs": lambda user: FoodLog.objects.filter(user=user).prefetch_related("items__ingredient"),
        "csv_name": "food-log.csv",
        "columns": [
            _col("زمان", "logged_at", "jalali_datetime"),
            _col("وعده", value=lambda o: o.get_meal_type_display()),
            _col("عنوان", "title"),
            _col("کالری کل (کیلوکالری)", value=lambda o: _num(o.total_calories)),
            _col("مواد", value=lambda o: "، ".join(item.ingredient.name for item in o.items.all()) or "—"),
            _col("مکان", "location"),
        ],
    },
    "exercise": {
        "title": "🏃 گزارش ورزش",
        "filter": ExerciseReportFilter,
        "qs": lambda user: ExerciseLog.objects.filter(user=user),
        "csv_name": "exercise-log.csv",
        "columns": [
            _col("شروع", "start_time", "jalali_datetime"),
            _col("نوع", value=lambda o: o.get_exercise_type_display()),
            _col("شدت", value=lambda o: o.get_intensity_display()),
            _col("مدت (دقیقه)", value=lambda o: _num(o.duration_minutes)),
            _col("کالری (کیلوکالری)", value=lambda o: _num(o.calories_burned)),
            _col("مکان", "location"),
        ],
    },
    "sleep": {
        "title": "🌙 گزارش خواب",
        "filter": SleepReportFilter,
        "qs": lambda user: SleepLog.objects.filter(user=user),
        "csv_name": "sleep-log.csv",
        "columns": [
            _col("خوابیدن", "bedtime", "jalali_datetime"),
            _col("بیداری", "wake_time", "jalali_datetime"),
            _col("مدت (ساعت)", value=lambda o: _num(float(o.sleep_duration_hours))),
            _col("کیفیت", value=lambda o: o.get_quality_display()),
        ],
    },
    "supplement": {
        "title": "💊 گزارش دارو/مکمل",
        "filter": SupplementReportFilter,
        "qs": lambda user: SupplementLog.objects.filter(user=user),
        "csv_name": "supplement-log.csv",
        "columns": [
            _col("نام", "name"),
            _col("نوع", value=lambda o: o.get_kind_display()),
            _col("دوز", value=lambda o: f"{to_persian_digits(o.dosage)} {o.get_unit_display()}"),
            _col("زمان‌بندی", value=lambda o: to_persian_digits(o.scheduled_time.strftime("%H:%M")) if o.scheduled_time else "—"),
            _col("وضعیت", value=lambda o: o.get_status_display()),
            _col("مصرف واقعی", "taken_at", "jalali_datetime"),
        ],
    },
    "stress": {
        "title": "🧠 گزارش استرس",
        "filter": StressReportFilter,
        "qs": lambda user: StressLog.objects.filter(user=user),
        "csv_name": "stress-log.csv",
        "columns": [
            _col("زمان", "logged_at", "jalali_datetime"),
            _col("سطح (۱..۱۰)", "level", "number"),
            _col("یادداشت", "note"),
        ],
    },
    "ingredient": {
        "title": "🥗 مواد غذایی (کتابخانه)",
        "filter": IngredientReportFilter,
        "qs": lambda user: Ingredient.objects.all(),
        "csv_name": "ingredients.csv",
        "columns": [
            _col("نام", "name"),
            _col("کالری/۱۰۰گرم", "calories_per_100g", "number"),
            _col("پروتئین (گرم)", "protein_g", "number"),
            _col("کربوهیدرات (گرم)", "carbs_g", "number"),
            _col("چربی (گرم)", "fat_g", "number"),
        ],
    },
}


def format_cell(value: Any, fmt: str) -> str | int:
    """فرمت مقدار یک سلول بر اساس نوع ستون."""
    if value is None or value == "":
        return "—"
    if fmt == "number":
        return _num(value)
    if fmt == "jalali_datetime":
        return jalali_datetime(value)
    if fmt == "jalali_date":
        return jalali_date(value)
    return str(value)
