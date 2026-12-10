"""فرم‌های احراز هویت و پروفایل — برچسب‌ها و پیام‌ها فارسی.

ثبت‌نام عمومی در این نسخه حذف شده است.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

from apps.jalali_form_fields import JalaliDateField
from apps.tracking.models import Profile

User = get_user_model()


class SignInForm(AuthenticationForm):
    """ورود با نام کاربری/گذرواژه."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "نام کاربری"
        self.fields["password"].label = "گذرواژه"
        self.fields["username"].widget.attrs.update({"class": "form-control", "autofocus": True})
        self.fields["password"].widget.attrs.update({"class": "form-control"})

    # پیام خطای پیش‌فرض جنگو با LANGUAGE_CODE=fa همان فارسی است؛ فقط لحن را روان‌تر می‌کنیم
    error_messages = {
        "invalid_login": "نام کاربری یا گذرواژه اشتباه است. دوباره تلاش کنید.",
        "inactive": "این حساب غیرفعال است.",
    }


class ProfileInfoForm(forms.ModelForm):
    """ویرایش اطلاعات خود کاربر (جاهای خالی مجاز است)."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {"first_name": "نام", "last_name": "نام خانوادگی", "email": "ایمیل"}
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }


class ProfileForm(forms.ModelForm):
    """ویرایش پروفایل سلامت — تاریخ تولد با ورودی وابسته به زبان (شمسی/میلادی)."""

    birth_date = JalaliDateField(label="تاریخ تولد")

    class Meta:
        model = Profile
        fields = (
            "birth_date",
            "height_cm",
            "gender",
            "location",
            "daily_water_goal_ml",
            "daily_calorie_goal",
        )
        widgets = {
            "height_cm": forms.NumberInput(attrs={"class": "form-control", "inputmode": "decimal", "min": 50, "max": 280, "step": "0.1", "placeholder": "مثلاً ۱۷۵"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثلاً تهران"}),
            "daily_water_goal_ml": forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric", "min": 500, "max": 10000, "step": "100"}),
            "daily_calorie_goal": forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric", "min": 1000, "max": 6000, "step": "50"}),
        }
        labels = {
            "birth_date": "تاریخ تولد",
            "height_cm": "قد (سانتی‌متر)",
            "gender": "جنسیت",
            "location": "مکان زندگی",
            "daily_water_goal_ml": "هدف روزانه آب (میلی‌لیتر)",
            "daily_calorie_goal": "هدف روزانه کالری",
        }

    def clean_height_cm(self):
        value = self.cleaned_data.get("height_cm")
        if value is not None and value < 50:
            raise forms.ValidationError("قد باید حداقل ۵۰ سانتی‌متر باشد.")
        return value
