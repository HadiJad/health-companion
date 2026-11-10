"""تست‌های ویوهای CRUD ردیابی: احراز هویت، مالکیت، فرم‌ست غذا و پیام‌ها."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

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

User = get_user_model()


def get_flash(response) -> list[str]:
    """پیام‌های فلش سفر درخواست — به دلیل رفتار کلاینت تست از wsgi_request."""
    return [str(m) for m in messages.get_messages(response.wsgi_request)]


def flash_has(response, text: str) -> bool:
    """آیا متن دلخواه در پیام‌های فلش سفر هست؟"""
    return any(text in m for m in get_flash(response))


class AuthedCase(TestCase):
    """دو کاربر لاگین‌شده برای آزمون‌های مالکیت."""

    def setUp(self):
        self.user = User.objects.create_user("up1", password="a-strong-pass-123")
        self.other = User.objects.create_user("op1", password="a-strong-pass-123")
        self.client.force_login(self.user)


class LoginRequiredTests(TestCase):
    def test_list_requires_login(self):
        r = self.client.get(reverse("tracking:water_list"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("accounts:login")))

    def test_create_requires_login(self):
        r = self.client.get(reverse("tracking:weight_create"))
        self.assertEqual(r.status_code, 302)


class WaterCrudTests(AuthedCase):
    """چرخه کامل ساخت/ویرایش/حذف روی آب + جداسازی بین کاربران."""

    def test_list_shows_only_own_rows(self):
        WaterLog.objects.create(user=self.user, amount_ml=250, logged_at="2026-11-08T09:00")
        WaterLog.objects.create(user=self.other, amount_ml=400, logged_at="2026-11-08T09:05")
        r = self.client.get(reverse("tracking:water_list"))
        content = r.content.decode()
        self.assertEqual(r.status_code, 200)
        self.assertIn("۲۵۰", content)      # رکورد خودمان
        self.assertNotIn("۴۰۰", content)   # رکورد کاربر دیگر دیده نمی‌شود

    def test_create_water(self):
        r = self.client.post(reverse("tracking:water_create"), {
            "amount_ml": "500", "logged_at": "2026-11-08T09:10",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(WaterLog.objects.count(), 1)
        log = WaterLog.objects.get()
        self.assertEqual(log.amount_ml, 500)
        self.assertEqual(log.user, self.user)
        self.assertTrue(flash_has(r, "مصرف آب ثبت شد"))

    def test_create_water_invalid(self):
        r = self.client.post(reverse("tracking:water_create"), {
            "amount_ml": "99999", "logged_at": "2026-11-08T09:10",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(WaterLog.objects.count(), 0)

    def test_update_water(self):
        log = WaterLog.objects.create(user=self.user, amount_ml=100, logged_at="2026-11-08T09:00")
        r = self.client.post(reverse("tracking:water_update", args=[log.pk]), {
            "amount_ml": "750", "logged_at": "2026-11-08T09:00",
        })
        self.assertEqual(r.status_code, 302)
        log.refresh_from_db()
        self.assertEqual(log.amount_ml, 750)

    def test_delete_water(self):
        log = WaterLog.objects.create(user=self.user, amount_ml=100, logged_at="2026-11-08T09:00")
        r = self.client.post(reverse("tracking:water_delete", args=[log.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(WaterLog.objects.count(), 0)
        self.assertTrue(flash_has(r, "ثبت آب حذف شد"))

    def test_other_users_log_yields_404(self):
        foreign = WaterLog.objects.create(user=self.other, amount_ml=400, logged_at="2026-11-08T10:00")
        cases = [
            ("get", self.client.get, "tracking:water_update", "get"),
            ("post", self.client.post, "tracking:water_update", "post"),
            ("get", self.client.get, "tracking:water_delete", "get"),
            ("post", self.client.post, "tracking:water_delete", "post"),
        ]
        for name, fn, view, method in cases:
            with self.subTest(method):
                response = fn(reverse(view, args=[foreign.pk]), {}) if method == "post" else fn(reverse(view, args=[foreign.pk]))
                self.assertEqual(response.status_code, 404)
        self.assertTrue(WaterLog.objects.filter(pk=foreign.pk).exists())


class OtherModelCrudTests(AuthedCase):
    """سالنی تمرین/خواب/استرس/دارو: ساخت، اعتبارسنجی و مالکیت."""

    def test_exercise_create(self):
        r = self.client.post(reverse("tracking:exercise_create"), {
            "exercise_type": "run", "intensity": "medium",
            "start_time": "2026-11-08T07:00", "end_time": "2026-11-08T07:40",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(ExerciseLog.objects.count(), 1)
        self.assertEqual(ExerciseLog.objects.get().duration_minutes, 40)

    def test_exercise_end_before_start_rejected(self):
        r = self.client.post(reverse("tracking:exercise_create"), {
            "exercise_type": "run", "intensity": "medium",
            "start_time": "2026-11-08T07:00", "end_time": "2026-11-08T06:30",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ExerciseLog.objects.count(), 0)

    def test_exercise_create_by_other_user_is_invisible(self):
        ExerciseLog.objects.create(
            user=self.other, exercise_type="walk", intensity="low",
            start_time="2026-11-08T07:00", end_time="2026-11-08T07:20",
        )
        r = self.client.get(reverse("tracking:exercise_list"))
        self.assertNotIn("پیاده\u200cروی", r.content.decode())  # نوع تمرین کاربر دیگر

    def test_sleep_create(self):
        r = self.client.post(reverse("tracking:sleep_create"), {
            "bedtime": "2026-11-07T23:15", "wake_time": "2026-11-08T07:15", "quality": "4",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SleepLog.objects.get().sleep_duration_hours, 8)

    def test_sleep_equal_times_rejected(self):
        r = self.client.post(reverse("tracking:sleep_create"), {
            "bedtime": "2026-11-08T23:15", "wake_time": "2026-11-08T23:15", "quality": "4",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SleepLog.objects.count(), 0)

    def test_stress_create(self):
        r = self.client.post(reverse("tracking:stress_create"), {
            "level": "7", "note": "کمی استرس کاری", "logged_at": "2026-11-08T14:00",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(StressLog.objects.get().level, 7)

    def test_supplement_create(self):
        r = self.client.post(reverse("tracking:supplement_create"), {
            "kind": "vitamin", "name": "ویتامین D", "dosage": "۵۰۰", "unit": "mcg",
            "scheduled_time": "09:30", "status": "taken", "taken_at": "2026-11-08T09:40",
        })
        self.assertEqual(r.status_code, 302)
        log = SupplementLog.objects.get()
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.kind, "vitamin")

    def test_supplement_foreign_edit_404(self):
        foreign = SupplementLog.objects.create(
            user=self.other, kind="medication", name="آموکسی‌سیلین", dosage="۱۲۵", unit="mg",
        )
        r = self.client.get(reverse("tracking:supplement_update", args=[foreign.pk]))
        self.assertEqual(r.status_code, 404)


class WeightViewTests(AuthedCase):
    def test_create_update_flow(self):
        r = self.client.post(reverse("tracking:weight_create"), {
            "weight_kg": "82.5", "measured_at": "2026-11-08T08:30",
        })
        self.assertEqual(r.status_code, 302)
        log = WeightLog.objects.get()
        self.assertEqual(log.weight_kg, 82.5)

        r = self.client.post(reverse("tracking:weight_update", args=[log.pk]), {
            "weight_kg": "83.1", "measured_at": "2026-11-08T08:30",
        })
        self.assertEqual(r.status_code, 302)
        log.refresh_from_db()
        self.assertEqual(log.weight_kg, Decimal("83.10"))
        self.assertTrue(flash_has(r, "ثبت وزن ویرایش شد"))

    def test_weight_row_shows_bmi_when_height_set(self):
        self.user.profile.height_cm = 175
        self.user.profile.save(update_fields=["height_cm"])
        # کاربر نمونهٔ در-حافظه ممکن است پروفایل کش‌شده داشته باشد؛ از ارجاع تازه استفاده می‌شود
        self.client.post(reverse("tracking:weight_create"), {
            "weight_kg": "70", "measured_at": "2026-11-08T08:30",
        })
        r = self.client.get(reverse("tracking:weight_list"))
        self.assertIn("۲۲.۹", r.content.decode())  # BMI = 22.9


class FoodViewTests(AuthedCase):
    """فرم‌ست مواد غذایی: درج چند ردیف، اعتبارسنجی و مالکیت."""

    def setUp(self):
        super().setUp()
        self.rice = Ingredient.objects.create(name="برنج-تست", calories_per_100g=130)
        self.chicken = Ingredient.objects.create(name="مرغ-تست", calories_per_100g=165)

    def form_data(self, **overrides):
        base = {
            "meal_type": "lunch", "title": "مرغ و برنج",
            "logged_at": "2026-11-08T13:00", "location": "خانه",
            "items-TOTAL_FORMS": "3", "items-INITIAL_FORMS": "0",
            "items-MIN_NUM_FORMS": "0", "items-MAX_NUM_FORMS": "1000",
            "items-0-ingredient": str(self.rice.pk), "items-0-amount_grams": "200",
            "items-1-ingredient": str(self.chicken.pk), "items-1-amount_grams": "150",
            "items-2-ingredient": "", "items-2-amount_grams": "",
        }
        base.update(overrides)
        return base

    def test_create_page_contains_formset_management(self):
        r = self.client.get(reverse("tracking:food_create"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "items-TOTAL_FORMS")

    def test_create_with_two_items(self):
        r = self.client.post(reverse("tracking:food_create"), self.form_data())
        self.assertEqual(r.status_code, 302)
        food = FoodLog.objects.get()
        self.assertEqual(food.user, self.user)
        self.assertEqual(FoodIngredient.objects.filter(food=food).count(), 2)
        self.assertEqual(food.total_calories, 507.5)

    def test_invalid_item_blocks_everything(self):
        r = self.client.post(reverse("tracking:food_create"), self.form_data(
            **{"items-0-amount_grams": "0"},
        ))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(FoodLog.objects.count(), 0)

    def test_update_preserves_ownership(self):
        food = FoodLog.objects.create(user=self.user, meal_type="dinner", title="شام تست", logged_at="2026-11-08T21:00")
        r = self.client.post(reverse("tracking:food_update", args=[food.pk]), self.form_data(title="شام ویرایش"))
        self.assertEqual(r.status_code, 302)
        food.refresh_from_db()
        self.assertEqual(food.title, "شام ویرایش")

    def test_other_users_food_404(self):
        foreign = FoodLog.objects.create(user=self.other, meal_type="snack", title="غذای دیگران", logged_at="2026-11-08T18:00")
        r = self.client.get(reverse("tracking:food_update", args=[foreign.pk]))
        self.assertEqual(r.status_code, 404)
        r = self.client.post(reverse("tracking:food_delete", args=[foreign.pk]))
        self.assertEqual(r.status_code, 404)


class IngredientViewTests(AuthedCase):
    """کتابخانه اشتراکی: ساخت برای همه، ویرایش/حذف فقط مدیر."""

    def test_any_user_can_create(self):
        r = self.client.post(reverse("tracking:ingredient_create"), {
            "name": "لوبیا-تست", "calories_per_100g": "90", "protein_g": "6", "carbs_g": "13", "fat_g": "1",
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Ingredient.objects.filter(name="لوبیا-تست").exists())
        self.assertTrue(flash_has(r, "کتابخانه"))

    def test_staff_only_update(self):
        ing = Ingredient.objects.create(name="ماکارونی-تست", calories_per_100g=350)
        with self.subTest("کاربر عادی — 403"):
            self.assertEqual(self.client.get(reverse("tracking:ingredient_update", args=[ing.pk])).status_code, 403)
            self.assertEqual(
                self.client.post(reverse("tracking:ingredient_update", args=[ing.pk]),
                                 {"name": " Tactics", "calories_per_100g": "1"}).status_code, 403)
            self.assertEqual(self.client.post(reverse("tracking:ingredient_delete", args=[ing.pk])).status_code, 403)
        ing.refresh_from_db()
        self.assertEqual(ing.name, "ماکارونی-تست")  # تغییری نکرده

        boss = User.objects.create_superuser("boss", password="a-strong-pass-123")
        self.client.force_login(boss)
        with self.subTest("مدیر — مجاز"):
            r = self.client.post(reverse("tracking:ingredient_update", args=[ing.pk]),
                                 {"name": "ماکارونی-تست-۲", "calories_per_100g": "351",
                                  "protein_g": "4", "carbs_g": "2", "fat_g": "9"})
            self.assertEqual(r.status_code, 302)
            ing.refresh_from_db()
            self.assertEqual(ing.name, "ماکارونی-تست-۲")

    def test_shared_library_visible_to_everyone(self):
        Ingredient.objects.create(name="شیر-تست", calories_per_100g=42)  # ساخته‌شده توسط user
        self.other.refresh_from_db()
        self.client.force_login(self.other)
        r = self.client.get(reverse("tracking:ingredient_list"))
        self.assertIn("شیر-تست", r.content.decode())
