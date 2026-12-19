"""آزمون‌های سرویس‌های داشبورد: خلاصه امروز، نمره سلامت و سری‌های نمودار."""

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.tracking.models import (
    ExerciseLog,
    FoodIngredient,
    FoodLog,
    Ingredient,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)

from apps.dashboard import services

User = get_user_model()


def at(hour: int, minute: int = 0, day_offset: int = 0):
    """ساخت تاریخ/ساعت آگاه از منطقه‌زمانی در روزِ جاری + آفست روز."""
    day = timezone.localdate() + timedelta(days=day_offset)
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


class FreshUserMixin:
    def setUp(self):
        self.user = User.objects.create_user("sdash", password="a-strong-pass-123")
        self.assertEqual(self.user.profile.daily_water_goal_ml, 2000)


class TodaySummaryTests(FreshUserMixin, TestCase):
    def test_empty_day(self):
        data = services.today_summary(self.user)
        self.assertEqual(data["water_ml"], 0)
        self.assertEqual(data["calories"], 0)
        self.assertEqual(data["exercise_minutes"], 0)
        self.assertIsNone(data["sleep_hours"])
        self.assertEqual(data["meds"], {"taken": 0, "skipped": 0, "pending": 0})
        self.assertEqual(data["water_goal_ml"], 2000)

    def test_full_day_aggregates(self):
        WaterLog.objects.create(user=self.user, amount_ml=500, logged_at=at(9))
        WaterLog.objects.create(user=self.user, amount_ml=300, logged_at=at(14))
        oat = Ingredient.objects.create(name="جو-تست", calories_per_100g=350)
        chicken = Ingredient.objects.create(name="مرغ-half", calories_per_100g=165)
        breakfast = FoodLog.objects.create(user=self.user, meal_type="breakfast", title="صبحانه", logged_at=at(8))
        lunch = FoodLog.objects.create(user=self.user, meal_type="lunch", title="ناهار", logged_at=at(13))
        FoodIngredient.objects.create(food=breakfast, ingredient=oat, amount_grams=200)     # 700
        FoodIngredient.objects.create(food=lunch, ingredient=chicken, amount_grams=100)     # 165

        ExerciseLog.objects.create(user=self.user, exercise_type="run", intensity="medium",
                                   start_time=at(9), end_time=at(9, 30))    # 30 دقیقه
        ExerciseLog.objects.create(user=self.user, exercise_type="gym", intensity="high",
                                   start_time=at(17), end_time=at(17, 15))  # 15 دقیقه

        SleepLog.objects.create(user=self.user, bedtime=at(23, 15, day_offset=-1), wake_time=at(7, 15), quality=4)

        SupplementLog.objects.create(user=self.user, kind="vitamin", name="D", dosage="۱۰۰", unit="mcg", status="taken", taken_at=at(8))
        SupplementLog.objects.create(user=self.user, kind="medication", name="X", dosage="۱", unit="tablet", status="skipped", taken_at=at(13))
        SupplementLog.objects.create(user=self.user, kind="medication", name="Y", dosage="۲", unit="tablet", status="pending")

        s = services.today_summary(self.user)
        self.assertEqual(s["water_ml"], 800)
        self.assertEqual(s["calories"], 865)          # (700+165) کیلوکالری
        self.assertEqual(s["exercise_minutes"], 45)
        self.assertEqual(s["sleep_hours"], 8.0)
        self.assertEqual(s["meds"], {"taken": 1, "skipped": 1, "pending": 1})

    def test_day_param_isolates_days(self):
        WaterLog.objects.create(user=self.user, amount_ml=300, logged_at=at(10, day_offset=-1))
        WaterLog.objects.create(user=self.user, amount_ml=999, logged_at=at(11))
        s = services.today_summary(self.user, day=timezone.localdate() - timedelta(days=1))
        self.assertEqual(s["water_ml"], 300)


