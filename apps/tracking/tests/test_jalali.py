"""آزمون‌های سیستم تاریخ شمسی: تبدیل رفت‌وبرگشت (سال کبیسه)، فرم‌ها، فیلدها و تمپلیت‌فلترها.

قاعدهٔ کلیدی: ذخیره بر حسب میلادی، نمایش بر حسب شمسی؛ تبدیل دوطرفه باید دقیق باشد.
"""

from datetime import date, datetime, timedelta

import jdatetime
from django.template import Context, Template
from django.test import TestCase
from django.utils import timezone

from apps.jalali_form_fields import JalaliDateField, JalaliDateTimeField
from apps.jalali_utils import (
    JalaliParseError,
    jalali_datetime,
    jalali_input_date,
    jalali_input_text,
    jalali_to_gregorian,
    parse_jalali,
    parse_jalali_datetime,
    to_persian_digits,
)

from ..forms import WaterEntryForm, WeightEntryForm
from ..models import WaterLog
from .test_models import make_user


class JalaliRoundTripTests(TestCase):
    """تبدیل رفت‌وبرگشت میلادی ↔ شمسی — شامل سال کبیسه و اسفند ۳۰."""

    def test_gregorian_to_jalali_and_back(self):
        for gregorian in (date(2024, 3, 20), date(2025, 3, 20), date(2026, 3, 21), date(2026, 11, 10)):
            j = jdatetime.date.fromgregorian(date=gregorian)
            back = jalali_to_gregorian(j.year, j.month, j.day)
            self.assertEqual(back, gregorian)

    def test_leap_year_esfand_30_valid(self):
        """۱۴۰۳ کبیسه است؛ اسفند ۳۰ دارد = ۲۰ مارچ ۲۰۲۵."""
        greg = jalali_to_gregorian(1403, 12, 30)
        self.assertEqual(greg, date(2025, 3, 20))

    def test_non_leap_year_esfand_30_invalid(self):
        """۱۴۰۴ کبیسه نیست؛ اسفند ۳۰ نامعتبر است → خطای فارسی."""
        with self.assertRaises(JalaliParseError) as ctx:
            jalali_to_gregorian(1404, 12, 30)
        self.assertIn("اسفند", str(ctx.exception))
        self.assertIn("۲۹", str(ctx.exception))

    def test_day_31_in_30_day_month_invalid(self):
        """۳۱ مهر نامعتبر است (مهر ۳۰ روز دارد)."""
        with self.assertRaises(JalaliParseError) as ctx:
            jalali_to_gregorian(1404, 7, 31)
        self.assertIn("مهر", str(ctx.exception))

    def test_month_out_of_range(self):
        with self.assertRaises(JalaliParseError) as ctx:
            jalali_to_gregorian(1404, 13, 5)
        self.assertIn("ماه", str(ctx.exception))

    def test_parse_with_persian_digits(self):
        got = parse_jalali_datetime("۱۴۰۴/۰۸/۱۹ ۱۴:۳۵")
        self.assertEqual(got, timezone.make_aware(datetime(2025, 11, 10, 14, 35)))

    def test_parse_date_only_returns_date(self):
        got = parse_jalali("1404/8/19")
        self.assertEqual(got, date(2025, 11, 10))

    def test_parse_end_of_day(self):
        got = parse_jalali("۱۴۰۴/۰۸/۱۹", end_of_day=True)
        self.assertEqual(got, timezone.make_aware(datetime(2025, 11, 10, 23, 59, 59)))


    def test_gregorian_iso_still_accepted_for_browser_fallback(self):
        got = parse_jalali_datetime("2026-11-10T09:30")
        self.assertEqual(got, timezone.make_aware(datetime(2026, 11, 10, 9, 30)))

    def test_input_text_round_trip(self):
        aware = timezone.make_aware(datetime(2026, 11, 10, 14, 35))
        text = jalali_input_text(aware)              # «۱۴۰۵/۰۸/۱۹ ۱۴:۳۵»
        self.assertIn("۱۴:۳۵", text)
        back = parse_jalali_datetime(text)
        self.assertEqual(back, aware)

    def test_input_date_round_trip(self):
        d = date(2024, 3, 19)  # درست قبل از نوروز ۱۴۰۳
        text = jalali_input_date(d)
        self.assertEqual(parse_jalali(text), d)

    def test_persian_digit_util(self):
        self.assertEqual(to_persian_digits("1403/05/12 14:0"), "۱۴۰۳/۰۵/۱۲ ۱۴:۰")


