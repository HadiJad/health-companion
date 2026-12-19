"""فرم ذخیرهٔ تاریخ تولد شخص مقایسه — ورودی تاریخ وابسته به زبان."""
from __future__ import annotations

from django import forms
from django.utils import timezone

from apps.jalali_form_fields import JalaliDateField

from apps.localization.translations import tr

from .models import BiorhythmComparison


class ComparisonPersonForm(forms.ModelForm):
    """نام اختیاری و تاریخ تولد شخص دیگر؛ در فارسی شمسی و در انگلیسی میلادی."""

    birth_date = JalaliDateField(
        label="تاریخ تولد شخص دیگر",
        help_text="در فارسی تاریخ شمسی و در انگلیسی تاریخ میلادی وارد می‌شود.",
    )

    class Meta:
        model = BiorhythmComparison
        fields = ("name", "birth_date")
        labels = {
            "name": "نام شخص (اختیاری)",
            "birth_date": "تاریخ تولد شخص دیگر",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": 120,
                    "placeholder": "مثلاً نام همسر یا دوست",
                }
            ),
        }

    def clean_birth_date(self):
        value = self.cleaned_data.get("birth_date")
        if value and value > timezone.localdate():
            raise forms.ValidationError(tr("تاریخ تولد نمی‌تواند در آینده باشد."))
        return value
