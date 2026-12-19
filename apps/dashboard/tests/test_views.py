"""آزمون‌های ویوهای داشبورد: دسترسی، JSON نمودارها، سرویس‌ورکر و آفلاین."""

from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.tracking.models import MealPlan, MealPlanEntry, WaterLog

from apps.dashboard import services

User = get_user_model()


def at(hour: int, minute: int = 0):
    from datetime import datetime, time, timedelta

    from django.utils import timezone

    day = timezone.localdate()
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


class DashboardAuthGateTests(TestCase):
    def test_home_anonymous_redirects_to_login(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("accounts:login")))

    def test_data_json_anonymous_redirects_to_login(self):
        self.assertEqual(self.client.get(reverse("dashboard:data")).status_code, 302)


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("duser", password="a-strong-pass-123")
        self.other = User.objects.create_user("dother", password="a-strong-pass-123")
        self.client.force_login(self.user)

    def test_home_renders_with_score(self):
        WaterLog.objects.create(user=self.user, amount_ml=800, logged_at=at(9))
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "نمره سلامت")  # کارت نمره سلامت
        self.assertContains(r, "برنامه غذایی امروز")
        self.assertContains(r, "هنوز برنامه غذایی نساخته‌اید")
        self.assertContains(r, reverse("tracking:meal_plan"))

    def test_dashboard_medication_card_has_no_log_button(self):
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        supplement_url = reverse("tracking:supplement_create")
        # فقط دکمهٔ سریع بالای داشبورد لینک ثبت دارو دارد، نه کارت «دارو و مکمل امروز».
        self.assertEqual(content.count(f'href="{supplement_url}"'), 1)
        medication_card = content.split("دارو و مکمل امروز", 1)[1].split(
            "برنامه غذایی امروز", 1
        )[0]
        self.assertNotIn(supplement_url, medication_card)
        self.assertNotIn("ثبت دارو", medication_card)

    def test_dashboard_shows_todays_meals_from_active_plan(self):
        today = timezone.localdate()
        plan = MealPlan.objects.create(
            user=self.user,
            title="برنامه غذایی هفتگی",
            period_type=MealPlan.PeriodType.WEEK,
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=1),
        )
        meals = {
            "breakfast": "کره و مربا",
            "lunch": "قیمه پلو با مرغ",
            "dinner": "کوکو سیب‌زمینی",
        }
        for meal_type, name in meals.items():
            MealPlanEntry.objects.create(
                plan=plan, date=today, meal_type=meal_type, food_name=name
            )
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "برنامه غذایی امروز")
        for name in meals.values():
            self.assertContains(r, name)
        self.assertContains(r, reverse("tracking:meal_plan_detail", args=[plan.pk]))
        self.assertNotContains(r, "برنامه‌ای برای امروز ندارید")

    def test_dashboard_shows_latest_plan_when_not_active_today(self):
        today = timezone.localdate()
        plan = MealPlan.objects.create(
            user=self.user,
            title="برنامه غذایی ماهانه",
            period_type=MealPlan.PeriodType.MONTH,
            start_date=today - timedelta(days=40),
            end_date=today - timedelta(days=10),
        )
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "برنامه غذایی ماهانه")
        self.assertContains(r, "برنامه‌ای برای امروز ندارید")
        self.assertContains(r, reverse("tracking:meal_plan_detail", args=[plan.pk]))

    def test_dashboard_meal_plan_is_per_user(self):
        today = timezone.localdate()
        plan = MealPlan.objects.create(
            user=self.other,
            title="برنامه محرمانه دیگری",
            period_type=MealPlan.PeriodType.WEEK,
            start_date=today,
            end_date=today + timedelta(days=6),
        )
        MealPlanEntry.objects.create(
            plan=plan,
            date=today,
            meal_type="breakfast",
            food_name="غذای محرمانه دیگری",
        )
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "غذای محرمانه دیگری")
        self.assertNotContains(r, "برنامه محرمانه دیگری")
        self.assertContains(r, "هنوز برنامه غذایی نساخته‌اید")

    def test_data_json_structure(self):
        r = self.client.get(reverse("dashboard:data"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/json")
        payload = r.json()
        self.assertEqual(
            set(payload.keys()),
            {"weight", "water", "sleep", "exercise", "stress", "meals", "biorhythm"},
        )
        self.assertFalse(payload["biorhythm"]["available"])
        self.assertEqual(len(payload["water"]["labels"]), 7)

    def test_data_json_is_per_user(self):
        WaterLog.objects.create(user=self.user, amount_ml=600, logged_at=at(8))
        WaterLog.objects.create(user=self.other, amount_ml=4561, logged_at=at(8, 30))
        payload = self.client.get(reverse("dashboard:data")).json()
        self.assertEqual(sum(payload["water"]["amounts"]), 600)
        self.assertNotIn(4561, payload["water"]["amounts"])

    def test_offline_page_needs_no_login(self):
        r = self.client.get(reverse("dashboard:offline"))
        self.assertEqual(r.status_code, 200)

    def test_sw_js_served_at_root(self):
        client = self.client
        response = client.get("/sw.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/javascript; charset=utf-8")
        self.assertEqual(response["Cache-Control"], "no-cache")
        self.assertContains(response, b"CACHE")

    def test_pwa_manifest_exists_in_static(self):
        self.assertTrue((Path(settings.BASE_DIR / "static" / "manifest.json")).exists())
        self.assertTrue((Path(settings.BASE_DIR / "static" / "sw.js")).exists())

    def test_json_payload_matches_service(self):
        WaterLog.objects.create(user=self.user, amount_ml=300, logged_at=at(10))
        expected = services.dashboard_chart_data(User.objects.get(pk=self.user.pk))
        payload = self.client.get(reverse("dashboard:data")).json()
        self.assertEqual(payload["water"]["amounts"][-1], expected["water"]["amounts"][-1])
