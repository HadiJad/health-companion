"""تست‌های مدل‌های ردیابی: محاسبات، اعتبارسنجی و نمایش."""

from datetime import date, datetime, time as dtime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.tracking.models import (
    ExerciseLog,
    FoodIngredient,
    FoodLog,
    Ingredient,
    Profile,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)

User = get_user_model()


def make_user(username: str):
    """ساخت کاربر به همراه پروفایل ناشی از سیگنال."""
    user = User.objects.create_user(username, password="a-strong-pass-123")
    return user


class ProfilePropertiesTests(TestCase):
    def setUp(self):
        self.user = make_user("amo1")

    def test_age_computed_from_birth_date(self):
        profile, _ = Profile.objects.get_or_create(
            user=self.user,
            defaults={"birth_date": date(1990, 6, 10), "height_cm": Decimal("175.0")},
        )
        profile.birth_date = date(1990, 6, 10)
        profile.save()
        today = timezone.localdate()
        expected = today.year - 1990 - ((today.month, today.day) < (6, 10))
        self.assertEqual(profile.age, expected)

    def test_age_is_never_stored(self):
        field_names = [field.name for field in Profile._meta.get_fields()]
        self.assertNotIn("age", field_names)

    def test_height_m_conversion(self):
        profile = Profile.objects.update_or_create(
            user=self.user, defaults={"height_cm": Decimal("178.5")},
        )[0]
        self.assertEqual(profile.height_m, Decimal("1.79"))

    def test_age_none_without_birth_date(self):
        profile, _ = Profile.objects.get_or_create(user=self.user)
        self.assertIsNone(profile.age)

    def test_str_value(self):
        profile, _ = Profile.objects.get_or_create(user=self.user)
        self.assertIn("پروفایل", str(profile))


class WeightLogBMiTests(TestCase):
    def setUp(self):
        self.user = make_user("amo2")
        Profile.objects.update_or_create(user=self.user, defaults={"height_cm": Decimal("175.0")})
        # سیگنال پس از ساخت کاربر، پروفایلِ خالی را روی نمونهٔ در-حافظه کش می‌کند؛
        # کاربر را دوباره از دیتابیس می‌خوانیم تا کش کهنه استفاده نشود.
        self.user = User.objects.get(pk=self.user.pk)
        self.profile = self.user.profile

    def test_bmi_computation(self):
        # BMI = 70 / (1.75^2) = 22.857... → 22.9
        log = WeightLog.objects.create(user=self.user, weight_kg=Decimal("70.00"))
        self.assertEqual(log.bmi, Decimal("22.9"))

    def test_bmi_none_without_height(self):
        Profile.objects.filter(user=self.user).delete()
        fresh_user = User.objects.get(username="amo2")
        log = WeightLog.objects.create(user=fresh_user, weight_kg=Decimal("85.00"))
        self.assertIsNone(log.bmi)

    def test_bmi_responds_to_updated_weight(self):
        WeightLog.objects.create(user=self.user, weight_kg=Decimal("80.00"))
        self.assertEqual(
            WeightLog.objects.filter(user=self.user).first().bmi,
            Decimal("26.1"),  # 80 / 3.0625 = 26.12… → 26.1
        )


class FoodLogCaloriesTests(TestCase):
    def setUp(self):
        self.user = make_user("amo3")

    def test_total_calories_and_macros(self):
        rice = Ingredient.objects.create(name="برنج تستی", calories_per_100g=130, protein_g=3, carbs_g=28, fat_g=1)
        chicken = Ingredient.objects.create(name="مرغ تستی", calories_per_100g=165, protein_g=31, carbs_g=0, fat_g=4)
        food = FoodLog.objects.create(user=self.user, meal_type="lunch", title="ناهار تستی")
        FoodIngredient.objects.create(food=food, ingredient=rice, amount_grams=Decimal("200"))      # 260
        FoodIngredient.objects.create(food=food, ingredient=chicken, amount_grams=Decimal("150"))   # 247.5
        self.assertEqual(food.total_calories, Decimal("507.5"))

    def test_empty_food_has_zero_calories(self):
        food = FoodLog.objects.create(user=self.user, meal_type="snack", title="خالی")
        self.assertEqual(food.total_calories, Decimal("0"))

    def test_unique_ingredient_per_food(self):
        rice = Ingredient.objects.create(name="برنج تستی ۲", calories_per_100g=130)
        food = FoodLog.objects.create(user=self.user, meal_type="dinner", title="شام")
        FoodIngredient.objects.create(food=food, ingredient=rice, amount_grams=Decimal("100"))
        with self.assertRaises(Exception):
            FoodIngredient.objects.create(food=food, ingredient=rice, amount_grams=Decimal("100"))


