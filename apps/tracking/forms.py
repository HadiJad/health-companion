"""فرم‌های ثبت سریع مدل‌های ردیابی — تمام فیلدها با کلاس بوت‌استرپ و بین‌المللی‌سازی.

تاریخ‌ها به زبان فعال وارد/نمایش می‌شوند (apps.jalali_form_fields): فارسی شمسی و
انگلیسی میلادی؛ داخل clean() به میلادیِ آگاه-به-تهران تبدیل می‌شوند و پایگاه داده
همیشه میلادی می‌ماند.
"""

from django import forms
from django.forms import inlineformset_factory
from django.utils import timezone

from apps.jalali_form_fields import JalaliDateTimeField

from .models import (
    ExerciseLog,
    FoodIngredient,
    FoodLog,
    Ingredient,
    SleepLog,
    StressLog,
    SupplementLog,
    WaterLog,
    WeightLog,
)

TIME_ATTRS = {"type": "time", "class": "form-control"}
NUMBER_ATTRS = {"class": "form-control", "inputmode": "decimal", "step": "0.1"}
INT_ATTRS = {"class": "form-control", "inputmode": "numeric"}
SELECT_ATTRS = {"class": "form-select"}
TEXT_ATTRS = {"class": "form-control"}


def dt_field(label: str, required: bool = True) -> JalaliDateTimeField:
    """فیلد تاریخ/ساعت وابسته به زبان (فارسی شمسی، انگلیسی میلادی).
    فیلدهای الزامی به‌صورت پیش‌فرض با «اکنون» پیش‌پر می‌شوند."""
    field_kwargs: dict = {"label": label, "required": required}
    if required:
        field_kwargs["initial"] = timezone.now  # callable — در لحظهٔ رندر
    return JalaliDateTimeField(**field_kwargs)


# ------------------------------ وزن ------------------------------
class WeightEntryForm(forms.ModelForm):
    measured_at = dt_field("زمان اندازه‌گیری")

    class Meta:
        model = WeightLog
        fields = ("weight_kg", "measured_at")
        labels = {"weight_kg": "وزن (کیلوگرم)"}
        widgets = {"weight_kg": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 20, "max": 400})}


# ------------------------------ آب ------------------------------
class WaterEntryForm(forms.ModelForm):
    logged_at = dt_field("زمان ثبت")

    class Meta:
        model = WaterLog
        fields = ("amount_ml", "logged_at")
        labels = {"amount_ml": "مقدار آب (میلی‌لیتر)"}
        widgets = {"amount_ml": forms.NumberInput(attrs={**INT_ATTRS, "min": 1, "max": 5000})}


# ------------------------------ ماده غذایی ------------------------------
class IngredientForm(forms.ModelForm):
    class Meta:
        model = Ingredient
        fields = ("name", "calories_per_100g", "protein_g", "carbs_g", "fat_g")
        labels = {
            "name": "نام ماده",
            "calories_per_100g": "کالری در ۱۰۰ گرم",
            "protein_g": "پروتئین (گرم)",
            "carbs_g": "کربوهیدرات (گرم)",
            "fat_g": "چربی (گرم)",
        }
        widgets = {
            "name": forms.TextInput(attrs={**TEXT_ATTRS, "placeholder": "مثلاً برنج سفید"}),
            "calories_per_100g": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 0}),
            "protein_g": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 0}),
            "carbs_g": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 0}),
            "fat_g": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 0}),
        }


class FoodItemForm(forms.ModelForm):
    """یک ردیف ماده در فرم‌ست غذا."""

    class Meta:
        model = FoodIngredient
        fields = ("ingredient", "amount_grams")
        labels = {"ingredient": "ماده", "amount_grams": "مقدار (گرم)"}
        widgets = {
            "ingredient": forms.Select(attrs={"class": "form-select"}),
            "amount_grams": forms.NumberInput(attrs={**NUMBER_ATTRS, "min": 1, "max": 5000}),
        }


