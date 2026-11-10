"""آزمون‌های فیلترهای شمسی روی صفحه گزارش + خروجی CSV شمسی + مسیر POST بدون جاوااسکریپت."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.tracking.models import WaterLog

User = get_user_model()


class JalaliFilterBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("jf-user", password="a-strong-pass-123")
        self.other = User.objects.create_user("jf-other", password="a-strong-pass-123")
        self.client.force_login(self.user)
        # ۲۰۲۵-۱۱-۰۸ = ۱۴۰۴/۰۸/۱۷ و ۲۰۲۵-۱۱-۱۵ = ۱۴۰۴/۰۸/۲۴
        self.w1 = WaterLog.objects.create(user=self.user, amount_ml=250, logged_at="2025-11-08T09:00")
        self.w2 = WaterLog.objects.create(user=self.user, amount_ml=800, logged_at="2025-11-15T15:30")
        self.foreign = WaterLog.objects.create(user=self.other, amount_ml=4561, logged_at="2025-11-15T11:00")
        self.url = reverse("reports:report", args=["water"])


class JalaliRangeFilterTests(JalaliFilterBase):
    def test_jalali_range_narrows_rows(self):
        r = self.client.get(self.url, {"logged_after": "۱۴۰۴/۰۸/۱۰", "logged_until": "۱۴۰۴/۰۸/۱۸"})
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertIn("۲۵۰", content)      # ۱۷ آبان در بازه
        self.assertNotIn("۸۰۰", content)   # ۲۴ آبان بیرون بازه

    def test_until_without_time_includes_whole_final_day(self):
        r = self.client.get(self.url, {"logged_until": "۱۴۰۴/۰۸/۱۷"})
        content = r.content.decode()
        self.assertIn("۲۵۰", content)      # ۰۹:۰۰ صبح ۱۷ آبان
        self.assertNotIn("۸۰۰", content)   # ۱۵:۳۰ همان... نه! ۲۴ آبان؛ بیرون

    def test_invalid_jalali_shows_persian_error(self):
        r = self.client.get(self.url, {"logged_after": "۱۴۰۴/۰۷/۳۱"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("ماه مهر فقط ۳۰ روز دارد", r.content.decode())

    def test_invalid_jalali_shows_error_and_foreign_data_hidden(self):
        """تاریخ نامعتبر → خطای فارسی؛ داداهٔ کاربر دیگر همیشه پنهان می‌ماند
        (رفتار استاندارد django-filter: فیلتر نامعتبر اعمال نمی‌شود)."""
        r = self.client.get(self.url, {"logged_after": "۱۴۰۴/۰۷/۳۱"})
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertIn("ماه مهر فقط ۳۰ روز دارد", content)
        self.assertNotIn("۴۵۶۱", content)

    def test_gregorian_iso_value_also_allowed(self):
        r = self.client.get(self.url, {"logged_after": "2025-11-10T10:00"})
        content = r.content.decode()
        # با سقف بعد ۱۰ نوامبر، سازگار با پشت‌مرورگرِ input مرورگر
        self.assertNotIn("۴۵۶۱", content)  # دادهٔ غیرم بین‌کاربر همیشه پنهان است

    def test_own_data_only_not_broken_by_jalali_filters(self):
        r = self.client.get(self.url, {"logged_until": "۱۴۰۴/۰۹/۰۱"})
        content = r.content.decode()
        self.assertNotIn("۴۵۶۱", content)  # کاربر دیگر هیچ‌وقت


class JalaliCsvTests(JalaliFilterBase):
    def test_csv_dates_are_jalali_with_persian_digits(self):
        r = self.client.get(self.url, {"csv": "1"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        lines = r.content.decode("utf-8-sig").strip().splitlines()
        # ردیف اول: سرستون؛ بقیه: زمان‌ها شمسی (جدول جدیدترین اول است)
        self.assertEqual(lines[0], "زمان,مقدار (میلی\u200cلیتر)")
        joined = "\n".join(lines)
        self.assertIn("۱۷ آبان ۱۴۰۴", joined)   # 2025-11-08
        self.assertIn("۲۴ آبان ۱۴۰۴", joined)   # 2025-11-15
        self.assertNotIn("2025-11", joined)     # هیچ تاریخ میلادی

    def test_csv_full_page_filters_respect_jalali_params(self):
        rows = "\n".join(self.client.get(
            self.url, {"logged_after": "۱۴۰۴/۰۸/۲۰", "csv": "1"}).content.decode("utf-8-sig").strip().splitlines())
        self.assertIn("۸۰۰", rows)
        self.assertNotIn("۲۵۰", rows)


class PostFallbackTests(JalaliFilterBase):
    """Progressive Enhancement: بدون جاوااسکریپت، POST معمولی صفحه کامل را می‌سازد."""

    def test_post_filters_and_renders_full_page(self):
        r = self.client.post(self.url, {"logged_after": "۱۴۰۴/۰۸/۱۰", "logged_until": "۱۴۰۴/۰۸/۱۸"})
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertIn("<!doctype", content.lower())  # صفحه کامل (نه پارشیال)
        self.assertIn("۲۵۰", content)
        self.assertNotIn("۸۰۰", content)

    def test_post_invalid_jalali_shows_error(self):
        r = self.client.post(self.url, {"logged_after": "۱۴۰۴/۰۷/۳۱"})
        self.assertIn("ماه مهر فقط ۳۰ روز دارد", r.content.decode())

    def test_post_with_htmx_header_renders_partial(self):
        r = self.client.post(self.url, {"logged_after": "۱۴۰۴/۰۸/۱۰", "logged_until": "۱۴۰۴/۰۸/۱۸"},
                             HTTP_HX_REQUEST="true")
        self.assertNotIn("<!doctype", r.content.decode().lower())
        self.assertIn('id="report-panel"', r.content.decode())
