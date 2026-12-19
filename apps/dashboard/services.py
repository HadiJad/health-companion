"""
سرویس‌های داشبورد Health Companion:
- خلاصه امروز (کارتهای بالا)
- نمره سلامت ۰ تا ۱۰۰ (HealthScore)
- داده‌های JSON نمودارها (Chart.js سمت کلاینت داده را از اینجا می‌خواند)

اثرها هیچ‌جا ذخیره نمی‌شوند و هر بار محاسباتی تولید می‌شوند؛ تاریخ‌ها همه
به وقت تهران و برچسب‌ها شمسی هستند.
"""
from __future__ import annotations

from datetime import date, datetime, time as dtime, timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Avg, DecimalField, DurationField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.biorhythm.services import dashboard_biorhythm_data
from apps.localization.dates import local_short_date
from apps.localization.formatting import local_digits, local_number
from apps.localization.translations import tr
from apps.tracking.meal_plan_service import format_date_numeric, format_range, weekday_name
from apps.tracking.models import FoodIngredient, MealPlanFood

# --------------------------- تنظیمات فرمول نمره ---------------------------
# مجموع وزن اجزا = ۱۰۰
WEIGHT_WATER = 25          # آب
WEIGHT_SLEEP = 25          # خواب
WEIGHT_EXERCISE = 20       # ورزش
WEIGHT_STRESS = 15         # استرس (وارون)
WEIGHT_MEDICATION = 15     # دارو/مکمل

SLEEP_OK_MIN = 7.0         # ساعت خواب سالم: حداقل
SLEEP_OK_MAX = 9.0         # ساعت خواب سالم: حداکثر
EXERCISE_TARGET_MINUTES = 30.0  # هدف روزانه فعال بودن (دقیقه)
PENALTY_PER_SLEEP_HOUR = 30.0   # جریمه هر ساعت کم‌خوابی/پرخوابی


def _day_range(day: date) -> tuple[datetime, datetime]:
    """بازه زمانی آگاه از منطقه‌زمانی برای یک روز تقویمی به وقت تهران."""
    start = timezone.make_aware(datetime.combine(day, dtime.min))
    end = timezone.make_aware(datetime.combine(day + timedelta(days=1), dtime.min))
    return start, end


def _days_back(days: int, end_day: date | None = None) -> tuple[date, date]:
    """بسته بازه روزی برش آخر؛ شامل امروز است."""
    end = end_day or timezone.localdate()
    return end - timedelta(days=days - 1), end


def _fa(value: float, digits: int = 0) -> str:
    """عدد با ارقام زبان فعال (فارسی یا لاتین)."""
    return local_number(value, digits if digits else None)


