"""
منطق ساخت برنامهٔ غذایی هفتگی/ماهانه/فصلی.

قواعد:
- تاریخ‌ها همیشه میلادی ذخیره می‌شوند؛ مرزهای هفته/ماه/فصل بر اساس تقویم شمسی
  محاسبه می‌شوند (هفته از شنبه شروع می‌شود).
- در هر هفته، هیچ نام غذایی در هیچ وعده‌ای (صبحانه، ناهار، شام) تکرار نمی‌شود؛
  یعنی هر ۲۱ وعدهٔ هفته (۷ روز × ۳ وعده) نام‌های مجزا دارند. برای این کار به
  حداقل ۲۱ غذای مجزا (۷ غذا برای هر وعده) نیاز است. اگر کمتر باشد، ناچار
  تکراری پیش می‌آید و هشدار برگردانده می‌شود.
- بین هفته‌های مختلف، ترتیب فهرست‌ها می‌چرخد تا تنوع بیشتری ایجاد شود و غذای
  شام آخرین روز هفته در اولین روز هفتهٔ بعد تکرار نشود.
"""
from __future__ import annotations

import calendar
from collections import Counter
from datetime import date, timedelta

import jdatetime
from django.db import transaction

from apps.jalali_utils import fa_weekday, jalali_input_date, jalali_to_gregorian, to_jalali
from apps.localization.dates import is_english, local_date
from apps.localization.formatting import local_digits

from .models import MealPlan, MealPlanEntry, MealPlanFood

MEAL_TYPES = (
    MealPlanFood.MealType.BREAKFAST,
    MealPlanFood.MealType.LUNCH,
    MealPlanFood.MealType.DINNER,
)

MEAL_LABELS = dict(MealPlanFood.MealType.choices)

PERIOD_TITLES = {
    MealPlan.PeriodType.WEEK: "برنامه غذایی هفتگی",
    MealPlan.PeriodType.MONTH: "برنامه غذایی ماهانه",
    MealPlan.PeriodType.SEASON: "برنامه غذایی فصلی",
    MealPlan.PeriodType.CUSTOM: "برنامه غذایی",
}

MIN_FOODS_PER_MEAL = 7
MIN_UNIQUE_FOODS = MIN_FOODS_PER_MEAL * len(MEAL_TYPES)  # ۲۱ غذای مجزا برای ۲۱ وعده

MAX_PLAN_DAYS = 366  # سقف ایمنی برای جلوگیری از ساخت رکوردهای بی‌شمار


class MealPlanError(ValueError):
    """خطای قابل نمایش به کاربر هنگام ساخت برنامهٔ غذایی."""


def week_start(day: date) -> date:
    """شنبهٔ همان هفته (هفتهٔ ایرانی از شنبه شروع می‌شود)."""
    # weekday(): دوشنبه=0 ... یکشنبه=6؛ شنبه=5
    offset = (day.weekday() - 5) % 7
    return day - timedelta(days=offset)


def format_date_numeric(day: date) -> str:
    """تاریخ عددی: شمسی با ارقام فارسی در فارسی، میلادی در انگلیسی."""
    if is_english():
        return day.strftime("%Y-%m-%d")
    return jalali_input_date(day)


def weekday_name(day: date) -> str:
    """نام روز هفته مطابق زبان فعال."""
    if is_english():
        return calendar.day_name[day.weekday()]
    return fa_weekday(day)


def format_range(start: date, end: date) -> str:
    """نمایش بازهٔ تاریخ برای عنوان‌ها و لیست برنامه‌ها."""
    separator = " – " if is_english() else " تا "
    return f"{format_date_numeric(start)}{separator}{format_date_numeric(end)}"


def _jalali_days_in_month(year: int, month: int) -> int:
    days = jdatetime.j_days_in_month[month - 1]
    if month == 12 and jdatetime.date(year, 1, 1).isleap():
        days = 30
    return days


def jalali_month_range(day: date) -> tuple[date, date]:
    """اول و آخر ماه شمسیِ شامل روز داده‌شده."""
    j = to_jalali(day)
    start = jalali_to_gregorian(j.year, j.month, 1)
    end = jalali_to_gregorian(j.year, j.month, _jalali_days_in_month(j.year, j.month))
    return start, end


