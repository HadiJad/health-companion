"""FilterSetهای گزارش‌ها — بازه زمانی و فیلدهای معنادار هر مدل.

بازهٔ تاریخ وابسته به زبان است: در فارسی ورودی شمسی («۱۴۰۳/۰۵/۱۲» یا شمسی+ساعت
«۱۴۰۳/۰۵/۱۲ ۱۴:۰۵») و در انگلیسی میلادی («2026-12-10 14:05»). تبدیل به میلادیِ
آگاه-به-تهران داخل JalaliDateTimeField (لایهٔ مشترک apps.jalali_form_fields)
در زمان پاک‌سازی فرم انجام می‌شود — یعنی «داخل FilterSet و پیش از کوئری» — و
تاریخ نامعتبر پیام خطای فارسی می‌دهد و فیلتر اعمال نمی‌شود.
"""

import django_filters
from django import forms

from apps.jalali_form_fields import JalaliDateTimeField

ATRS_TEXT = {"class": "form-control"}
ATRS_NUMBER = {"class": "form-control", "inputmode": "decimal", "step": "any"}
ATRS_INT = {"class": "form-control", "inputmode": "numeric"}
ATRS_SELECT = {"class": "form-select"}


class JalaliFilter(django_filters.Filter):
    """فیلتر تاریخ وابسته به زبان — منطق پارس/تبدیل داخل فرمِ فیلتر انجام می‌شود."""

    field_class = JalaliDateTimeField


