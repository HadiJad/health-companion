"""آزمون‌های احراز هویت و حساب کاربری: ثبت‌نام، ورود/خروج، گذرواژه و پروفایل."""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.tracking.models import Profile

User = get_user_model()

STRONG = "a-strong-pass-123"
ANOTHER_STRONG = "Parvaz#Roshan#91"


def get_flash(response) -> list[str]:
    return [str(m) for m in messages.get_messages(response.wsgi_request)]


def flash_has(response, text: str) -> bool:
    return any(text in m for m in get_flash(response))


class LoginSettingsTests(TestCase):
    def test_login_url_is_configured(self):
        self.assertEqual(reverse("accounts:login"), "/accounts/login/")


class SignUpTests(TestCase):
    def test_signup_page_loads(self):
        r = self.client.get(reverse("accounts:signup"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "نام کاربری")
        self.assertContains(r, "تأیید گذرواژه")

    def test_signup_creates_user_profile_and_logs_in(self):
        r = self.client.post(reverse("accounts:signup"), {
            "username": "sara", "first_name": "سارا", "last_name": "جعفری",
            "email": "sara@example.org", "password1": STRONG, "password2": STRONG,
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], reverse("accounts:profile"))
        user = User.objects.get(username="sara")
        self.assertEqual(user.first_name, "سارا")
        self.assertEqual(user.email, "sara@example.org")
        self.assertTrue(Profile.objects.filter(user=user).exists())  # سیگنال پروفایل ساخت
        self.assertIn("خوش آمدید", get_flash(r)[0])
        # ثبت‌نام کاربر را وارد کرده است
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 200)

    def test_signup_password_mismatch_rejected(self):
        r = self.client.post(reverse("accounts:signup"), {
            "username": "ali", "password1": STRONG, "password2": "different-pass-999",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username="ali").count(), 0)
        form = r.context["form"] if r.context else None
        if form is not None:
            self.assertIn("password2", form.errors)

    def test_signup_weak_password_rejected(self):
        r = self.client.post(reverse("accounts:signup"), {
            "username": "ali", "password1": "123", "password2": "123",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username="ali").count(), 0)

    def test_signup_duplicate_username_rejected(self):
        User.objects.create_user("dupe", password=STRONG)
        r = self.client.post(reverse("accounts:signup"), {
            "username": "dupe", "password1": STRONG, "password2": STRONG,
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username="dupe").count(), 1)

    def test_authenticated_user_redirects_away_from_signup(self):
        user = User.objects.create_user("authed", password=STRONG)
        self.client.force_login(user)
        r = self.client.get(reverse("accounts:signup"))
        self.assertEqual(r["Location"], reverse("dashboard:home"))


class SignInOutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("mari", password=STRONG)

    def test_login_page_loads(self):
        r = self.client.get(reverse("accounts:login"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "نام کاربری")

    def test_login_success_redirects_to_dashboard(self):
        r = self.client.post(reverse("accounts:login"),
                             {"username": "mari", "password": STRONG})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], reverse("dashboard:home"))  # LOGIN_REDIRECT_URL = "/"
        self.assertIn("خوش برگشتید", get_flash(r)[0])

    def test_login_failure_message(self):
        r = self.client.post(reverse("accounts:login"),
                             {"username": "mari", "password": "wrong-pass-123"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("نام کاربری یا گذرواژه اشتباه است", r.content.decode())

    def test_logout_with_post(self):
        self.client.force_login(self.user)
        r = self.client.post(reverse("accounts:logout"))
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_with_get_not_allowed(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("accounts:logout"))
        self.assertEqual(r.status_code, 405)

    def test_dashboards_protected_after_logout(self):
        self.client.force_login(self.user)
        self.client.post(reverse("accounts:logout"))
        r = self.client.get(reverse("dashboard:home"))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith(reverse("accounts:login")))


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("hamid", password=STRONG)
        self.client.force_login(self.user)

    def post_change(self, old, new):
        return self.client.post(reverse("accounts:password_change"),
                                {"old_password": old, "new_password1": new, "new_password2": new})

    def test_page_requires_login(self):
        client = self.client_class()  # کلاینت تازه بدون لاگین
        r = client.get(reverse("accounts:password_change"))
        self.assertEqual(r.status_code, 302)

    def test_change_success(self):
        r = self.post_change(STRONG, ANOTHER_STRONG)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], reverse("accounts:password_change_done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(ANOTHER_STRONG))
        self.assertTrue(flash_has(r, "گذرواژه شما با موفقیت تغییر کرد"))

    def test_change_wrong_old_password(self):
        r = self.post_change("wrong-old-pass-999", ANOTHER_STRONG)
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG))

    def test_change_weak_new_password(self):
        r = self.post_change(STRONG, "123")
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG))

    def test_done_page(self):
        self.assertEqual(self.client.get(reverse("accounts:password_change_done")).status_code, 200)


class ProfileEditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("narg", password=STRONG)
        self.client.force_login(self.user)
        self.url = reverse("accounts:profile")

    def test_requires_login(self):
        client = self.client_class()
        self.assertEqual(client.get(self.url).status_code, 302)

    def test_page_shows_both_forms(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        content = r.content.decode()
        self.assertIn("پروفایل من", content)   # سربرگ صفحه
        self.assertIn("قد (سانتی\u200cمتر)", content)

    def test_post_updates_user_and_profile(self):
        r = self.client.post(self.url, {
            "user-first_name": "نگار", "user-last_name": "رستمی", "user-email": "narg@example.org",
            "profile-birth_date": "1995-06-01", "profile-height_cm": "170.5",
            "profile-gender": "female", "profile-location": "شیراز",
            "profile-daily_water_goal_ml": "2500", "profile-daily_calorie_goal": "2100",
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], reverse("dashboard:home"))
        self.user.refresh_from_db()
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(self.user.first_name, "نگار")
        self.assertEqual(profile.height_cm, 170.5)
        self.assertEqual(profile.daily_water_goal_ml, 2500)
        self.assertEqual(profile.location, "شیراز")
        self.assertTrue(flash_has(r, "پروفایل با موفقیت به‌روزرسانی شد"))

    def test_invalid_height_keeps_old_value(self):
        old = Profile.objects.get(user=self.user).height_cm  # None
        r = self.client.post(self.url, {
            "user-first_name": "", "user-last_name": "", "user-email": "",
            "profile-birth_date": "", "profile-height_cm": "40",
            "profile-gender": "", "profile-location": "",
            "profile-daily_water_goal_ml": "2500", "profile-daily_calorie_goal": "2100",
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Profile.objects.get(user=self.user).height_cm, old)

    def test_invalid_email_rejected(self):
        r = self.client.post(self.url, {
            "user-first_name": "", "user-last_name": "", "user-email": "not-an-email",
            "profile-birth_date": "", "profile-height_cm": "170", "profile-gender": "",
            "profile-location": "", "profile-daily_water_goal_ml": "2000",
            "profile-daily_calorie_goal": "2000",
        })
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "")