def jalali_season_range(day: date) -> tuple[date, date]:
    """اول و آخر فصل شمسیِ شامل روز داده‌شده (بهار: ۱–۳، تابستان: ۴–۶، ...)."""
    j = to_jalali(day)
    start_month = ((j.month - 1) // 3) * 3 + 1
    end_month = start_month + 2
    start = jalali_to_gregorian(j.year, start_month, 1)
    end = jalali_to_gregorian(j.year, end_month, _jalali_days_in_month(j.year, end_month))
    return start, end


def period_range(
    period_type: str,
    anchor: date,
    end_date: date | None = None,
) -> tuple[date, date]:
    """بازهٔ میلادی برنامه را از نوع دوره و تاریخ مرجع برمی‌گرداند."""
    if period_type == MealPlan.PeriodType.WEEK:
        start = week_start(anchor)
        return start, start + timedelta(days=6)
    if period_type == MealPlan.PeriodType.MONTH:
        return jalali_month_range(anchor)
    if period_type == MealPlan.PeriodType.SEASON:
        return jalali_season_range(anchor)
    if period_type == MealPlan.PeriodType.CUSTOM:
        if end_date is None:
            raise MealPlanError("برای بازهٔ دلخواه، تاریخ پایان را وارد کنید.")
        if end_date < anchor:
            raise MealPlanError("تاریخ پایان نباید قبل از تاریخ شروع باشد.")
        return anchor, end_date
    raise MealPlanError("نوع برنامهٔ انتخابی نامعتبر است.")


def _rotate(items: list, shift: int) -> list:
    """چرخش چرخه‌ای فهرست برای تنوع بین هفته‌ها."""
    if not items:
        return []
    shift %= len(items)
    return items[shift:] + items[:shift]


def _assign_week_slots(slots: list[tuple[date, str]], pools: dict[str, list[str]]) -> dict[int, str]:
    """
    تخصیص نام غذا به وعده‌های یک هفته با شرط عدم تکرار نام در کل هفته.

    از الگوریتم تطابق دوبخشی (Kuhn) استفاده می‌شود: هر وعده باید از فهرست همان
    وعده انتخاب کند ولی هیچ نامی در دو وعده/دو روز تکرار نشود. اگر تطابق کامل
    ممکن نباشد (لیست‌ها کم یا خیلی هم‌پوشان باشند)، خانه‌های باقی‌مانده با
    کم‌تکرارترین گزینهٔ همان وعده پر می‌شوند.
    """
    match_to_slot: dict[str, int] = {}
    slot_to_name: dict[int, str] = {}

    def augment(slot_index: int, visited: set[str]) -> bool:
        _, meal_type = slots[slot_index]
        for name in pools[meal_type]:
            if name in visited:
                continue
            visited.add(name)
            existing_slot = match_to_slot.get(name)
            if existing_slot is None or augment(existing_slot, visited):
                match_to_slot[name] = slot_index
                slot_to_name[slot_index] = name
                return True
        return False

    for slot_index in range(len(slots)):
        augment(slot_index, set())

    # پر کردن خانه‌هایی که تطابق یکتا برایشان ممکن نبود (تکرار ناگزیر)
    usage = Counter(slot_to_name.values())
    for slot_index in range(len(slots)):
        if slot_index in slot_to_name:
            continue
        _, meal_type = slots[slot_index]
        pool = pools[meal_type]
        best_name = min(pool, key=lambda name: (usage[name], pool.index(name)))
        slot_to_name[slot_index] = best_name
        usage[best_name] += 1

    return slot_to_name


def _avoid_boundary_repeat(
    result: dict[tuple[date, str], str],
    week_days: list[date],
    pools: dict[str, list[str]],
    previous_last_dinner: str,
) -> None:
    """
    جلوگیری از تکرار شام آخرین روز هفتهٔ قبل در وعده‌های اولین روز هفتهٔ جدید
    (مثلاً شام املت دیشب، صبحانهٔ فردا املت نشود).
    """
    if not previous_last_dinner or not week_days:
        return
    first_day = week_days[0]
    used = set(result.values())
    for meal_type in MEAL_TYPES:
        key = (first_day, meal_type)
        if result.get(key) != previous_last_dinner:
            continue
        # جابه‌جایی با همان وعده در روز دیگر همان هفته (یکتایی هفته حفظ می‌شود)
        swapped = False
        for other_day in week_days[1:]:
            other_key = (other_day, meal_type)
            other_name = result.get(other_key)
            if other_name and other_name != previous_last_dinner:
                result[key], result[other_key] = other_name, result[key]
                swapped = True
                break
        if swapped:
            continue
        # در نبود روز دیگر، جایگزینی با غذایی که این هفته استفاده نشده است
        for name in pools[meal_type]:
            if name not in used:
                used.discard(result[key])
                result[key] = name
                used.add(name)
                break


def matching_is_complete(pools: dict[str, list[str]]) -> bool:
    """آیا برای یک هفتهٔ کامل ۷ روزه می‌توان ۲۱ وعدهٔ بدون تکرار چید؟"""
    slots = [
        (date(2000, 1, 1) + timedelta(days=day_offset), meal_type)
        for day_offset in range(7)
        for meal_type in MEAL_TYPES
    ]
    assignment = _assign_week_slots(slots, pools)
    return len(set(assignment.values())) == len(slots)


def generate_meal_plan(
    user,
    period_type: str,
    anchor: date,
    end_date: date | None = None,
) -> tuple[MealPlan, list[str]]:
    """
    ساخت برنامهٔ غذایی و ذخیرهٔ همهٔ وعده‌ها.

    خروجی: (برنامه، فهرست هشدارها). اگر یکی از وعده‌ها خالی باشد MealPlanError
    با پیام فارسی پرتاب می‌شود.
    """
    start, end = period_range(period_type, anchor, end_date)
    day_count = (end - start).days + 1
    if day_count > MAX_PLAN_DAYS:
        raise MealPlanError("بازهٔ انتخابی بیش از یک سال است؛ لطفاً بازهٔ کوتاه‌تری انتخاب کنید.")

    foods_by_meal: dict[str, list[MealPlanFood]] = {}
    for meal_type in MEAL_TYPES:
        items = list(
            user.meal_plan_foods.filter(meal_type=meal_type).order_by("name")
        )
        if not items:
            label = MEAL_LABELS[meal_type]
            raise MealPlanError(
                f"برای وعدهٔ «{label}» هیچ غذایی ثبت نکرده‌اید. ابتدا لیست غذاها را کامل کنید."
            )
        foods_by_meal[meal_type] = items

    pools_base = {
        meal_type: [food.name for food in foods_by_meal[meal_type]]
        for meal_type in MEAL_TYPES
    }
    food_lookup = {
        (meal_type, food.name): food
        for meal_type in MEAL_TYPES
        for food in foods_by_meal[meal_type]
    }
    unique_names = {name for pool in pools_base.values() for name in pool}

    warnings: list[str] = []
    for meal_type in MEAL_TYPES:
        count = len(foods_by_meal[meal_type])
        if count < MIN_FOODS_PER_MEAL:
            label = MEAL_LABELS[meal_type]
            warnings.append(
                f"برای وعدهٔ «{label}» فقط {local_digits(count)} غذا ثبت شده است؛ برای نداشتن "
                "غذای تکراری در طول هفته به حداقل ۷ غذای مجزا برای هر وعده و در مجموع ۲۱ "
                "غذای مجزا نیاز است."
            )
    if len(unique_names) < MIN_UNIQUE_FOODS:
        warnings.append(
            f"در مجموع {local_digits(len(unique_names))} غذای مجزا ثبت شده است؛ برای اینکه "
            "هیچ غذایی در طول هفته (در هیچ وعده‌ای) تکرار نشود به حداقل ۲۱ غذای مجزا نیاز است."
        )
    elif all(len(foods_by_meal[meal_type]) >= MIN_FOODS_PER_MEAL for meal_type in MEAL_TYPES):
        if not matching_is_complete(pools_base):
            warnings.append(
                "فهرست غذاهای وعده‌ها هم‌پوشانی زیادی دارد یا برای یک وعده کافی نیست؛ "
                "برای حذف کامل تکرار در هفته، غذاهای بیشتری برای وعده‌ها ثبت کنید."
            )

    with transaction.atomic():
        plan = MealPlan.objects.create(
            user=user,
            title=PERIOD_TITLES.get(period_type, "برنامه غذایی"),
            period_type=period_type,
            start_date=start,
            end_date=end,
        )
        entries: list[MealPlanEntry] = []
        cursor = week_start(start)
        week_index = 0
        previous_last_dinner: str | None = None
        while cursor <= end:
            week_end = cursor + timedelta(days=6)
            week_days: list[date] = []
            day = max(cursor, start)
            last = min(week_end, end)
            while day <= last:
                week_days.append(day)
                day += timedelta(days=1)

            rotated_pools = {
                meal_type: _rotate(
                    pools_base[meal_type], week_index * 3 + meal_index
                )
                for meal_index, meal_type in enumerate(MEAL_TYPES)
            }
            slots = [
                (day_item, meal_type)
                for day_item in week_days
                for meal_type in MEAL_TYPES
            ]
            slot_to_name = _assign_week_slots(slots, rotated_pools)
            result = {slots[idx]: name for idx, name in slot_to_name.items()}
            if previous_last_dinner:
                _avoid_boundary_repeat(result, week_days, rotated_pools, previous_last_dinner)

            for day_item in week_days:
                for meal_type in MEAL_TYPES:
                    name = result[(day_item, meal_type)]
                    entries.append(
                        MealPlanEntry(
                            plan=plan,
                            date=day_item,
                            meal_type=meal_type,
                            food=food_lookup[(meal_type, name)],
                            food_name=name,
                        )
                    )

            previous_last_dinner = result[
                (week_days[-1], MealPlanFood.MealType.DINNER)
            ]
            cursor += timedelta(days=7)
            week_index += 1
        MealPlanEntry.objects.bulk_create(entries)

    return plan, warnings


def plan_weeks(plan: MealPlan) -> list[dict]:
    """
    تقسیم روزهای برنامه به هفته‌های شنبه‌تا‌جمعه (بریده‌شده در مرزهای برنامه).

    هر هفته: {"index", "start", "end", "days": [{"date", "meals": {meal_type: name}}]}
    """
    lookup: dict[tuple[date, str], str] = {
        (entry.date, entry.meal_type): entry.display_name
        for entry in plan.entries.select_related("food")
    }
    weeks: list[dict] = []
    cursor = week_start(plan.start_date)
    index = 1
    while cursor <= plan.end_date:
        week_end = cursor + timedelta(days=6)
        day = max(cursor, plan.start_date)
        last = min(week_end, plan.end_date)
        days: list[dict] = []
        while day <= last:
            days.append(
                {
                    "date": day,
                    "meals": {
                        meal_type: lookup.get((day, meal_type), "—")
                        for meal_type in MEAL_TYPES
                    },
                }
            )
            day += timedelta(days=1)
        weeks.append(
            {
                "index": index,
                "start": max(cursor, plan.start_date),
                "end": last,
                "days": days,
            }
        )
        cursor += timedelta(days=7)
        index += 1
    return weeks


def weeks_display(plan: MealPlan, today: date | None = None) -> list[dict]:
    """
    ساخت ساختار آمادهٔ نمایش جدول برنامه (با تاریخ/روز هفتهٔ بومی‌سازی‌شده).

    هر هفته: {"index", "range_display", "days": [...]}؛ هر روز شامل نام روز،
    تاریخ عددی/بلند، پرچم امروز و نام سه وعده است.
    """
    weeks: list[dict] = []
    for week in plan_weeks(plan):
        days: list[dict] = []
        for item in week["days"]:
            day = item["date"]
            days.append(
                {
                    "date": day,
                    "weekday": weekday_name(day),
                    "date_numeric": format_date_numeric(day),
                    "date_long": local_date(day),
                    "is_today": day == today,
                    "breakfast": item["meals"][MealPlanFood.MealType.BREAKFAST],
                    "lunch": item["meals"][MealPlanFood.MealType.LUNCH],
                    "dinner": item["meals"][MealPlanFood.MealType.DINNER],
                }
            )
        weeks.append(
            {
                "index": week["index"],
                "range_display": format_range(week["start"], week["end"]),
                "days": days,
            }
        )
    return weeks
