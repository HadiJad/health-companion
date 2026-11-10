"""آزمون‌های گزارش‌ها: فیلترها، CSV، HTMX، صفحه‌بندی و جداسازی کاربران."""

import csv
import io
import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.reports.registry import REPORTS
from apps.tracking.models import Ingredient, WaterLog

User = get_user_model()


class ReportsBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ruser", password="a-strong-pass-123")
        self.other = User.objects.create_user("rother", password="a-strong-pass-123")
        self.client.force_login(self.user)
        # داده‌های کاربر جاری
        self.w1 = WaterLog.objects.create(user=self.user, amount_ml=250, logged_at="2026-11-08T09:00")
        self.w2 = WaterLog.objects.create(user=self.user, amount_ml=800, logged_at="2026-11-08T15:30")
        # داده کاربر دیگر — هیچ‌وقت نباید در گزارش‌ها دیده شود
        self.foreign = WaterLog.objects.create(user=self.other, amount_ml=4561, logged_at="2026-11-08T11:00")


class AccessTests(ReportsBase):
    def test_index_requires_login(self):
        self.client.logout()
        r = self.client.get(reverse("reports:index"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("accounts:login")))

    def test_report_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("reports:report", args=["water"])).status_code, 302)

    def test_index_lists_all_reports(self):
        r = self.client.get(reverse("reports:index"))
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        for slug in sorted(REPORTS):
            self.assertIn(reverse("reports:report", args=[slug]), content)

    def test_all_reports_render(self):
        for slug in sorted(REPORTS):
            with self.subTest(slug):
                r = self.client.get(reverse("reports:report", args=[slug]))
                self.assertEqual(r.status_code, 200)


class WaterReportTests(ReportsBase):
    def test_shows_own_rows_only(self):
        r = self.client.get(reverse("reports:report", args=["water"]))
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertIn("۲۵۰", content)    # رکورد خودمان
        self.assertNotIn("۴۵۶۱", content)  # کاربر دیگر

    def test_amount_filter_narrows(self):
        r = self.client.get(reverse("reports:report", args=["water"]), {"amount_min": "400"})
        content = r.content.decode()
        self.assertNotIn("۲۵۰", content)
        self.assertIn("۸۰۰", content)

    def test_date_filter_valid_or_error_free(self):
        r = self.client.get(reverse("reports:report", args=["water"]), {"logged_until": "2026-11-08T12:00"})
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertNotIn("۸۰۰", content)   # ساعت ۱۵:۳۰ بعد از سقف فیلتر
        self.assertIn("۲۵۰", content)

    def test_unknown_filter_value_is_ignored_gracefully(self):
        r = self.client.get(reverse("reports:report", args=["water"]), {"amount_min": "not-a-number"})
        self.assertEqual(r.status_code, 200)


class CsvExportTests(ReportsBase):
    def parse_csv(self, response):
        text = response.content.decode("utf-8-sig")  # BOM حذف می‌شود
        return list(csv.reader(io.StringIO(text)))

    def test_csv_bom_and_headers(self):
        r = self.client.get(reverse("reports:report", args=["water"]), {"csv": "1"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r["Content-Type"])
        self.assertIn("water-log.csv", r["Content-Disposition"])
        self.assertTrue(r.content.startswith(b"\xef\xbb\xbf"))
        rows = self.parse_csv(r)
        self.assertEqual(rows[0], ["زمان", "مقدار (میلی\u200cلیتر)"])

    def test_csv_contains_only_own_data(self):
        rows = self.parse_csv(self.client.get(reverse("reports:report", args=["water"]), {"csv": "1"}))
        self.assertEqual(len(rows) - 1, 2)          # فقط دو رکورد خودمان
        joined = "\n".join("،".join(row) for row in rows)
        self.assertIn("۲۵۰", joined)
        self.assertNotIn("۴۵۶۱", joined)

    def test_csv_respected_filters(self):
        rows = self.parse_csv(self.client.get(
            reverse("reports:report", args=["water"]), {"amount_min": "400", "csv": "1"}))
        self.assertEqual(len(rows) - 1, 1)
        self.assertIn("۸۰۰", rows[1][1])

    def test_boolean_csv_flag(self):
        r = self.client.get(reverse("reports:report", args=["water"]), {"csv": "true"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")


class HtmxPanelTests(ReportsBase):
    def _panel_content(self):
        return self.client.get(
            reverse("reports:report", args=["water"]),
            HTTP_HX_REQUEST="true").content.decode()

    def test_htmx_request_renders_partial_only(self):
        content = self._panel_content()
        self.assertIn('id="report-panel"', content)
        self.assertNotIn("<!doctype", content.lower())

    def test_plain_get_renders_full_page(self):
        r = self.client.get(reverse("reports:report", args=["water"]))
        self.assertIn("<!doctype", r.content.decode().lower())

    def test_full_page_wraps_partial(self):
        full = self.client.get(reverse("reports:report", args=["water"])).content.decode()
        partial = self._panel_content()
        # فرم فیلتر مشترک در هر دو نسخه است
        self.assertIn("اعمال فیلتر", full)
        self.assertIn("اعمال فیلتر", partial)

    def test_partial_has_no_layout_chrome(self):
        r = self.client.get(reverse("reports:report", args=["water"]), HTTP_HX_REQUEST="true")
        content = r.content.decode()
        self.assertIn('id="report-panel"', content)
        self.assertNotIn("<!doctype", content.lower())


class PaginationTests(ReportsBase):
    def setUp(self):
        super().setUp()
        for i in range(25):  # مجموع ۲۷ رکورد (۲۵ + ۲ قبلی)
            WaterLog.objects.create(user=self.user, amount_ml=100 + i,
                                    logged_at=f"2026-11-07T0{i % 7 + 1}:00")

    def rows_count_on(self, page: str | None) -> int:
        qs = {} if page is None else {"page": page}
        r = self.client.get(reverse("reports:report", args=["water"]), qs)
        html = r.content.decode()
        return len(re.findall(r"<tr>", html)) - 1  # منهای ردیف سر ستون‌ها

    def test_first_page_limited(self):
        self.assertEqual(self.rows_count_on(None), 15)

    def test_second_page_remaining(self):
        self.assertEqual(self.rows_count_on("2"), 12)


class IngredientReportTests(ReportsBase):
    def test_ingredient_report_filtering(self):
        Ingredient.objects.create(name="نارگیل-تست", calories_per_100g=354, protein_g=3)
        Ingredient.objects.create(name="خیار-تست", calories_per_100g=15, protein_g=1)
        r = self.client.get(reverse("reports:report", args=["ingredient"]), {"calories_max": "100"})
        content = r.content.decode()
        self.assertIn("خیار-تست", content)
        self.assertNotIn("نارگیل-تست", content)