class JalaliFormFieldsTests(TestCase):
    """فیلدهای فرم شمسی: خروجی میلادی آگاه، خطای فارسی، خواندن دوباره به شمسی."""

    def test_datetime_field_parses_jalali(self):
        field = JalaliDateTimeField()
        value = field.clean("۱۴۰۴/۰۷/۰۱ ۰۸:۱۵")
        self.assertEqual(value, timezone.make_aware(datetime(2025, 9, 23, 8, 15)))

    def test_datetime_field_end_of_day_for_until_filters(self):
        field = JalaliDateTimeField(whole_day_end=True)
        value = field.clean("۱۴۰۴/۰۷/۰۱")
        self.assertEqual(value, timezone.make_aware(datetime(2025, 9, 23, 23, 59, 59)))

    def test_datetime_field_persian_error_on_invalid_day(self):
        field = JalaliDateTimeField()
        with self.assertRaisesRegex(Exception, "مهر"):
            field.clean("۱۴۰۴/۰۷/۳۱")  # روز ۳۱ در ماه ۳۰ روزه

    def test_date_field_output_is_plain_date(self):
        field = JalaliDateField()
        value = field.clean("۱۳۷۳/۰۳/۲۵")
        self.assertEqual(value, date(1994, 6, 15))

    def test_date_field_empty_allowed_when_not_required(self):
        field = JalaliDateField(required=False)
        self.assertIsNone(field.clean(""))


class QuickFormJalaliInputTests(TestCase):
    """فرم ثبت سریع: تاریخ شمسی وارد می‌شود و پایگاه داده میلادی می‌ماند."""

    def setUp(self):
        self.user = make_user("jf1")

    def test_water_form_accepts_jalali_datetime(self):
        form = WaterEntryForm(data={"amount_ml": "350", "logged_at": "۱۴۰۴/۰۸/۱۹ ۱۰:۰۰"})
        self.assertTrue(form.is_valid(), form.errors)
        logged_at = form.cleaned_data["logged_at"]
        self.assertEqual(logged_at, timezone.make_aware(datetime(2025, 11, 10, 10, 0)))

    def test_weight_form_invalid_jalali_gives_persian_error(self):
        form = WeightEntryForm(data={"weight_kg": "71", "measured_at": "۱۴۰۴/۰۷/۳۱ ۱۰:۰۰"})
        self.assertFalse(form.is_valid())
        self.assertIn("مهر", form.errors["measured_at"][0])     # «مهر» نام ماه
        self.assertIn("۳۰", form.errors["measured_at"][0])      # «۳۰ روز دارد»

    def test_unbound_required_field_defaults_to_now(self):
        form = WaterEntryForm()
        self.assertIsNotNone(form["logged_at"].value())

    def test_stored_instance_is_gregorian_in_db(self):
        form = WaterEntryForm(data={"amount_ml": "250", "logged_at": "۱۴۰۴/۰۸/۱۹ ۱۰:۰۰"})
        self.assertTrue(form.is_valid())
        obj = form.save(commit=False)
        obj.user = self.user
        obj.save()
        row = WaterLog.objects.get(pk=obj.pk)
        # مقدار میلادیِ درست (۱۴۰۴/۰۸/۱۹ = ۲۰۲۵-۱۱-۱۰)
        self.assertEqual(row.logged_at.date(), date(2025, 11, 10))


class JalaliTemplateFilterTests(TestCase):
    """تمپلیت‌فلترهای |jalali و |jalali_datetime با ارقام فارسی."""

    def render(self, template_code: str, context: dict) -> str:
        return Template("{% load jalali_tags %}" + template_code).render(Context(context))

    def test_jalali_filter(self):
        aware = timezone.make_aware(datetime(2026, 11, 10))
        out = self.render("{{ value|jalali }}", {"value": aware})
        self.assertIn("آبان", out)
        self.assertIn("۱۴۰۵", out)
        self.assertIn("۱۹", out)

    def test_jalali_datetime_filter(self):
        aware = timezone.make_aware(datetime(2026, 11, 10, 14, 35))
        out = self.render("{{ value|jalali_datetime }}", {"value": aware})
        self.assertIn("ساعت", out)
        self.assertIn("۱۴:۳۵", out)

    def test_output_never_contains_gregorian_pattern(self):
        aware = timezone.make_aware(datetime(2026, 11, 10, 14, 35))
        out = self.render("{{ value|jalali_datetime }}", {"value": aware})
        self.assertNotIn("2026", out)
        self.assertNotIn("11-10", out)

    def test_naive_values_are_handled(self):
        naive = datetime(2026, 11, 10, 14, 35)
        out = self.render("{{ value|jalali_datetime }}", {"value": naive})
        self.assertIn("۱۴۰۵", out)

    def test_none_brands_dash(self):
        out = self.render("{{ value|jalali }}", {"value": None})
        self.assertEqual(out, "—")

    def test_fa_digits_filter(self):
        out = self.render("{{ value|fa_digits }}", {"value": 42})
        self.assertEqual(out, "۴۲")
