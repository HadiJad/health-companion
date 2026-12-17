"""آزمون‌های دو‌زبانه بودن پروژه، حذف ثبت‌نام و دستور ساخت مدیر."""
from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from django.utils import translation

from apps.localization.dates import local_date, local_datetime
from apps.localization.translations import translate
from apps.tracking.models import Profile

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
        self.assertContains(response, "سلامت یار")
        self.assertContains(response, "logout-icon")
        self.assertContains(response, 'lang="fa"')
        self.assertContains(response, 'dir="rtl"')

    def test_persian_login_page_uses_salamat_yar_brand(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertContains(response, "سلامت یار")
        self.assertNotContains(response, "Health Companion")

    def test_manifest_is_language_aware(self):
        response = self.client.get(reverse("dashboard:manifest"))
        self.assertContains(response, "سلامت یار")
        self.assertNotContains(response, "Health Companion")

        self.switch("en")
        response = self.client.get(reverse("dashboard:manifest"))
        self.assertContains(response, "Health Companion")
        self.assertNotContains(response, "سلامت یار")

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
        self.assertIn('data-picker-mode="gregorian"', content)
        self.assertIn("gregorian-input", content)
        self.assertNotIn("data-jalali-datepicker", content)
        self.assertNotIn("مثلاً ۱۴۰۴/۰۸/۱۹", content)

    def test_forms_use_jalali_picker_in_persian(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("tracking:weight_create"))
        content = response.content.decode()
        self.assertIn('data-picker-mode="jalali"', content)
        self.assertIn("jalali-input", content)
        self.assertIn("مثلاً ۱۴۰۴/۰۸/۱۹", content)

    def test_profile_birth_date_follows_language(self):
        Profile.objects.filter(user=self.user).update(birth_date=date(1994, 6, 15))
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, "تاریخ تولد")
        self.assertContains(response, "۲۵ خرداد ۱۳۷۳")

        self.switch("en")
        response = self.client.get(reverse("accounts:profile"))
        content = response.content.decode()
        self.assertIn("Date of birth", content)
        self.assertIn("1994-06-15", content)
        self.assertNotIn("۲۵ خرداد ۱۳۷۳", content)

    def test_report_filters_follow_language(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("reports:report", args=["weight"]))
        content = response.content.decode()
        self.assertIn("از تاریخ (شمسی)", content)
        self.assertIn('data-picker-mode="jalali"', content)

        self.switch("en")
        response = self.client.get(reverse("reports:report", args=["weight"]))
        content = response.content.decode()
        self.assertIn("From date", content)
        self.assertNotIn("Jalali", content)
        self.assertIn('data-picker-mode="gregorian"', content)

    def test_admin_datetime_fields_follow_language(self):
        self.user.is_staff = True
        self.user.is_superuser = True
        self.user.save(update_fields=["is_staff", "is_superuser"])
        self.client.force_login(self.user)

        response = self.client.get(reverse("admin:tracking_weightlog_add"))
        content = response.content.decode()
        self.assertIn('data-picker-mode="jalali"', content)
        self.assertIn("jalali-input", content)

        self.switch("en")
        response = self.client.get(reverse("admin:tracking_weightlog_add"))
        content = response.content.decode()
        self.assertIn('data-picker-mode="gregorian"', content)
        self.assertIn("gregorian-input", content)
        self.assertNotIn("data-jalali-datepicker", content)


class GeoLanguageTests(TestCase):
    """انتخاب خودکار زبان بر اساس کشور IP کاربر."""

    def setUp(self):
        self.login_url = reverse("accounts:login")

    def test_iran_ip_shows_persian(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="2.144.0.1")
        self.assertContains(response, "سلامت یار")
        self.assertNotContains(response, "Health Companion")

    def test_iran_ipv6_shows_persian(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="2a14:ef80::1")
        self.assertContains(response, "سلامت یار")

    def test_foreign_ip_shows_english(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="8.8.8.8")
        self.assertContains(response, "Sign in to Health Companion")
        self.assertNotContains(response, "ورود به Health Companion")

    def test_foreign_ipv6_shows_english(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="2001:4860:4860::8888")
        self.assertContains(response, "Sign in to Health Companion")

    def test_private_ip_defaults_to_persian(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="192.168.1.5")
        self.assertContains(response, "سلامت یار")

    def test_country_header_has_priority_over_ip(self):
        response = self.client.get(
            self.login_url, REMOTE_ADDR="8.8.8.8", HTTP_CF_IPCOUNTRY="IR"
        )
        self.assertContains(response, "سلامت یار")

        response = self.client.get(
            self.login_url, REMOTE_ADDR="2.144.0.1", HTTP_CF_IPCOUNTRY="US"
        )
        self.assertContains(response, "Sign in to Health Companion")

    def test_unknown_country_header_falls_back_to_ip(self):
        response = self.client.get(
            self.login_url, REMOTE_ADDR="8.8.8.8", HTTP_CF_IPCOUNTRY="XX"
        )
        self.assertContains(response, "Sign in to Health Companion")

    def test_forwarded_for_is_used_behind_proxy(self):
        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_FORWARDED_FOR="8.8.8.8, 10.0.0.1",
        )
        self.assertContains(response, "Sign in to Health Companion")

        response = self.client.get(
            self.login_url,
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_FORWARDED_FOR="2.144.0.1, 10.0.0.1",
        )
        self.assertContains(response, "سلامت یار")

    def test_manual_language_choice_is_not_overridden(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "fa"
        response = self.client.get(self.login_url, REMOTE_ADDR="8.8.8.8")
        self.assertContains(response, "سلامت یار")

        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
        response = self.client.get(self.login_url, REMOTE_ADDR="2.144.0.1")
        self.assertContains(response, "Sign in to Health Companion")

    @override_settings(GEO_LANGUAGE_ENABLED=False)
    def test_can_disable_auto_language(self):
        response = self.client.get(self.login_url, REMOTE_ADDR="8.8.8.8")
        self.assertContains(response, "سلامت یار")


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