class HealthScoreTests(FreshUserMixin, TestCase):
    def test_documented_weights_sum_to_100(self):
        self.assertEqual(
            services.WEIGHT_WATER + services.WEIGHT_SLEEP + services.WEIGHT_EXERCISE
            + services.WEIGHT_STRESS + services.WEIGHT_MEDICATION, 100)

    def test_all_missing_scores_zero(self):
        data = services.health_score(self.user)
        self.assertEqual(data["total"], 0)
        by_key = {c["key"]: c for c in data["components"]}
        self.assertEqual(by_key["water"]["score"], 0)
        self.assertEqual(by_key["sleep"]["score"], 0)
        self.assertEqual(by_key["exercise"]["score"], 0)
        self.assertIsNone(by_key["stress"]["score"])
        self.assertIsNone(by_key["medication"]["score"])
        self.assertEqual(data["total"], max(0, min(100, data["total"])))

    def test_full_scenario_exact_total(self):
        # همان داده‌های TodaySummaryTests.test_full_day_aggregates
        WaterLog.objects.create(user=self.user, amount_ml=500, logged_at=at(9))
        WaterLog.objects.create(user=self.user, amount_ml=300, logged_at=at(14))  # ۴۰٪ هدف
        oat = Ingredient.objects.create(name="جو-تست", calories_per_100g=350)
        breakfast = FoodLog.objects.create(user=self.user, meal_type="breakfast", logged_at=at(8))
        FoodIngredient.objects.create(food=breakfast, ingredient=oat, amount_grams=200)
        ExerciseLog.objects.create(user=self.user, exercise_type="run", intensity="medium",
                                   start_time=at(9), end_time=at(9, 30))            # ۳۰ دقیقه → ۱۰۰
        SleepLog.objects.create(user=self.user, bedtime=at(23, 15, day_offset=-1), wake_time=at(7, 15), quality=4)
        StressLog.objects.create(user=self.user, level=3, logged_at=at(12))          # ۱۵×۱۰۰/۹ = ۷۷.۸ → ۷۸
        SupplementLog.objects.create(user=self.user, kind="vitamin", name="D", dosage="۱۰۰", unit="mcg", status="taken", taken_at=at(8))
        SupplementLog.objects.create(user=self.user, kind="medication", name="X", dosage="۱", unit="tablet", status="skipped", taken_at=at(13))
        SupplementLog.objects.create(user=self.user, kind="medication", name="Y", dosage="۲", unit="tablet", status="pending")

        data = services.health_score(self.user)
        by_key = {c["key"]: c for c in data["components"]}
        self.assertEqual(by_key["water"]["score"], 40)        # 800/2000
        self.assertEqual(by_key["sleep"]["score"], 100)       # 8 ساعت در بازه سالم
        self.assertEqual(by_key["exercise"]["score"], 100)    # 45 ≥ 30
        self.assertEqual(by_key["stress"]["score"], 78)       # 100 - (3-1)*100/9
        self.assertEqual(by_key["medication"]["score"], 50)   # ۱ مصرف از ۲ قطعی (pending حساب نمی‌شود)
        self.assertEqual(data["total"], 74)                   # Σ(score×weight)/100

    def test_components_renormalize_when_stress_and_meds_absent(self):
        WaterLog.objects.create(user=self.user, amount_ml=2000, logged_at=at(9))             # هدف کامل
        SleepLog.objects.create(user=self.user, bedtime=at(22, 30, day_offset=-1), wake_time=at(6), quality=4)  # 7.5
        data = services.health_score(self.user)
        by_key = {c["key"]: c for c in data["components"]}
        self.assertEqual(by_key["water"]["score"], 100)
        self.assertEqual(by_key["sleep"]["score"], 100)
        self.assertIsNone(by_key["stress"]["score"])
        self.assertIsNone(by_key["medication"]["score"])
        self.assertEqual(data["total"], 71)  # (100×25+100×25+0×20)/70

    def test_water_goal_cap(self):
        WaterLog.objects.create(user=self.user, amount_ml=3000, logged_at=at(10))
        data = services.health_score(self.user)
        self.assertEqual(data["components"][0]["score"], 100)  # زیاده‌روی جریمه نمی‌شود

    def test_sleep_penalty_below_healthy_range(self):
        SleepLog.objects.create(user=self.user, bedtime=at(1), wake_time=at(6), quality=2)  # ٥ ساعت
        data = services.health_score(self.user)
        self.assertEqual({c["key"]: c for c in data["components"]}["sleep"]["score"], 40)   # 100-2×30

    def test_sleep_penalty_above_healthy_range(self):
        SleepLog.objects.create(user=self.user, bedtime=at(22, day_offset=-1), wake_time=at(8), quality=3)  # ١٠ ساعت
        data = services.health_score(self.user)
        self.assertEqual({c["key"]: c for c in data["components"]}["sleep"]["score"], 70)   # انحراف ۱ ساعت

    def test_exercise_partial_ratio(self):
        ExerciseLog.objects.create(user=self.user, exercise_type="walk", intensity="low",
                                   start_time=at(10), end_time=at(10, 15))  # ۱۵ دقیقه
        data = services.health_score(self.user)
        self.assertEqual({c["key"]: c for c in data["components"]}["exercise"]["score"], 50)

    def test_score_clamped(self):
        StressLog.objects.create(user=self.user, level=1, logged_at=at(9))
        data = services.health_score(self.user)
        self.assertTrue(0 <= data["total"] <= 100)


