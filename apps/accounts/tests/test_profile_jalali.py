"""آزمون ثبت پروفایل با تاریخ تولد شمسی و نمایش اطلاعات شمسی در صفحه پروفایل."""

from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.tracking.models import Profile

User = get_user_model()


class ProfileJalaliTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("pj", password="a-strong-pass-123")
        self.client.force_login(self.user)
        self.url = reverse("accounts:profile")

    def _payload(self, birth_date="۱۳۷۳/۰۳/۲۵"):
        return {
            "user-first_name": "آزمون",
            "user-last_name": "کاربر",
            "user-email": "pj@example.local",
            "profile-birth_date": birth_date,
            "profile-height_cm": "175",
            "profile-gender": "male",
            "profile-location": "تهران",
            "profile-daily_water_goal_ml": "2200",
            "profile-daily_calorie_goal": "2100",
        }

    def test_birth_date_jalali_input_accepted_and_stored_gregorian(self):
        r = self.client.post(self.url, self._payload())
        self.assertRedirects(r, reverse("dashboard:home"))
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.birth_date, date(1994, 6, 15))  # ۱۳۷۳/۰۳/۲۵

    def test_invalid_jalali_birth_date_shows_persian_error(self):
        # ۳۱ مهر نامعتبر است (مهر ۳۰ روز دارد)
        r = self.client.post(self.url, self._payload(birth_date="۱۳۷۳/۰۷/۳۱"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("ماه مهر فقط ۳۰ روز دارد", r.content.decode())
        self.assertFalse(Profile.objects.filter(user=self.user, birth_date__isnull=False).exists())

    def test_profile_page_shows_age_and_birth_date_jalali(self):
        Profile.objects.filter(user=self.user).update(birth_date=date(1994, 6, 15), height_cm="175")
        r = self.client.get(self.url)
        content = r.content.decode()
        self.assertIn("سن محاسبه‌شده", content)
        age = Profile.objects.get(user=self.user).age
        # سن باید با ارقام فارسی همراه «سال» دیده شود — نه خط تیره
        self.assertIn(f"{age}".translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")), content)
        self.assertIn("سال", content)
        self.assertIn("تاریخ تولد (شمسی)", content)
        self.assertIn("۲۵ خرداد", content)  # ۱۳۷۳/۰۳/۲۵
