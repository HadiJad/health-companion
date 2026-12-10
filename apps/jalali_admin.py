"""
میکسین مشترک پنل مدیریت — همهٔ فیلدهای DateField/DateTimeField مدل‌ها با
فرم فیلد مشترک (apps.jalali_form_fields) رندر می‌شوند؛ یعنی در پنل مدیریت
هم در فارسی ورودی/نمایش شمسی است و در انگلیسی میلادی، و پایگاه داده همیشه میلادی می‌ماند.

کلاس‌های ModelAdmin باید از JalaliModelAdmin ارث‌بری کنند.
"""

from django.contrib import admin
from django.db import models as django_models

from apps.jalali_form_fields import (
    JalaliDateField,
    JalaliDateTimeField,
    JalaliDateTimeInput,
)


class JalaliModelAdmin(admin.ModelAdmin):
    """تمام DateField/DateTimeFieldهای مدل را به‌طور خودکار وابسته به زبان می‌کند."""

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, django_models.DateTimeField):
            kwargs["form_class"] = JalaliDateTimeField
            # ویجت پیش‌فرض ادمین (تاریخ/ساعت جدا) را با تقویم تاریخ+ساعت خودمان
            # جایگزین می‌کنیم تا در فارسی شمسی و در انگلیسی میلادی باشد.
            kwargs["widget"] = JalaliDateTimeInput()
        elif isinstance(db_field, django_models.DateField):
            kwargs["form_class"] = JalaliDateField
            kwargs["widget"] = JalaliDateTimeInput(date_only=True)
        return super().formfield_for_dbfield(db_field, request, **kwargs)
