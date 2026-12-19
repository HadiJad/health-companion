"""آزمون‌های مدل مقایسهٔ بیوریتم."""
from __future__ import annotations

from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import translation

from apps.tracking.models import Profile

from ..models import BiorhythmComparison

User = get_user_model()


class BiorhythmComparisonModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("modeluser", password="a-strong-pass-123")

    def test_one_comparison_per_user(self):
        BiorhythmComparison.objects.create(
            user=self.user, name="Alex", birth_date=date(1992, 8, 20)
        )
        obj = self.user.biorhythm_comparison
        self.assertEqual(obj.name, "Alex")
        self.assertEqual(obj.birth_date, date(1992, 8, 20))
        self.assertIn("Alex", str(obj))
        self.assertEqual(obj.display_name, "Alex")
        self.assertIsNotNone(obj.created_at)
        self.assertIsNotNone(obj.updated_at)

    def test_display_name_fallback_is_localized(self):
        obj = BiorhythmComparison.objects.create(
            user=self.user, name="   ", birth_date=date(1992, 8, 20)
        )
        with translation.override("fa"):
            self.assertEqual(obj.display_name, "شخص مقابل")
            self.assertIn("شخص مقابل", str(obj))
        with translation.override("en"):
            self.assertEqual(obj.display_name, "Other person")
            self.assertIn("Other person", str(obj))

    def test_comparison_is_removed_with_user_and_profile_signal(self):
        profile = Profile.objects.get(user=self.user)
        self.assertIsNone(profile.birth_date)
        BiorhythmComparison.objects.create(
            user=self.user, birth_date=date(1992, 8, 20)
        )
        self.user.delete()
        self.assertEqual(BiorhythmComparison.objects.count(), 0)
