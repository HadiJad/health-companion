"""فرم‌های احراز هویت و پروفایل — برچسب‌ها و پیام‌ها فارسی."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password  # noqa: F401 (در راه‌اندازی استفاده می‌شود)

from apps.jalali_form_fields import JalaliDateField
from apps.tracking.models import Profile

User = get_user_model()


class SignUpForm(UserCreationForm):
    """ثبت‌نام با تأیید گذرواژه (password2)."""

    first_name = forms.CharField(label="نام", max_length=150, required=False)
    last_name = forms.CharField(label="نام خانوادگی", max_length=150, required=False)
    email = forms.EmailField(label="ایمیل", required=False)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "نام کاربری"
        self.fields["password1"].label = "گذرواژه"
        self.fields["password2"].label = "تأیید گذرواژه"
        for name in ("username", "first_name", "last_name", "email"):
            self.fields[name].widget.attrs.setdefault("class", "form-control")
            self.fields[name].widget.attrs.setdefault("placeholder", "فقط حروف/عدد انگلیسی" if name == "username" else "")
        self.fields["password1"].widget.attrs.setdefault("class", "form-control")
        self.fields["password2"].widget.attrs.setdefault("class", "form-control")

    def save(self, commit: bool = True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        user.email = self.cleaned_data.get("email", "")
        if commit:
            user.save()
        return user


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
    """ویرایش پروفایل سلامت — تاریخ تولد با ورودی شمسی."""

    birth_date = JalaliDateField(label="تاریخ تولد (شمسی، مثل ۱۳۷۳/۰۳/۲۵)")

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
