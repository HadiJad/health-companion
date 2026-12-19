"""آزمون‌های فرم تاریخ تولد شخص مقایسه — ورودی وابسته به زبان و اعتبارسنجی."""
from __future__ import annotations

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone, translation

from apps.jalali_utils import jalali_input_date

from ..forms import ComparisonPersonForm
from ..models import BiorhythmComparison

User = get_user_model()


class ComparisonPersonFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("formuser", password="a-strong-pass-123")

    def test_valid_persian_jalali_date(self):
        with translation.override("fa"):
            form = ComparisonPersonForm(
                {"name": "مریم", "birth_date": "۱۳۷۲/۰۵/۱۰"}
            )
            self.assertTrue(form.is_valid(), form.errors)
            obj = form.save(commit=False)
            obj.user = self.user
            obj.save()
        saved = BiorhythmComparison.objects.get(user=self.user)
        self.assertEqual(saved.name, "مریم")
        self.assertEqual(saved.birth_date, date(1993, 8, 1))

    def test_valid_english_gregorian_date(self):
        with translation.override("en"):
            form = ComparisonPersonForm(
                {"name": "Alex", "birth_date": "1990-05-10"}
            )
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["birth_date"], date(1990, 5, 10))

    def test_birth_date_required(self):
        with translation.override("fa"):
            form = ComparisonPersonForm({"name": "Alex", "birth_date": ""})
            self.assertFalse(form.is_valid())
            self.assertIn("birth_date", form.errors)
        with translation.override("en"):
            form = ComparisonPersonForm({"name": "Alex", "birth_date": ""})
            self.assertFalse(form.is_valid())
            self.assertIn("birth_date", form.errors)

    def test_future_birth_date_rejected_in_both_languages(self):
        future_day = timezone.localdate() + timedelta(days=5)
        with translation.override("fa"):
            form = ComparisonPersonForm(
                {
                    "name": "Alex",
                    "birth_date": jalali_input_date(future_day),
                }
            )
            self.assertFalse(form.is_valid())
            self.assertIn("birth_date", form.errors)
            self.assertIn(
                "تاریخ تولد نمی‌تواند در آینده باشد.",
                form.errors["birth_date"],
            )
        with translation.override("en"):
            form = ComparisonPersonForm(
                {"name": "Alex", "birth_date": future_day.isoformat()}
            )
            self.assertFalse(form.is_valid())
            self.assertIn("birth_date", form.errors)

    def test_today_is_accepted(self):
        today = timezone.localdate()
        with translation.override("en"):
            form = ComparisonPersonForm(
                {"name": "", "birth_date": today.isoformat()}
            )
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["birth_date"], today)
            self.assertEqual(form.cleaned_data["name"], "")

    def test_invalid_date_format(self):
        with translation.override("fa"):
            form = ComparisonPersonForm({"name": "Alex", "birth_date": "۱۳۷۲/۱۳/۴۰"})
            self.assertFalse(form.is_valid())
            self.assertIn("birth_date", form.errors)

    def test_name_is_optional_and_limited(self):
        with translation.override("en"):
            form = ComparisonPersonForm(
                {"name": "x" * 121, "birth_date": "1990-05-10"}
            )
            self.assertFalse(form.is_valid())
            self.assertIn("name", form.errors)
            form = ComparisonPersonForm({"birth_date": "1990-05-10"})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["name"], "")

    def test_edit_existing_instance(self):
        existing = BiorhythmComparison.objects.create(
            user=self.user, name="Old", birth_date=date(1992, 8, 20)
        )
        with translation.override("en"):
            form = ComparisonPersonForm(
                {"name": "New", "birth_date": "1993-09-21"}, instance=existing
            )
            self.assertTrue(form.is_valid(), form.errors)
            updated = form.save()
        self.assertEqual(updated.pk, existing.pk)
        self.assertEqual(updated.name, "New")
        self.assertEqual(updated.birth_date, date(1993, 9, 21))
        self.assertEqual(BiorhythmComparison.objects.filter(user=self.user).count(), 1)
