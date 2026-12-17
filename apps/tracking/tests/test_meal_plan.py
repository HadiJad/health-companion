"""تست‌های بخش برنامه غذایی: سرویس تولید جدول، فرم‌ها و ویوها."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.jalali_utils import jalali_to_gregorian, to_jalali
from apps.tracking.meal_plan_service import (
    MEAL_TYPES,
    MealPlanError,
    generate_meal_plan,
    jalali_month_range,
    jalali_season_range,
    period_range,
    plan_weeks,
    week_start,
)
from apps.tracking.models import MealPlan, MealPlanEntry, MealPlanFood

User = get_user_model()


def add_foods(user, count: int, prefix: str = "غذا") -> None:
    """افزودن count غذا برای هر سه وعده."""
    for meal_type in MEAL_TYPES:
        MealPlanFood.objects.bulk_create(
            [
                MealPlanFood(
                    user=user,
                    meal_type=meal_type,
                    name=f"{prefix} {meal_type} {index}",
                )
                for index in range(1, count + 1)
            ]
        )


def flash_messages(response) -> list[str]:
    return [str(message) for message in messages.get_messages(response.wsgi_request)]


class MealPlanServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("mealuser", password="a-strong-pass-123")
        self.other = User.objects.create_user("mealother", password="a-strong-pass-123")

    def test_week_start_is_saturday(self):
        sunday = date(2026, 12, 20)  # یکشنبه
        saturday = week_start(sunday)
        self.assertEqual(saturday, date(2026, 12, 19))
        self.assertEqual(saturday.isoweekday(), 6)  # شنبه
        self.assertEqual(week_start(saturday), saturday)

    def test_jalali_month_range(self):
        anchor = date(2026, 12, 20)  # ۱۴۰۵/۰۹/۲۹
        start, end = jalali_month_range(anchor)
        self.assertEqual(to_jalali(start), to_jalali(jalali_to_gregorian(1405, 9, 1)))
        self.assertEqual(to_jalali(end), to_jalali(jalali_to_gregorian(1405, 9, 30)))

    def test_jalali_season_range(self):
        anchor = jalali_to_gregorian(1405, 8, 15)  # پاییز
        start, end = jalali_season_range(anchor)
        self.assertEqual(start, jalali_to_gregorian(1405, 7, 1))
        self.assertEqual(end, jalali_to_gregorian(1405, 9, 30))

        winter_start, winter_end = jalali_season_range(jalali_to_gregorian(1405, 11, 3))
        self.assertEqual(winter_start, jalali_to_gregorian(1405, 10, 1))
        self.assertEqual(to_jalali(winter_end).month, 12)

    def test_custom_period_range_validation(self):
        with self.assertRaises(MealPlanError):
            period_range(MealPlan.PeriodType.CUSTOM, date(2026, 12, 20), None)
        with self.assertRaises(MealPlanError):
            period_range(
                MealPlan.PeriodType.CUSTOM,
                date(2026, 12, 20),
                date(2026, 12, 19),
            )
        start, end = period_range(
            MealPlan.PeriodType.CUSTOM,
            date(2026, 12, 20),
            date(2026, 12, 25),
        )
        self.assertEqual((start, end), (date(2026, 12, 20), date(2026, 12, 25)))

    def test_week_plan_has_no_repeat_within_week(self):
        add_foods(self.user, 7)
        anchor = date(2026, 12, 20)  # یکشنبه
        plan, warnings = generate_meal_plan(self.user, MealPlan.PeriodType.WEEK, anchor)
        self.assertEqual(warnings, [])
        self.assertEqual(plan.start_date, date(2026, 12, 19))  # شنبه
        self.assertEqual(plan.end_date, date(2026, 12, 25))    # جمعه
        entries = list(plan.entries.all())
        self.assertEqual(len(entries), 7 * 3)
        for meal_type in MEAL_TYPES:
            names = [entry.food_name for entry in entries if entry.meal_type == meal_type]
            self.assertEqual(len(names), 7)
            self.assertEqual(len(set(names)), 7)
        # هیچ غذایی در کل هفته (در هیچ وعده‌ای) تکرار نشده است
        self.assertEqual(len({entry.food_name for entry in entries}), 21)
        self.assertEqual(
            {entry.date for entry in entries},
            {date(2026, 12, 19) + timedelta(days=offset) for offset in range(7)},
        )

    def test_month_plan_covers_all_weeks_without_repeats(self):
        add_foods(self.user, 8)
        anchor = jalali_to_gregorian(1405, 9, 15)
        plan, warnings = generate_meal_plan(self.user, MealPlan.PeriodType.MONTH, anchor)
        self.assertEqual(warnings, [])
        self.assertEqual(plan.start_date, jalali_to_gregorian(1405, 9, 1))
        self.assertEqual(plan.end_date, jalali_to_gregorian(1405, 9, 30))
        self.assertEqual(plan.day_count, 30)
        entries = list(plan.entries.all())
        self.assertEqual(len(entries), 30 * 3)

        grouped: dict[date, list[str]] = defaultdict(list)
        for entry in entries:
            grouped[week_start(entry.date)].append(entry.food_name)
        for names in grouped.values():
            self.assertEqual(len(names), len(set(names)))
            self.assertLessEqual(len(names), 21)

        weeks = plan_weeks(plan)
        self.assertEqual(sum(len(week["days"]) for week in weeks), 30)

    def test_season_plan_covers_all_weeks_without_repeats(self):
        add_foods(self.user, 9)
        anchor = jalali_to_gregorian(1405, 7, 10)
        plan, warnings = generate_meal_plan(self.user, MealPlan.PeriodType.SEASON, anchor)
        self.assertEqual(warnings, [])
        self.assertEqual(plan.start_date, jalali_to_gregorian(1405, 7, 1))
        self.assertEqual(plan.end_date, jalali_to_gregorian(1405, 9, 30))
        entries = list(plan.entries.all())
        self.assertEqual(len(entries), plan.day_count * 3)

        grouped: dict[date, list[str]] = defaultdict(list)
        for entry in entries:
            grouped[week_start(entry.date)].append(entry.food_name)
        for names in grouped.values():
            self.assertEqual(len(names), len(set(names)))

    def test_same_food_across_meals_appears_only_once_in_week(self):
        """غذایی مثل املت که در چند وعده است، در کل هفته فقط یک بار پیشنهاد می‌شود."""
        MealPlanFood.objects.bulk_create(
            [
                MealPlanFood(user=self.user, meal_type="breakfast", name="املت"),
                *[
                    MealPlanFood(
                        user=self.user, meal_type="breakfast", name=f"صبحانه {i}"
                    )
                    for i in range(2, 9)
                ],
                *[
                    MealPlanFood(user=self.user, meal_type="lunch", name=f"ناهار {i}")
                    for i in range(1, 9)
                ],
                MealPlanFood(user=self.user, meal_type="dinner", name="املت"),
                *[
                    MealPlanFood(user=self.user, meal_type="dinner", name=f"شام {i}")
                    for i in range(2, 9)
                ],
            ]
        )
        plan, warnings = generate_meal_plan(
            self.user, MealPlan.PeriodType.WEEK, date(2026, 12, 20)
        )
        self.assertEqual(warnings, [])
        names = list(plan.entries.values_list("food_name", flat=True))
        self.assertEqual(len(names), 21)
        self.assertEqual(len(set(names)), 21)
        self.assertEqual(names.count("املت"), 1)

    def test_dinner_does_not_repeat_next_week_first_day(self):
        """شام آخرین روز هفته در هیچ وعدهٔ اولین روز هفتهٔ بعد تکرار نمی‌شود."""
        add_foods(self.user, 7)
        plan, warnings = generate_meal_plan(
            self.user, MealPlan.PeriodType.MONTH, jalali_to_gregorian(1405, 9, 15)
        )
        self.assertEqual(warnings, [])
        by_day: dict[date, dict[str, str]] = defaultdict(dict)
        for entry in plan.entries.all():
            by_day[entry.date][entry.meal_type] = entry.food_name
        day = plan.start_date
        while day < plan.end_date:
            next_day = day + timedelta(days=1)
            if week_start(day) != week_start(next_day):
                last_dinner = by_day[day][MealPlanFood.MealType.DINNER]
                next_day_meals = set(by_day[next_day].values())
                self.assertNotIn(last_dinner, next_day_meals)
            day = next_day

    def test_shortage_returns_warnings_and_still_builds(self):
        add_foods(self.user, 3)
        plan, warnings = generate_meal_plan(
            self.user, MealPlan.PeriodType.WEEK, date(2026, 12, 20)
        )
        self.assertEqual(len(warnings), 4)
        self.assertTrue(any("۹ غذای مجزا" in warning for warning in warnings))
        self.assertEqual(plan.entries.count(), 7 * 3)
        breakfast_names = list(
            plan.entries.filter(meal_type=MealPlanFood.MealType.BREAKFAST)
            .values_list("food_name", flat=True)
        )
        self.assertEqual(len(set(breakfast_names)), 3)

    def test_missing_food_list_raises(self):
        MealPlanFood.objects.create(
            user=self.user, meal_type=MealPlanFood.MealType.BREAKFAST, name="نان و پنیر"
        )
        with self.assertRaises(MealPlanError):
            generate_meal_plan(self.user, MealPlan.PeriodType.WEEK, date(2026, 12, 20))
        self.assertEqual(MealPlan.objects.count(), 0)

    def test_other_users_foods_are_not_used(self):
        add_foods(self.other, 7, prefix="دیگری")
        with self.assertRaises(MealPlanError):
            generate_meal_plan(self.user, MealPlan.PeriodType.WEEK, date(2026, 12, 20))

    def test_deleting_food_keeps_snapshot_in_plan(self):
        add_foods(self.user, 7)
        plan, _ = generate_meal_plan(self.user, MealPlan.PeriodType.WEEK, date(2026, 12, 20))
        first_entry = plan.entries.first()
        snapshot = first_entry.food_name
        first_entry.food.delete()
        first_entry.refresh_from_db()
        self.assertIsNone(first_entry.food)
        self.assertEqual(first_entry.display_name, snapshot)


class MealPlanViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("planuser", password="a-strong-pass-123")
        self.other = User.objects.create_user("planother", password="a-strong-pass-123")
        self.client.force_login(self.user)

    def post_foods(self, breakfast="", lunch="", dinner=""):
        return self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "foods",
                "breakfast": breakfast,
                "lunch": lunch,
                "dinner": dinner,
            },
        )

    def fill_lists(self, count: int = 7):
        breakfasts = [f"صبحانه {i}" for i in range(1, count + 1)]
        lunches = [f"ناهار {i}" for i in range(1, count + 1)]
        dinners = [f"شام {i}" for i in range(1, count + 1)]
        response = self.post_foods("\n".join(breakfasts), "\n".join(lunches), "\n".join(dinners))
        return response, breakfasts, lunches, dinners

    def generate_week(self):
        return self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "generate",
                "period_type": "week",
                "anchor_date": "۱۴۰۵/۰۹/۲۹",
                "end_date": "",
            },
        )

    def test_login_required(self):
        self.client.logout()
        for url in (
            reverse("tracking:meal_plan"),
            reverse("tracking:meal_plan_detail", args=[1]),
            reverse("tracking:meal_plan_delete", args=[1]),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response["Location"].startswith(reverse("accounts:login")))

    def test_page_shows_food_form_and_lists(self):
        response = self.client.get(reverse("tracking:meal_plan"))
        content = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn("برنامه غذایی", content)
        self.assertIn("صبحانه", content)
        self.assertIn("ناهار", content)
        self.assertIn("شام", content)

    def test_save_food_lists_and_replace(self):
        response = self.post_foods("کره و مربا\nاملت\n\nاملت", "قیمه پلو\nزرشک پلو", "کوکو")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            list(
                MealPlanFood.objects.filter(
                    user=self.user, meal_type=MealPlanFood.MealType.BREAKFAST
                )
                .order_by("name")
                .values_list("name", flat=True)
            ),
            ["املت", "کره و مربا"],
        )
        self.assertEqual(
            MealPlanFood.objects.filter(user=self.user, meal_type="lunch").count(), 2
        )
        # جایگزینی: «املت» حذف و «پنیر» اضافه می‌شود
        self.post_foods("کره و مربا\nپنیر", "قیمه پلو", "کوکو")
        self.assertEqual(
            set(
                MealPlanFood.objects.filter(
                    user=self.user, meal_type=MealPlanFood.MealType.BREAKFAST
                ).values_list("name", flat=True)
            ),
            {"پنیر", "کره و مربا"},
        )
        self.assertEqual(
            MealPlanFood.objects.filter(user=self.user, meal_type="lunch").count(), 1
        )

    def test_food_name_too_long_rejected(self):
        long_name = "غ" * 121
        response = self.post_foods(long_name, "ناهار", "شام")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MealPlanFood.objects.filter(user=self.user).exists())

    def test_generate_week_and_show_detail(self):
        _, breakfasts, lunches, dinners = self.fill_lists()
        response = self.generate_week()
        self.assertEqual(response.status_code, 302)
        plan = MealPlan.objects.get(user=self.user)
        self.assertEqual(plan.entries.count(), 21)
        self.assertEqual(plan.start_date, date(2026, 12, 19))
        self.assertEqual(plan.end_date, date(2026, 12, 25))

        detail = self.client.get(reverse("tracking:meal_plan_detail", args=[plan.pk]))
        content = detail.content.decode()
        self.assertEqual(detail.status_code, 200)
        self.assertIn("۱۴۰۵/۰۹/۲۹", content)  # تاریخ شمسی با ارقام فارسی
        self.assertIn("یکشنبه", content)       # ۱۴۰۵/۰۹/۲۹ یکشنبه است
        self.assertIn("شنبه", content)
        self.assertIn(breakfasts[0], content)
        self.assertIn(lunches[0], content)
        self.assertIn(dinners[0], content)
        self.assertIn("هفته", content)
        self.assertTrue(any("ساخته شد" in message for message in flash_messages(response)))

        # در هر وعده در طول هفته هیچ غذایی تکرار نشده است
        for meal_type in MEAL_TYPES:
            names = list(
                plan.entries.filter(meal_type=meal_type).values_list("food_name", flat=True)
            )
            self.assertEqual(len(names), 7)
            self.assertEqual(len(set(names)), 7)
        # و در کل هفته (بین همهٔ وعده‌ها) نیز هیچ نامی تکراری نیست
        all_names = list(plan.entries.values_list("food_name", flat=True))
        self.assertEqual(len(all_names), 21)
        self.assertEqual(len(set(all_names)), 21)

    def test_generate_month_creates_all_weeks(self):
        self.fill_lists(8)
        response = self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "generate",
                "period_type": "month",
                "anchor_date": "۱۴۰۵/۰۹/۱۵",
                "end_date": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        plan = MealPlan.objects.get(user=self.user)
        self.assertEqual(plan.period_type, MealPlan.PeriodType.MONTH)
        self.assertEqual(plan.day_count, 30)
        content = self.client.get(
            reverse("tracking:meal_plan_detail", args=[plan.pk])
        ).content.decode()
        self.assertIn("۱۴۰۵/۰۹/۰۱", content)
        self.assertIn("۱۴۰۵/۰۹/۳۰", content)

    def test_generate_season_creates_all_weeks(self):
        self.fill_lists(10)
        response = self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "generate",
                "period_type": "season",
                "anchor_date": "۱۴۰۵/۰۸/۱۰",
                "end_date": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        plan = MealPlan.objects.get(user=self.user)
        self.assertEqual(plan.period_type, MealPlan.PeriodType.SEASON)
        self.assertEqual(plan.start_date, jalali_to_gregorian(1405, 7, 1))
        self.assertEqual(plan.end_date, jalali_to_gregorian(1405, 9, 30))
        self.assertEqual(
            plan.entries.count(), plan.day_count * 3
        )

    def test_generate_without_foods_shows_error(self):
        response = self.generate_week()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(MealPlan.objects.count(), 0)
        self.assertContains(response, "هیچ غذایی ثبت نکرده‌اید")

    def test_generate_custom_range_validation(self):
        self.fill_lists()
        response = self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "generate",
                "period_type": "custom",
                "anchor_date": "۱۴۰۵/۰۹/۲۹",
                "end_date": "۱۴۰۵/۰۹/۲۰",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(MealPlan.objects.count(), 0)
        self.assertContains(response, "نباید قبل از تاریخ شروع")

        response = self.client.post(
            reverse("tracking:meal_plan"),
            {
                "action": "generate",
                "period_type": "custom",
                "anchor_date": "۱۴۰۵/۰۹/۲۹",
                "end_date": "۱۴۰۵/۱۰/۰۵",
            },
        )
        self.assertEqual(response.status_code, 302)
        plan = MealPlan.objects.get(user=self.user)
        self.assertEqual(plan.start_date, date(2026, 12, 20))
        self.assertEqual(plan.end_date, date(2026, 12, 26))
        self.assertEqual(plan.entries.count(), 7 * 3)

    def test_shortage_warning_message(self):
        self.fill_lists(3)
        response = self.generate_week()
        self.assertEqual(response.status_code, 302)
        notes = flash_messages(response)
        self.assertTrue(any("حداقل" in message or "۷" in message for message in notes))
        self.assertTrue(any("فقط ۳ غذا" in message for message in notes))

    def test_home_lists_only_own_plans_and_foods(self):
        MealPlan.objects.create(
            user=self.other,
            title="برنامه دیگری",
            period_type=MealPlan.PeriodType.WEEK,
            start_date=date(2026, 12, 19),
            end_date=date(2026, 12, 25),
        )
        MealPlanFood.objects.create(
            user=self.other, meal_type="breakfast", name="غذای محرمانه دیگری"
        )
        response = self.client.get(reverse("tracking:meal_plan"))
        content = response.content.decode()
        self.assertNotIn("غذای محرمانه دیگری", content)
        self.assertNotIn(" برنامه دیگری", content)

    def test_other_users_plan_detail_and_delete_404(self):
        foreign = MealPlan.objects.create(
            user=self.other,
            title="برنامه دیگران",
            period_type=MealPlan.PeriodType.WEEK,
            start_date=date(2026, 12, 19),
            end_date=date(2026, 12, 25),
        )
        self.assertEqual(
            self.client.get(reverse("tracking:meal_plan_detail", args=[foreign.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("tracking:meal_plan_delete", args=[foreign.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("tracking:meal_plan_delete", args=[foreign.pk])).status_code,
            404,
        )
        self.assertTrue(MealPlan.objects.filter(pk=foreign.pk).exists())

    def test_delete_confirmation_page_uses_theme_safe_box(self):
        self.fill_lists()
        self.generate_week()
        plan = MealPlan.objects.get(user=self.user)
        response = self.client.get(reverse("tracking:meal_plan_delete", args=[plan.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "confirm-box")
        self.assertNotContains(response, "bg-light")
        self.assertContains(response, "برنامه غذایی هفتگی")

    def test_delete_own_plan(self):
        self.fill_lists()
        self.generate_week()
        plan = MealPlan.objects.get(user=self.user)
        response = self.client.post(reverse("tracking:meal_plan_delete", args=[plan.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MealPlan.objects.filter(user=self.user).count(), 0)
        self.assertEqual(MealPlanEntry.objects.count(), 0)
