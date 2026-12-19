"""آزمون‌های ویوی صفحهٔ مستقل بیوریتم، ذخیره/حذف شخص مقابل و داشبورد."""
from __future__ import annotations

from datetime import date, timedelta
from html.parser import HTMLParser
import re

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from apps.jalali_utils import jalali_input_date
from apps.tracking.models import Profile

from ..models import BiorhythmComparison
from ..services import ALL_KEYS, PRIMARY_KEYS

User = get_user_model()
PAST_BIRTH = date(1990, 5, 10)
PERSIAN_RANGE = range(0x0600, 0x06FF)


class _VisibleText(HTMLParser):
    """استخراج متن قابل‌مشاهده و ویژگی‌های ترجمه‌پذیر برای بررسی نبود متن فارسی."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style"}:
            self.skip += 1
            return
        if self.skip:
            return
        for name, value in attrs:
            if name.lower() in {"title", "aria-label", "placeholder", "alt"} and value:
                self.parts.append(value)

    def handle_startendtag(self, tag, attrs):
        if self.skip:
            return
        for name, value in attrs:
            if name.lower() in {"title", "aria-label", "placeholder", "alt"} and value:
                self.parts.append(value)

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style"} and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def visible_text_without_persian(testcase, html: str) -> str:
    parser = _VisibleText()
    parser.feed(html)
    text = "\n".join(parser.parts)
    persian = sorted({char for char in text if ord(char) in PERSIAN_RANGE})
    testcase.assertFalse(persian, f"Unexpected Persian characters: {persian}")
    return text


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BiorhythmViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "bioview", password="a-strong-pass-123"
        )
        cls.other = User.objects.create_user(
            "bioother", password="a-strong-pass-123"
        )
        Profile.objects.filter(user=cls.user).update(birth_date=PAST_BIRTH)

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse("biorhythm:home")

    def _switch(self, language: str) -> None:
        response = self.client.post(
            reverse("set_language"),
            {"language": language, "next": self.url},
        )
        self.assertEqual(response.status_code, 302)

    def _post_comparison(self, **extra):
        payload = {
            "action": "save_comparison",
            "name": "Alex",
            "birth_date": "۱۳۷۰/۰۱/۰۱",
            "future": "30",
            "cycle": "physical",
        }
        payload.update(extra)
        return self.client.post(self.url, payload)

    def test_anonymous_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("accounts:login")))
        response = self.client.post(
            self.url, {"action": "save_comparison", "birth_date": "1370/01/01"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("accounts:login")))
        self.assertEqual(BiorhythmComparison.objects.count(), 0)

    def test_page_without_birth_date_shows_guidance_and_no_charts(self):
        bare = User.objects.create_user("biobare", password="a-strong-pass-123")
        self.client.force_login(bare)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIsNone(response.context["report"])
        self.assertIsNone(response.context["birth_date"])
        self.assertIn("تاریخ تولد شما در پروفایل ثبت نشده است", content)
        self.assertIn(reverse("accounts:profile"), content)
        self.assertNotIn('id="user-chart-data"', content)
        self.assertEqual(content.count("data-cycle-card="), 0)
        # بخش مقایسه و راهنما همچنان در دسترس است
        self.assertIn("مقایسه با شخص دیگر", content)
        self.assertIn("راهنمای کامل بیوریتم", content)

    def test_page_with_birth_date_renders_full_analysis_and_chart_assets(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        report = response.context["report"]
        self.assertIsNotNone(report)
        self.assertTrue(report["available"])
        self.assertEqual(report["future_days"], 30)
        self.assertEqual(report["range_days"], 61)
        self.assertEqual(len(report["cards"]), len(ALL_KEYS))
        self.assertEqual(content.count("data-cycle-card="), len(ALL_KEYS))
        self.assertEqual(content.count("data-biorhythm-toggle="), len(ALL_KEYS))
        self.assertIn('id="user-chart-data"', content)
        self.assertNotIn('id="comparison-chart-data"', content)
        self.assertIn("static/js/biorhythm.js", content)
        self.assertIn("vendor/js/chart.umd.min.js", content)
        self.assertIn("data-biorhythm-print", content)
        self.assertIn("data-biorhythm-pdf", content)
        self.assertIn("کمینهٔ بازه", content)
        self.assertIn("بیشینهٔ بازه", content)
        self.assertIn("امروز:", content)
        self.assertIn("میانگین", content)
        self.assertIn("نمودار بیوریتم شما", content)
        # بدون شخص مقایسه، نمودار مقایسه ساخته نمی‌شود
        self.assertIsNone(response.context["comparison"])
        self.assertIsNone(response.context["comparison_report"])
        self.assertIn("ذخیره تاریخ تولد", content)

    def test_page_is_fully_offline_without_external_urls(self):
        response = self.client.get(self.url)
        content = response.content.decode()
        self.assertNotIn("http://", content)
        self.assertNotIn("https://", content)
        for forbidden in ("cdn.", "unpkg", "jsdelivr", "cdnjs", "googleapis", "gstatic"):
            self.assertNotIn(forbidden, content.lower())

    def test_future_range_query_and_fallbacks(self):
        response = self.client.get(self.url, {"future": "60"})
        self.assertEqual(response.context["future_days"], 60)
        self.assertEqual(response.context["report"]["range_days"], 91)
        response = self.client.get(self.url, {"future": "90"})
        self.assertEqual(response.context["future_days"], 90)
        self.assertEqual(response.context["report"]["range_days"], 121)
        for bad in ("10", "45", "120", "abc", "-30"):
            response = self.client.get(self.url, {"future": bad})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["future_days"], 30)
        response = self.client.get(self.url, {"cycle": "not-a-cycle"})
        self.assertEqual(response.context["selected_cycle"], "physical")
        response = self.client.get(self.url, {"cycle": "emotional"})
        self.assertEqual(response.context["selected_cycle"], "emotional")
        # بدون شخص مقابل، انتخاب چرخه فقط در فرم/پارامتر حفظ می‌شود
        self.assertIsNone(response.context["comparison_report"])

    def test_render_has_selected_options(self):
        response = self.client.get(self.url, {"future": "60"})
        content = response.content.decode()
        self.assertIn('<option value="60" selected>', content)
        self.assertNotIn('<option value="30" selected>', content)

    def test_save_comparison_persists_and_redirects_with_params(self):
        response = self._post_comparison(future="60", cycle="emotional")
        expected = f"{self.url}?future=60&cycle=emotional"
        self.assertRedirects(
            response, expected, fetch_redirect_response=False
        )
        obj = BiorhythmComparison.objects.get(user=self.user)
        self.assertEqual(obj.name, "Alex")
        self.assertEqual(obj.birth_date, date(1991, 3, 21))
        self.assertEqual(BiorhythmComparison.objects.count(), 1)

    def test_save_comparison_shows_success_message_and_comparison_chart(self):
        response = self.client.post(
            self.url,
            {
                "action": "save_comparison",
                "name": "Alex",
                "birth_date": "۱۳۷۰/۰۱/۰۱",
                "future": "60",
                "cycle": "emotional",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        messages = [str(message) for message in response.context["messages"]]
        self.assertIn("تاریخ تولد شخص مقایسه ذخیره شد.", messages)
        content = response.content.decode()
        comparison = response.context["comparison_report"]
        self.assertIsNotNone(comparison)
        self.assertEqual(comparison["other_name"], "Alex")
        self.assertEqual(comparison["selected_cycle"], "emotional")
        self.assertEqual(comparison["future_days"], 60)
        self.assertEqual(comparison["chart"]["cycle"], "emotional")
        self.assertEqual(len(comparison["chart"]["labels"]), 91)
        self.assertEqual(content.count("biorhythm-comparison-item"), len(ALL_KEYS))
        self.assertIn('id="comparison-chart-data"', content)
        self.assertIn("نمودار مقایسه", content)
        self.assertIn("تحلیل مقایسه‌ای", content)
        self.assertIn("فاز مخالف", content)
        self.assertIn("Alex", content)

    def test_update_comparison_keeps_single_record(self):
        self._post_comparison()
        first = BiorhythmComparison.objects.get(user=self.user)
        response = self._post_comparison(name="Updated", birth_date="۱۳۷۲/۰۵/۱۰")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BiorhythmComparison.objects.filter(user=self.user).count(), 1)
        obj = BiorhythmComparison.objects.get(user=self.user)
        self.assertEqual(obj.pk, first.pk)
        self.assertEqual(obj.name, "Updated")
        self.assertEqual(obj.birth_date, date(1993, 8, 1))

    def test_empty_optional_name_uses_localized_fallback(self):
        self._post_comparison(name="   ")
        response = self.client.get(self.url)
        comparison = response.context["comparison_report"]
        self.assertEqual(comparison["other_name"], "شخص مقابل")
        self.assertIn("شخص مقابل", response.content.decode())
        self.assertIsNotNone(response.context["comparison"])

    def test_invalid_future_date_does_not_save(self):
        future_day = timezone.localdate() + timedelta(days=10)
        response = self.client.post(
            self.url,
            {
                "action": "save_comparison",
                "name": "Alex",
                "birth_date": jalali_input_date(future_day),
                "future": "30",
                "cycle": "physical",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BiorhythmComparison.objects.filter(user=self.user).exists())
        self.assertIn(
            "تاریخ تولد نمی‌تواند در آینده باشد",
            response.content.decode(),
        )
        self.assertIsNone(response.context["comparison_report"])

    def test_missing_or_invalid_birth_date_shows_form_errors(self):
        response = self._post_comparison(birth_date="")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BiorhythmComparison.objects.exists())
        response = self._post_comparison(birth_date="۱۳۷۰/۱۳/۴۰")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BiorhythmComparison.objects.exists())

    def test_delete_comparison(self):
        BiorhythmComparison.objects.create(
            user=self.user, name="Alex", birth_date=date(1991, 3, 21)
        )
        response = self.client.post(
            self.url,
            {
                "action": "delete_comparison",
                "future": "90",
                "cycle": "intellectual",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BiorhythmComparison.objects.filter(user=self.user).exists())
        messages = [str(message) for message in response.context["messages"]]
        self.assertIn("تاریخ تولد شخص مقایسه حذف شد.", messages)
        self.assertIsNone(response.context["comparison_report"])
        self.assertEqual(response.context["future_days"], 90)
        self.assertEqual(response.context["selected_cycle"], "intellectual")
        self.assertEqual(response.redirect_chain[-1][0], f"{self.url}?future=90&cycle=intellectual")

    def test_delete_without_existing_record_is_safe(self):
        response = self.client.post(
            self.url, {"action": "delete_comparison", "future": "30"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(BiorhythmComparison.objects.exists())

    def test_unknown_action_redirects_without_changes(self):
        BiorhythmComparison.objects.create(
            user=self.user, name="Keep", birth_date=date(1991, 3, 21)
        )
        response = self.client.post(
            self.url,
            {
                "action": "something-else",
                "name": "Changed",
                "birth_date": "۱۳۷۰/۰۱/۰۱",
                "future": "60",
                "cycle": "emotional",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], f"{self.url}?future=60&cycle=emotional")
        obj = BiorhythmComparison.objects.get(user=self.user)
        self.assertEqual(obj.name, "Keep")

    def test_comparison_persists_after_logout_and_login(self):
        self._post_comparison(name="Persisted")
        self.client.logout()
        self.assertTrue(
            self.client.login(username="bioview", password="a-strong-pass-123")
        )
        response = self.client.get(self.url, {"cycle": "intellectual"})
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["comparison"])
        self.assertIsNotNone(response.context["comparison_report"])
        self.assertEqual(response.context["comparison"].name, "Persisted")
        self.assertEqual(response.context["comparison_report"]["selected_cycle"], "intellectual")
        self.assertIn('id="comparison-chart-data"', response.content.decode())

    def test_saved_comparison_without_user_birth_date_shows_info_note(self):
        bare = User.objects.create_user("biobare2", password="a-strong-pass-123")
        BiorhythmComparison.objects.create(
            user=bare, name="OtherName", birth_date=date(1992, 8, 20)
        )
        self.client.force_login(bare)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIsNotNone(response.context["comparison"])
        self.assertIsNone(response.context["comparison_report"])
        self.assertIn(
            "تاریخ تولد شخص مقایسه ذخیره شده است؛ برای دیدن تحلیل مقایسه‌ای، ابتدا تاریخ تولد خود را در پروفایل ثبت کنید.",
            content,
        )
        self.assertIn("OtherName", content)
        self.assertNotIn('id="comparison-chart-data"', content)

    def test_users_are_isolated(self):
        BiorhythmComparison.objects.create(
            user=self.other, name="SecretPerson", birth_date=date(1992, 8, 20)
        )
        response = self.client.get(self.url)
        content = response.content.decode()
        self.assertIsNone(response.context["comparison"])
        self.assertNotIn("SecretPerson", content)
        # ذخیرهٔ کاربر نباید رکورد دیگری را تغییر دهد
        self._post_comparison(name="Mine")
        self.assertEqual(
            BiorhythmComparison.objects.get(user=self.other).name, "SecretPerson"
        )
        self.assertEqual(BiorhythmComparison.objects.get(user=self.user).name, "Mine")
        # حذف کاربر فقط رکورد خودش را پاک می‌کند
        self.client.post(self.url, {"action": "delete_comparison"})
        self.assertFalse(BiorhythmComparison.objects.filter(user=self.user).exists())
        self.assertTrue(
            BiorhythmComparison.objects.filter(
                user=self.other, name="SecretPerson"
            ).exists()
        )
        # حذف کاربر دیگر رکورد کاربر را دست نمی‌زند
        self.client.force_login(self.other)
        self.client.post(self.url, {"action": "delete_comparison"})
        self.assertFalse(BiorhythmComparison.objects.filter(user=self.other).exists())

    def test_english_page_and_gregorian_input(self):
        self._switch("en")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('lang="en"', content)
        self.assertIn('dir="ltr"', content)
        self.assertIn("Biorhythm", content)
        self.assertIn("Comparison with another person", content)
        visible_text_without_persian(self, content)
        response = self.client.post(
            self.url,
            {
                "action": "save_comparison",
                "name": "Alex",
                "birth_date": "1990-05-10",
                "future": "60",
                "cycle": "emotional",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        obj = BiorhythmComparison.objects.get(user=self.user)
        self.assertEqual(obj.birth_date, date(1990, 5, 10))
        content = response.content.decode()
        visible_text_without_persian(self, content)
        self.assertIn("Comparison chart", content)
        self.assertNotIn("تاریخ تولد", content)
        self.assertNotIn("مقایسه با شخص دیگر", re.sub(r"<!--.*?-->", "", content, flags=re.S))
        self.assertIsNotNone(response.context["comparison_report"])

    def test_english_future_date_error_is_localized(self):
        self._switch("en")
        future_day = timezone.localdate() + timedelta(days=3)
        response = self.client.post(
            self.url,
            {
                "action": "save_comparison",
                "name": "Alex",
                "birth_date": future_day.isoformat(),
                "future": "30",
                "cycle": "physical",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BiorhythmComparison.objects.filter(user=self.user).exists())
        with translation.override("en"):
            self.assertIn(
                "Date of birth cannot be in the future.",
                response.content.decode(),
            )


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BiorhythmDashboardIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "biodash", password="a-strong-pass-123"
        )
        cls.bare = User.objects.create_user(
            "biodashbare", password="a-strong-pass-123"
        )
        Profile.objects.filter(user=cls.user).update(birth_date=PAST_BIRTH)

    def test_dashboard_data_includes_biorhythm(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:data"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("biorhythm", payload)
        data = payload["biorhythm"]
        self.assertTrue(data["available"])
        self.assertEqual(len(data["labels"]), 61)
        self.assertEqual([ds["key"] for ds in data["datasets"]], list(PRIMARY_KEYS))
        self.assertEqual(len(data["today"]), 3)

        self.client.force_login(self.bare)
        payload = self.client.get(reverse("dashboard:data")).json()
        self.assertFalse(payload["biorhythm"]["available"])

    def test_dashboard_home_shows_chart_card_and_link(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("biorhythm-chart", content)
        self.assertIn("dashboard-biorhythm-card", content)
        self.assertIn("biorhythm-canvas-wrap dashboard-biorhythm-canvas", content)
        self.assertNotIn('style="position: relative; height: 260px;"', content)
        self.assertIn("row g-3 mt-0", content)
        self.assertIn(reverse("biorhythm:home"), content)
        self.assertTrue(response.context["biorhythm"]["available"])
        self.assertEqual(len(response.context["biorhythm"]["datasets"]), 3)

        self.client.force_login(self.bare)
        response = self.client.get(reverse("dashboard:home"))
        content = response.content.decode()
        self.assertFalse(response.context["biorhythm"]["available"])
        self.assertIn("برای مشاهدهٔ نمودار بیوریتم", content)
        self.assertIn(reverse("biorhythm:home"), content)

    def test_nav_contains_biorhythm_link(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:home"))
        content = response.content.decode()
        self.assertIn(f'href="{reverse("biorhythm:home")}"', content)
        self.assertIn("بیوریتم", content)