# ---------------------------------------------------------------------------
# خلاصه امروز
# ---------------------------------------------------------------------------
def today_summary(user, day: date | None = None) -> dict[str, Any]:
    """کارتهای خلاصه داشبورد برای یک روز مشخص (پیش‌فرض امروز)."""
    day = day or timezone.localdate()
    start, end = _day_range(day)
    profile = getattr(user, "profile", None)

    water_ml = (
        user.water_logs.filter(logged_at__gte=start, logged_at__lt=end)
        .aggregate(total=Sum("amount_ml"))["total"]
        or 0
    )
    item_total = (
        FoodIngredient.objects.filter(
            food__user=user, food__logged_at__gte=start, food__logged_at__lt=end
        )
        .aggregate(
            total=Sum(
                F("amount_grams") * F("ingredient__calories_per_100g"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )["total"]
        or 0
    )
    calories = float(item_total) / 100.0

    span = ExpressionWrapper(F("end_time") - F("start_time"), output_field=DurationField())
    duration = (
        user.exercise_logs.filter(start_time__gte=start, start_time__lt=end)
        .annotate(span=span)
        .aggregate(total=Sum("span"))["total"]
    )
    exercise_minutes = int(duration.total_seconds() // 60) if duration else 0

    sleep_log = user.sleep_logs.order_by("-wake_time").first()
    sleep_hours = float(sleep_log.sleep_duration_hours) if sleep_log else None

    meds = user.supplement_logs.filter(
        Q(taken_at__gte=start, taken_at__lt=end)
        | Q(taken_at__isnull=True, created_at__gte=start, created_at__lt=end)
    )
    med_summary = {
        "taken": meds.filter(status="taken").count(),
        "skipped": meds.filter(status="skipped").count(),
        "pending": meds.filter(status="pending").count(),
    }

    return {
        "day": day,
        "water_ml": int(water_ml),
        "water_goal_ml": int(profile.daily_water_goal_ml) if profile else 2000,
        "calories": round(calories),
        "calorie_goal": int(profile.daily_calorie_goal) if profile else 2000,
        "exercise_minutes": exercise_minutes,
        "sleep_hours": sleep_hours,
        "meds": med_summary,
    }


# ---------------------------------------------------------------------------
# نمره سلامت (۰..۱۰۰)
# ---------------------------------------------------------------------------
def health_score(user, day: date | None = None) -> dict[str, Any]:
    """
    نمره سلامت روز — وزن‌ها در اثبات فرمول:
        score_total = Σ(component_score × component_weight) / Σ(weights)
    اجزای بدون داده از مقام خارج می‌شوند (وزن‌های باقی باز‌مقیاس می‌شوند)
    تا روزهای بدون برنامه دارو بی‌گناه صفر خورده نشوند.
    """
    summary = today_summary(user, day)
    components: list[dict[str, Any]] = []

    # ۱) آب — درصد پیشروی هدف (سقف ۱۰۰ تا زیاده‌روی جریمه نشود)
    goal = summary["water_goal_ml"] or 2000
    pct = min(100.0, summary["water_ml"] / goal * 100.0) if goal else 0.0
    components.append({
        "key": "water", "label": tr("آب"), "icon": "💧", "weight": WEIGHT_WATER,
        "score": round(pct), "value": f"{_fa(summary['water_ml'])} / {_fa(goal)} {tr('میلی‌لیتر')}",
        "status": "ok" if pct >= 80 else ("partial" if pct > 0 else "missing"),
    })

    # ۲) خواب — در بازه ۷..۹ ساعت کامل؛ خروج هر ساعت ۳۰ نمره جریمه
    hours = summary["sleep_hours"]
    if hours is None:
        sleep_score: float | None = 0.0
        sleep_value = tr("ثبت نشده")
        sleep_status = "missing"
    else:
        if SLEEP_OK_MIN <= hours <= SLEEP_OK_MAX:
            sleep_score = 100.0
        else:
            deviation = min(abs(hours - SLEEP_OK_MIN), abs(hours - SLEEP_OK_MAX))
            sleep_score = max(0.0, 100.0 - deviation * PENALTY_PER_SLEEP_HOUR)
        sleep_value = f"{_fa(hours, 1)} {tr('ساعت')}"
        sleep_status = "ok" if sleep_score >= 80 else "partial"
    components.append({
        "key": "sleep", "label": tr("خواب"), "icon": "🌙", "weight": WEIGHT_SLEEP,
        "score": round(sleep_score) if sleep_score is not None else None,
        "value": sleep_value, "status": sleep_status,
    })

    # ۳) ورزش — تا هدف ۳۰ دقیقه نسبتی؛ سقف ۱۰۰
    minutes = summary["exercise_minutes"]
    ex_score = min(100.0, minutes / EXERCISE_TARGET_MINUTES * 100.0)
    components.append({
        "key": "exercise", "label": tr("ورزش"), "icon": "🤸", "weight": WEIGHT_EXERCISE,
        "score": round(ex_score), "value": f"{_fa(minutes)} {tr('دقیقه')}",
        "status": "ok" if ex_score >= 80 else ("partial" if ex_score > 0 else "missing"),
    })

    # ۴) استرس — وارون: سطح ۱ → ۱۰۰ و سطح ۱۰ → ۰
    latest_stress = user.stress_logs.order_by("-logged_at").first()
    if latest_stress is None:
        stress_score, stress_value = None, tr("ثبت نشده")
    else:
        level = latest_stress.level
        stress_score = max(0.0, 100.0 - (level - 1) * 100.0 / 9.0)
        stress_value = f"{tr('سطح')} {_fa(level)} {tr('از ۱۰')}"
    components.append({
        "key": "stress", "label": tr("استرس"), "icon": "💠", "weight": WEIGHT_STRESS,
        "score": round(stress_score) if stress_score is not None else None,
        "value": stress_value,
        "status": ("ok" if stress_score and stress_score >= 70 else "partial") if stress_score is not None else "missing",
    })

    # ۵) دارو/مکمل — نسبت مصرف‌شده‌ها به وضعیت قطعی (مصرف/صرف‌نظر)
    med = summary["meds"]
    decided = med["taken"] + med["skipped"]
    if decided == 0:
        med_score, med_value = None, tr("امروز برنامه‌ای ثبت نشده")
    else:
        med_score = med["taken"] / decided * 100.0
        med_value = f"{_fa(med['taken'])} {tr('از')} {_fa(decided)} {tr('مصرف شد')}"
    components.append({
        "key": "medication", "label": tr("دارو و مکمل"), "icon": "💊", "weight": WEIGHT_MEDICATION,
        "score": round(med_score) if med_score is not None else None,
        "value": med_value,
        "status": "missing" if med_score is None else ("ok" if med_score >= 80 else "partial"),
    })

    scored = [c for c in components if c["score"] is not None]
    total = round(sum(c["score"] * c["weight"] for c in scored) / sum(c["weight"] for c in scored)) if scored else 0
    return {"total": max(0, min(100, total)), "components": components}


# ---------------------------------------------------------------------------
# داده‌های نمودارها
# ---------------------------------------------------------------------------
def _filled_days(days: int, end_day: date | None = None) -> list[date]:
    last, _ = _days_back(days, end_day)
    return [last + timedelta(days=i) for i in range(days)]


def weight_series(user, days: int = 30) -> dict[str, list]:
    """روند وزن و BMI در ۳۰ روز اخیر (فقط نقاط ثبت‌شده)."""
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    logs = (
        user.weight_logs.filter(measured_at__gte=_day_range(start)[0])
        .order_by("measured_at")
    )
    labels, weights, bmis = [], [], []
    for log in logs:
        labels.append(local_short_date(log.measured_at))
        weights.append(float(log.weight_kg))
        bmi = log.bmi
        bmis.append(float(bmi) if bmi is not None else None)
    return {"labels": labels, "weight": weights, "bmi": bmis}


def water_series(user, days: int = 7) -> dict[str, list]:
    """مجموع مصرف آب بر حسب روز."""
    end_day = timezone.localdate()
    start_day = _days_back(days, end_day)[0]
    start = _day_range(start_day)[0]
    end = _day_range(end_day)[1]
    rows = (
        user.water_logs.filter(logged_at__gte=start, logged_at__lt=end)
        .annotate(day=TruncDate("logged_at"))
        .values("day")
        .annotate(total=Sum("amount_ml"))
    )
    totals = {row["day"]: int(row["total"] or 0) for row in rows}
    labels, amounts = [], []
    for day in _filled_days(days, end_day):
        labels.append(local_short_date(day))
        amounts.append(totals.get(day, 0))
    return {"labels": labels, "amounts": amounts}


def sleep_series(user, days: int = 7) -> dict[str, list]:
    """مجموع ساعت خواب — بر اساس تاریخ بیداری."""
    end_day = timezone.localdate()
    start_day = _days_back(days, end_day)[0]
    start = _day_range(start_day)[0]
    end = _day_range(end_day)[1]
    span = ExpressionWrapper(F("wake_time") - F("bedtime"), output_field=DurationField())
    rows = (
        user.sleep_logs.filter(wake_time__gte=start, wake_time__lt=end)
        .annotate(span=span)
        .annotate(day=TruncDate("wake_time"))
        .values("day")
        .annotate(total=Sum("span"))
    )
    totals = {row["day"]: max(0.0, row["total"].total_seconds() / 3600.0) for row in rows if row["total"]}
    labels, hours = [], []
    for day in _filled_days(days, end_day):
        labels.append(local_short_date(day))
        hours.append(round(totals.get(day, 0.0), 1))
    return {"labels": labels, "hours": hours}


def exercise_series(user, days: int = 7) -> dict[str, list]:
    """دقیقه ورزش بر حسب روز (تاریخ شروع تمرین)."""
    end_day = timezone.localdate()
    start_day = _days_back(days, end_day)[0]
    start = _day_range(start_day)[0]
    end = _day_range(end_day)[1]
    span = ExpressionWrapper(F("end_time") - F("start_time"), output_field=DurationField())
    rows = (
        user.exercise_logs.filter(start_time__gte=start, start_time__lt=end)
        .annotate(span=span)
        .annotate(day=TruncDate("start_time"))
        .values("day")
        .annotate(total=Sum("span"))
    )
    totals = {row["day"]: max(0, int(row["total"].total_seconds() // 60)) for row in rows if row["total"]}
    labels, minutes = [], []
    for day in _filled_days(days, end_day):
        labels.append(local_short_date(day))
        minutes.append(totals.get(day, 0))
    return {"labels": labels, "minutes": minutes}


def stress_series(user, days: int = 7) -> dict[str, list]:
    """میانگین سطح استرس روزانه."""
    end_day = timezone.localdate()
    start_day = _days_back(days, end_day)[0]
    start = _day_range(start_day)[0]
    end = _day_range(end_day)[1]
    rows = (
        user.stress_logs.filter(logged_at__gte=start, logged_at__lt=end)
        .annotate(day=TruncDate("logged_at"))
        .values("day")
        .annotate(avg=Avg("level"))
    )
    levels = {row["day"]: round(float(row["avg"]), 1) for row in rows}
    labels, values = [], []
    for day in _filled_days(days, end_day):
        labels.append(local_short_date(day))
        values.append(levels.get(day, None))
    return {"labels": labels, "levels": values}


MEAL_PLAN_ICONS = {
    MealPlanFood.MealType.BREAKFAST: "🥞",
    MealPlanFood.MealType.LUNCH: "🍲",
    MealPlanFood.MealType.DINNER: "🍽️",
}


def today_meal_plan(user, day: date | None = None) -> dict[str, Any]:
    """خلاصهٔ برنامهٔ غذایی برای کارت داشبورد: وعده‌های امروز از برنامهٔ فعال."""
    day = day or timezone.localdate()
    active_plan = (
        user.meal_plans.filter(start_date__lte=day, end_date__gte=day)
        .order_by("-created_at")
        .first()
    )
    latest_plan = active_plan or user.meal_plans.first()

    meal_labels = {
        MealPlanFood.MealType.BREAKFAST: "صبحانه",
        MealPlanFood.MealType.LUNCH: "ناهار",
        MealPlanFood.MealType.DINNER: "شام",
    }
    entries: dict[str, str] = {}
    if active_plan is not None:
        entries = {
            entry.meal_type: entry.display_name
            for entry in active_plan.entries.filter(date=day).select_related("food")
        }
    meals = [
        {
            "key": meal_type,
            "icon": MEAL_PLAN_ICONS[meal_type],
            "label": tr(meal_labels[meal_type]),
            "name": entries.get(meal_type, "—"),
        }
        for meal_type in MEAL_PLAN_ICONS
    ]
    return {
        "has_plan": latest_plan is not None,
        "has_active": active_plan is not None,
        "plan": latest_plan,
        "plan_count": user.meal_plans.count() if latest_plan else 0,
        "title": tr(latest_plan.title) if latest_plan else "",
        "period": tr(latest_plan.get_period_type_display()) if latest_plan else "",
        "range": format_range(latest_plan.start_date, latest_plan.end_date) if latest_plan else "",
        "day_weekday": weekday_name(day),
        "day_date": format_date_numeric(day),
        "meals": meals,
    }


def meals_series(user, day: date | None = None) -> dict[str, list]:
    """توزیع کالری بین وعده‌ها برای یک روز (دونات نمودار)."""
    day = day or timezone.localdate()
    start, end = _day_range(day)
    items = FoodIngredient.objects.filter(food__user=user, food__logged_at__gte=start, food__logged_at__lt=end)
    by_meal = {
        "breakfast": 0.0, "lunch": 0.0, "dinner": 0.0, "snack": 0.0,
    }
    for item in items.select_related("food", "ingredient"):
        key = item.food.meal_type
        if key in by_meal:
            by_meal[key] += float(item.calories)
    labels = [tr("صبحانه"), tr("ناهار"), tr("شام"), tr("میان‌وعده")]
    return {"labels": labels, "calories": by_meal}


def dashboard_chart_data(user) -> dict:
    """پایلونه JSON کامل برای صفحه داشبورد."""
    return {
        "weight": weight_series(user, days=30),
        "water": water_series(user, days=7),
        "sleep": sleep_series(user, days=7),
        "exercise": exercise_series(user, days=7),
        "stress": stress_series(user, days=7),
        "meals": meals_series(user),
        "biorhythm": dashboard_biorhythm_data(user),
    }
