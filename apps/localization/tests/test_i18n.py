"""آزمون‌های دو‌زبانه بودن پروژه، حذف ثبت‌نام و دستور ساخت مدیر."""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import NoReverseMatch, reverse
from django.utils import translation

from apps.localization.dates import local_date, local_datetime
from apps.localization.translations import translate

User = get_user_model()

PERSIAN_RANGE = range(0x0600, 0x06FF)


def has_persian(text: str) -> bool:
    return any(ord(char) in PERSIAN_RANGE for char in text)


class SignUpRemovedTests(TestCase):
    def test_signup_url_does_not_exist(self):
        with self.assertRaises(NoReverseMatch):
            reverse("accounts:signup")

    def test_signup_path_returns_404(self):
        self.assertEqual(self.client.get("/accounts/signup/").status_code, 404)

    def test_login_page_has_no_signup_link(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertNotContains(response, "/accounts/signup/")


class DateLocalizationTests(TestCase):
    def test_persian_dates_are_jalali(self):
        with translation.override("fa"):
            text = local_date(date(2026, 12, 10))
            self.assertIn("۱۴۰۵", text)  # آذر ۱۴۰۵
            self.assertTrue(has_persian(text))
            self.assertTrue(has_persian(local_datetime(date(2026, 12, 10))))

    def test_english_dates_are_gregorian(self):
        with translation.override("en"):
            text = local_date(date(2026, 12, 10))
            self.assertIn("2026", text)
            self.assertFalse(has_persian(text))
            self.assertFalse(has_persian(local_datetime(date(2026, 12, 10))))

    def test_translate_helper(self):
        with translation.override("fa"):
            self.assertEqual(translate("داشبورد"), "داشبورد")
        with translation.override("en"):
            self.assertEqual(translate("داشبورد"), "Dashboard")
            self.assertEqual(translate("متن ناشناخته"), "متن ناشناخته")


class LanguageSwitchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("languser", password="a-strong-pass-123")

    def switch(self, language):
        return self.client.post(
            reverse("set_language"), {"language": language, "next": "/"},
        )

    def test_default_language_is_persian(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:home"))
        self.assertContains(response, "نمره سلامت امروز")
        self.assertContains(response, 'lang="fa"')
        self.assertContains(response, 'dir="rtl"')

    def test_switch_to_english_translates_dashboard(self):
        self.client.force_login(self.user)
        self.switch("en")
        response = self.client.get(reverse("dashboard:home"))
        content = response.content.decode()
        self.assertIn("Today's health score", content)
        self.assertIn("Dashboard", content)
        self.assertIn('lang="en"', content)
        self.assertIn('dir="ltr"', content)
        self.assertNotIn("نمره سلامت امروز", content)
        # واحدها و برچسب‌های نمودار هم انگلیسی‌اند
        self.assertNotIn("میلی‌لیتر", content)

    def test_switch_back_to_persian(self):
        self.client.force_login(self.user)
        self.switch("en")
        self.switch("fa")
        response = self.client.get(reverse("dashboard:home"))
        self.assertContains(response, "نمره سلامت امروز")
        self.assertNotContains(response, "Today's health score")

    def test_anonymous_login_page_in_english(self):
        self.switch("en")
        response = self.client.get(reverse("accounts:login"))
        self.assertContains(response, "Sign in to Health Companion")
        self.assertContains(response, "Username")
        self.assertNotContains(response, "ورود به Health Companion")

    def test_forms_use_gregorian_inputs_in_english(self):
        self.client.force_login(self.user)
        self.switch("en")
        response = self.client.get(reverse("tracking:weight_create"))
        content = response.content.decode()
        self.assertIn("YYYY-MM-DD HH:MM", content)
        self.assertNotIn("data-jalali-datepicker", content)
        self.assertNotIn("مثلاً ۱۴۰۴/۰۸/۱۹", content)


class DefaultAdminCommandTests(TestCase):
    def test_creates_admin_with_default_password(self):
        call_command("create_admin", verbosity=0)
        user = User.objects.get(username="admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.check_password("admin+123"))

    def test_does_not_reset_existing_password_without_reset_flag(self):
        User.objects.create_user("admin", password="different-pass-123")
        call_command("create_admin", verbosity=0)
        user = User.objects.get(username="admin")
        self.assertTrue(user.check_password("different-pass-123"))
        self.assertTrue(user.is_superuser)

    def test_reset_flag_sets_password_again(self):
        User.objects.create_user("admin", password="different-pass-123")
        call_command("create_admin", reset=True, verbosity=0)
        user = User.objects.get(username="admin")
        self.assertTrue(user.check_password("admin+123"))