class WeightReportFilter(django_filters.FilterSet):
    measured_after = JalaliFilter(
        field_name="measured_at", lookup_expr="gte", label="از تاریخ (شمسی)"
    )
    # فیلتر «تا» بدون جزء ساعت تا پایان همان روز محاسبه می‌شود
    measured_until = JalaliFilter(
        field_name="measured_at", lookup_expr="lte", label="تا تاریخ (شمسی)", whole_day_end=True
    )
    weight_min = django_filters.NumberFilter(
        field_name="weight_kg", lookup_expr="gte", label="حداقل وزن (کیلوگرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )
    weight_max = django_filters.NumberFilter(
        field_name="weight_kg", lookup_expr="lte", label="حداکثر وزن (کیلوگرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )

    class Meta:
        fields = ["measured_after", "measured_until", "weight_min", "weight_max"]


class WaterReportFilter(django_filters.FilterSet):
    logged_after = JalaliFilter(field_name="logged_at", lookup_expr="gte", label="از تاریخ (شمسی)")
    logged_until = JalaliFilter(field_name="logged_at", lookup_expr="lte", label="تا تاریخ (شمسی)", whole_day_end=True)
    amount_min = django_filters.NumberFilter(
        field_name="amount_ml", lookup_expr="gte", label="حداقل مقدار (میلی‌لیتر)",
        widget=forms.NumberInput(attrs=ATRS_INT),
    )
    amount_max = django_filters.NumberFilter(
        field_name="amount_ml", lookup_expr="lte", label="حداکثر مقدار (میلی‌لیتر)",
        widget=forms.NumberInput(attrs=ATRS_INT),
    )

    class Meta:
        fields = ["logged_after", "logged_until", "amount_min", "amount_max"]


class FoodReportFilter(django_filters.FilterSet):
    logged_after = JalaliFilter(field_name="logged_at", lookup_expr="gte", label="از تاریخ (شمسی)")
    logged_until = JalaliFilter(field_name="logged_at", lookup_expr="lte", label="تا تاریخ (شمسی)", whole_day_end=True)
    meal_type = django_filters.ChoiceFilter(
        choices=[("breakfast", "صبحانه"), ("lunch", "ناهار"), ("dinner", "شام"), ("snack", "میان‌وعده")],
        label="وعده", widget=forms.Select(attrs=ATRS_SELECT),
    )
    title = django_filters.CharFilter(
        field_name="title", lookup_expr="icontains", label="عنوان غذا", widget=forms.TextInput(attrs=ATRS_TEXT)
    )
    location = django_filters.CharFilter(
        field_name="location", lookup_expr="icontains", label="مکان", widget=forms.TextInput(attrs=ATRS_TEXT)
    )

    class Meta:
        fields = ["logged_after", "logged_until", "meal_type", "title", "location"]


class ExerciseReportFilter(django_filters.FilterSet):
    start_after = JalaliFilter(field_name="start_time", lookup_expr="gte", label="شروع از (شمسی)")
    start_until = JalaliFilter(field_name="start_time", lookup_expr="lte", label="شروع تا (شمسی)", whole_day_end=True)
    min_minutes = django_filters.NumberFilter(
        field_name="duration", lookup_expr="gte", label="حداقل مدت (دقیقه)",
        widget=forms.NumberInput(attrs=ATRS_INT), method="filter_min_minutes",
    )
    max_minutes = django_filters.NumberFilter(
        field_name="duration", lookup_expr="lte", label="حداکثر مدت (دقیقه)",
        widget=forms.NumberInput(attrs=ATRS_INT), method="filter_max_minutes",
    )
    exercise_type = django_filters.ChoiceFilter(
        choices=[("walk", "پیاده‌روی"), ("run", "دوییدن"), ("cycling", "دوچرخه‌سواری"), ("swimming", "شنا"), ("gym", "باشگاه/وزنه"), ("yoga", "یوگا"), ("other", "سایر")],
        label="نوع تمرین", widget=forms.Select(attrs=ATRS_SELECT),
    )
    intensity = django_filters.ChoiceFilter(
        choices=[("low", "کم"), ("medium", "متوسط"), ("high", "زیاد")],
        label="شدت", widget=forms.Select(attrs=ATRS_SELECT),
    )

    class Meta:
        fields = ["start_after", "start_until", "min_minutes", "max_minutes", "exercise_type", "intensity"]

    def filter_min_minutes(self, queryset, name, value):
        if value in (None, ""):
            return queryset
        logs = {log.pk: log.duration_minutes for log in queryset}
        keep = [pk for pk, minutes in logs.items() if minutes >= _to_number(value)]
        return queryset.filter(pk__in=keep)

    def filter_max_minutes(self, queryset, name, value):
        if value in (None, ""):
            return queryset
        logs = {log.pk: log.duration_minutes for log in queryset}
        keep = [pk for pk, minutes in logs.items() if minutes <= _to_number(value)]
        return queryset.filter(pk__in=keep)


class SleepReportFilter(django_filters.FilterSet):
    bedtime_after = JalaliFilter(field_name="bedtime", lookup_expr="gte", label="خوابیدن از (شمسی)")
    bedtime_until = JalaliFilter(field_name="bedtime", lookup_expr="lte", label="خوابیدن تا (شمسی)", whole_day_end=True)
    min_hours = django_filters.NumberFilter(
        field_name="hours", lookup_expr="gte", label="حداقل مدت (ساعت)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER), method="filter_min_hours",
    )
    max_hours = django_filters.NumberFilter(
        field_name="hours", lookup_expr="lte", label="حداکثر مدت (ساعت)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER), method="filter_max_hours",
    )
    quality_min = django_filters.NumberFilter(
        field_name="quality", lookup_expr="gte", label="حداقل کیفیت (۱ تا ۵)",
        widget=forms.NumberInput(attrs=ATRS_INT),
    )
    quality = django_filters.NumberFilter(
        field_name="quality", lookup_expr="exact", label="کیفیت دقیق (۱ تا ۵)",
        widget=forms.NumberInput(attrs=ATRS_INT),
    )

    class Meta:
        fields = ["bedtime_after", "bedtime_until", "min_hours", "max_hours", "quality_min", "quality"]

    def filter_min_hours(self, queryset, name, value):
        if value in (None, ""):
            return queryset
        keep = [log.pk for log in queryset if float(log.sleep_duration_hours) >= _to_number(value)]
        return queryset.filter(pk__in=keep)

    def filter_max_hours(self, queryset, name, value):
        if value in (None, ""):
            return queryset
        keep = [log.pk for log in queryset if float(log.sleep_duration_hours) <= _to_number(value)]
        return queryset.filter(pk__in=keep)


class SupplementReportFilter(django_filters.FilterSet):
    taken_after = JalaliFilter(field_name="taken_at", lookup_expr="gte", label="مصرف از (شمسی)")
    taken_until = JalaliFilter(field_name="taken_at", lookup_expr="lte", label="مصرف تا (شمسی)", whole_day_end=True)
    kind = django_filters.ChoiceFilter(
        choices=[("medication", "دارو"), ("vitamin", "ویتامین/مکمل")],
        label="نوع", widget=forms.Select(attrs=ATRS_SELECT),
    )
    status = django_filters.ChoiceFilter(
        choices=[("taken", "مصرف شد"), ("skipped", "صرف نظر شد"), ("pending", "در انتظار")],
        label="وضعیت", widget=forms.Select(attrs=ATRS_SELECT),
    )
    name = django_filters.CharFilter(
        field_name="name", lookup_expr="icontains", label="نام", widget=forms.TextInput(attrs=ATRS_TEXT)
    )

    class Meta:
        fields = ["taken_after", "taken_until", "kind", "status", "name"]


class StressReportFilter(django_filters.FilterSet):
    logged_after = JalaliFilter(field_name="logged_at", lookup_expr="gte", label="از تاریخ (شمسی)")
    logged_until = JalaliFilter(field_name="logged_at", lookup_expr="lte", label="تا تاریخ (شمسی)", whole_day_end=True)
    level_min = django_filters.NumberFilter(
        field_name="level", lookup_expr="gte", label="حداقل سطح", widget=forms.NumberInput(attrs=ATRS_INT)
    )
    level_max = django_filters.NumberFilter(
        field_name="level", lookup_expr="lte", label="حداکثر سطح", widget=forms.NumberInput(attrs=ATRS_INT)
    )
    note = django_filters.CharFilter(
        field_name="note", lookup_expr="icontains", label="جستجو در یادداشت", widget=forms.TextInput(attrs=ATRS_TEXT)
    )

    class Meta:
        fields = ["logged_after", "logged_until", "level_min", "level_max", "note"]


class IngredientReportFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains", label="نام ماده", widget=forms.TextInput(attrs=ATRS_TEXT))
    calories_min = django_filters.NumberFilter(
        field_name="calories_per_100g", lookup_expr="gte", label="حداقل کالری (در ۱۰۰ گرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )
    calories_max = django_filters.NumberFilter(
        field_name="calories_per_100g", lookup_expr="lte", label="حداکثر کالری (در ۱۰۰ گرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )
    protein_min = django_filters.NumberFilter(
        field_name="protein_g", lookup_expr="gte", label="حداقل پروتئین (گرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )
    fat_max = django_filters.NumberFilter(
        field_name="fat_g", lookup_expr="lte", label="حداکثر چربی (گرم)",
        widget=forms.NumberInput(attrs=ATRS_NUMBER),
    )

    class Meta:
        fields = ["name", "calories_min", "calories_max", "protein_min", "fat_max"]


def _to_number(value) -> float:
    """'۵٫۵' یا '5.5' یا عدد → float (فیلترهای عددی تایپ‌شده فارسی هم پذیرفته شوند)."""
    from apps.jalali_utils import to_latin_digits

    if isinstance(value, (int, float)):
        return float(value)
    text = to_latin_digits(str(value)).replace("٫", ".").replace("،", ".").strip()
    return float(text)