class ExerciseLogDurationTests(TestCase):
    def setUp(self):
        self.user = make_user("amo4")

    def test_duration_property(self):
        start = timezone.make_aware(datetime(2026, 1, 5, 18, 0))
        end = timezone.make_aware(datetime(2026, 1, 5, 19, 15))
        log = ExerciseLog.objects.create(
            user=self.user, exercise_type="run", start_time=start, end_time=end, intensity="high",
        )
        self.assertAlmostEqual(int(log.duration.total_seconds() // 60), 75)
        self.assertEqual(log.duration_minutes, 75)

    def test_calories_burned_formula(self):
        # وزن نداشته → پیش‌فرض ۷۰؛ MET دوییدن=۹.۸؛ ضریب متوسط = ۱
        # kcal/мин = 9.8 * 3.5 * 70 / 200 = 12.005 → * 60 мин ≈ 720
        self.profile, _ = Profile.objects.get_or_create(user=self.user)  # بدون وزن → ۷۰
        start = timezone.make_aware(datetime(2026, 1, 5, 18, 0))
        log = ExerciseLog.objects.create(
            user=self.user, exercise_type="run", start_time=start,
            end_time=start + timedelta(hours=1), intensity="medium",
        )
        self.assertEqual(log.calories_burned, 720)

    def test_calories_with_recorded_weight(self):
        Profile.objects.get_or_create(user=self.user)
        WeightLog.objects.create(user=self.user, weight_kg=Decimal("80.00"))
        start = timezone.make_aware(datetime(2026, 1, 5, 18, 0))
        log = ExerciseLog.objects.create(
            user=self.user, exercise_type="walk", start_time=start,
            end_time=start + timedelta(minutes=60), intensity="medium",
        )
        # 3.5 MET * 3.5 * 80 / 200 = 4.9 kcal/мин → 294
        self.assertEqual(log.calories_burned, 294)

    def test_end_before_start_gives_zero_duration(self):
        start = timezone.make_aware(datetime(2026, 1, 5, 18, 0))
        log = ExerciseLog.objects.create(
            user=self.user, exercise_type="gym", start_time=start, end_time=start, intensity="low",
        )
        self.assertEqual(log.duration, timedelta(0))
        self.assertEqual(log.duration_minutes, 0)


class SleepLogTests(TestCase):
    def setUp(self):
        self.user = make_user("amo5")

    def test_normal_duration(self):
        bedtime = timezone.make_aware(datetime(2026, 1, 5, 23, 0))
        wake = bedtime + timedelta(hours=7, minutes=30)
        log = SleepLog.objects.create(user=self.user, bedtime=bedtime, wake_time=wake, quality=4)
        self.assertEqual(log.sleep_duration, timedelta(hours=7, minutes=30))
        self.assertEqual(str(log.sleep_duration_hours), "7.5")

    def test_crossing_midnight_without_rollover(self):
        # وقتی بیداری با همان تاریخِ روز قبلِ خواب وارد شود (بد انتقال تقویم)
        bedtime = timezone.make_aware(datetime(2026, 1, 5, 23, 0))
        wake = timezone.make_aware(datetime(2026, 1, 5, 6, 0))  # قبل از خوابیدن
        log = SleepLog.objects.create(user=self.user, bedtime=bedtime, wake_time=wake, quality=3)
        self.assertEqual(log.sleep_duration, timedelta(hours=7))

    def test_quality_choices(self):
        bedtime = timezone.make_aware(datetime(2026, 1, 5, 23, 0))
        log = SleepLog.objects.create(user=self.user, bedtime=bedtime, wake_time=bedtime + timedelta(hours=8), quality=5)
        self.assertEqual(log.get_quality_display(), "عالی")


class SupplementLogTests(TestCase):
    def setUp(self):
        self.user = make_user("amo6")

    def test_day_uses_taken_at(self):
        taken_at = timezone.make_aware(datetime(2026, 2, 1, 8, 30))
        log = SupplementLog.objects.create(
            user=self.user, kind="medication", name="آهن آزمایشی", dosage="325", unit="mg",
            scheduled_time=dtime(8, 0), status="taken", taken_at=taken_at,
        )
        self.assertTrue(log.is_taken)
        self.assertEqual(log.day, timezone.localdate(taken_at))

    def test_default_status_is_pending(self):
        log = SupplementLog.objects.create(
            user=self.user, kind="vitamin", name="ویتامین D آزمایشی", dosage="1000", unit="mcg",
            scheduled_time=dtime(9, 0),
        )
        self.assertEqual(log.status, "pending")
        self.assertFalse(log.is_taken)


class StressValidatorTests(TestCase):
    def setUp(self):
        self.user = make_user("amo7")

    def test_level_bounds_validators(self):
        log = StressLog(user=self.user, level=11, logged_at=timezone.now())
        with self.assertRaises(ValidationError):
            log.full_clean()
        ok = StressLog(user=self.user, level=10, logged_at=timezone.now())
        ok.full_clean()


class WaterLogTests(TestCase):
    def setUp(self):
        self.user = make_user("amo8")

    def test_amount_positive_only(self):
        log = WaterLog(user=self.user, amount_ml=0)
        with self.assertRaises(ValidationError):
            log.full_clean()

    def test_str_value(self):
        log = WaterLog.objects.create(user=self.user, amount_ml=350)
        self.assertIn("میلی‌لیتر", str(log))