class SeriesTests(FreshUserMixin, TestCase):
    def test_weight_series(self):
        past = timezone.make_aware(datetime.combine(timezone.localdate() - timedelta(days=5), time(8)))
        WeightLog.objects.create(user=self.user, weight_kg=Decimal("90.0"), measured_at=past)
        WeightLog.objects.create(user=self.user, weight_kg=Decimal("88.0"), measured_at=at(8))
        s = services.weight_series(self.user)
        self.assertEqual(s["weights"] if "weights" in s else s["weight"], [90.0, 88.0])
        self.assertEqual(len(s["labels"]), 2)
        self.assertEqual(s["bmi"], [None, None])  # بدون قد، BMI نداریم

    def test_water_series_sums_by_day(self):
        WaterLog.objects.create(user=self.user, amount_ml=500, logged_at=at(9))
        WaterLog.objects.create(user=self.user, amount_ml=300, logged_at=at(14))
        WaterLog.objects.create(user=self.user, amount_ml=250, logged_at=at(10, day_offset=-4))
        s = services.water_series(self.user)
        self.assertEqual(len(s["labels"]), 7)
        self.assertEqual(sum(s["amounts"]), 1050)
        self.assertEqual(s["amounts"][-1], 800)  # امروز

    def test_sleep_series(self):
        SleepLog.objects.create(user=self.user, bedtime=at(23, 15, day_offset=-1), wake_time=at(7, 15), quality=4)
        s = services.sleep_series(self.user)
        self.assertEqual(len(s["labels"]), 7)
        self.assertEqual(sum(s["hours"]), 8.0)

    def test_exercise_series(self):
        ExerciseLog.objects.create(user=self.user, exercise_type="run", intensity="medium",
                                   start_time=at(9), end_time=at(9, 30))
        s = services.exercise_series(self.user)
        self.assertEqual(sum(s["minutes"]), 30)

    def test_stress_series_avg(self):
        StressLog.objects.create(user=self.user, level=4, logged_at=at(9))
        StressLog.objects.create(user=self.user, level=6, logged_at=at(15))
        s = services.stress_series(self.user)
        self.assertEqual(len(s["labels"]), 7)
        self.assertEqual([v for v in s["levels"] if v is not None], [5.0])  # میانگین ۴و۶

    def test_meals_series_distribution(self):
        oat = Ingredient.objects.create(name="جو-تست", calories_per_100g=350)
        rice = Ingredient.objects.create(name="برنج-t4", calories_per_100g=130)
        breakfast = FoodLog.objects.create(user=self.user, meal_type="breakfast", logged_at=at(8))
        dinner = FoodLog.objects.create(user=self.user, meal_type="dinner", logged_at=at(21))
        FoodIngredient.objects.create(food=breakfast, ingredient=oat, amount_grams=100)   # 350
        FoodIngredient.objects.create(food=dinner, ingredient=rice, amount_grams=200)    # 260
        s = services.meals_series(self.user)
        self.assertEqual(s["labels"], ["صبحانه", "ناهار", "شام", "میان\u200cوعده"])
        self.assertEqual(s["calories"], {"breakfast": 350, "lunch": 0, "dinner": 260, "snack": 0})

    def test_meals_series_by_day(self):
        oat = Ingredient.objects.create(name="جو-تست", calories_per_100g=350)
        past_food = FoodLog.objects.create(user=self.user, meal_type="lunch", logged_at=at(13, day_offset=-2))
        FoodIngredient.objects.create(food=past_food, ingredient=oat, amount_grams=100)
        s = services.meals_series(self.user, day=timezone.localdate() - timedelta(days=2))
        self.assertEqual(s["calories"]["lunch"], 350)
        today = services.meals_series(self.user)
        self.assertEqual(today["calories"]["lunch"], 0)

    def test_dashboard_payload_has_all_charts(self):
        s = services.dashboard_chart_data(self.user)
        self.assertEqual(
            set(s.keys()),
            {"weight", "water", "sleep", "exercise", "stress", "meals", "biorhythm"},
        )
        self.assertFalse(s["biorhythm"]["available"])
        self.assertEqual(len(s["water"]["labels"]), 7)