# ------------------------------ غذا (همراه با فرم‌ست مواد) ------------------------------
class FoodEntryForm(forms.ModelForm):
    logged_at = dt_field("زمان ثبت")

    class Meta:
        model = FoodLog
        fields = ("meal_type", "title", "logged_at", "location")
        labels = {"meal_type": "وعده", "title": "عنوان غذا", "location": "مکان (اختیاری)"}
        widgets = {
            "meal_type": forms.Select(attrs=SELECT_ATTRS),
            "title": forms.TextInput(attrs={**TEXT_ATTRS, "placeholder": "مثلاً املت اسفناج"}),
            "location": forms.TextInput(attrs=TEXT_ATTRS),
        }


FoodItemFormSet = inlineformset_factory(
    FoodLog,
    FoodIngredient,
    form=FoodItemForm,
    fields=("ingredient", "amount_grams"),
    extra=1,
    can_delete=True,
    labels={"ingredient": "ماده", "amount_grams": "مقدار (گرم)"},
)


# ------------------------------ ورزش ------------------------------
class ExerciseEntryForm(forms.ModelForm):
    start_time = dt_field("شروع")
    end_time = dt_field("پایان")

    class Meta:
        model = ExerciseLog
        fields = ("exercise_type", "intensity", "start_time", "end_time", "location")
        labels = {"exercise_type": "نوع تمرین", "intensity": "شدت", "location": "مکان (اختیاری)"}
        widgets = {
            "exercise_type": forms.Select(attrs=SELECT_ATTRS),
            "intensity": forms.Select(attrs=SELECT_ATTRS),
            "location": forms.TextInput(attrs=TEXT_ATTRS),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_time")
        end = cleaned.get("end_time")
        if start and end and end <= start:
            raise forms.ValidationError("زمان پایان باید بعد از زمان شروع باشد.")
        return cleaned

    def clean_location(self):
        return self.cleaned_data.get("location", "")


# ------------------------------ خواب ------------------------------
class SleepEntryForm(forms.ModelForm):
    bedtime = dt_field("ساعت خوابیدن")
    wake_time = dt_field("ساعت بیداری")

    class Meta:
        model = SleepLog
        fields = ("bedtime", "wake_time", "quality")
        labels = {"quality": "کیفیت خواب"}
        widgets = {"quality": forms.Select(attrs=SELECT_ATTRS)}

    def clean(self):
        cleaned = super().clean()
        bed = cleaned.get("bedtime")
        wake = cleaned.get("wake_time")
        if bed and wake and wake == bed:
            raise forms.ValidationError("زمان بیداری نمی‌تواند دقیقاً برابر زمان خوابیدن باشد.")
        return cleaned


# ------------------------------ دارو/مکمل ------------------------------
class SupplementEntryForm(forms.ModelForm):
    taken_at = dt_field("زمان مصرف واقعی (اختیاری)", required=False)
    scheduled_time = forms.TimeField(
        label="زمان‌بندی مصرف", required=False, widget=forms.TimeInput(attrs=TIME_ATTRS)
    )

    class Meta:
        model = SupplementLog
        fields = ("kind", "name", "dosage", "unit", "scheduled_time", "status", "taken_at")
        labels = {
            "kind": "نوع",
            "name": "نام",
            "dosage": "دوز",
            "unit": "واحد",
            "status": "وضعیت",
        }
        widgets = {
            "kind": forms.Select(attrs=SELECT_ATTRS),
            "name": forms.TextInput(attrs={**TEXT_ATTRS, "placeholder": "مثلاً قرص ویتامین D"}),
            "dosage": forms.TextInput(attrs={**TEXT_ATTRS, "placeholder": "مثلاً ۵۰۰"}),
            "unit": forms.Select(attrs=SELECT_ATTRS),
            "status": forms.Select(attrs=SELECT_ATTRS),
        }


# ------------------------------ استرس ------------------------------
class StressEntryForm(forms.ModelForm):
    logged_at = dt_field("زمان ثبت")

    class Meta:
        model = StressLog
        fields = ("level", "note", "logged_at")
        labels = {"level": "سطح استرس (۱ تا ۱۰)", "note": "یادداشت (اختیاری)"}
        widgets = {
            "level": forms.NumberInput(attrs={**INT_ATTRS, "type": "number", "min": 1, "max": 10, "step": 1}),
            "note": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }
