"""
میکسین مشترک پنل مدیریت — همهٔ فیلدهای DateField/DateTimeField مدل‌ها با
فرم فیلد شمسی (apps.jalali_form_fields) رندر می‌شوند؛ یعنی در پنل مدیریت
هم ورودی و نمایش تاریخ شمسی است و پایگاه داده همیشه میلادی می‌ماند.

کلاس‌های ModelAdmin باید از JalaliModelAdmin ارث‌بری کنند.
"""

from django.contrib import admin
from django.db import models as django_models

from apps.jalali_form_fields import JalaliDateField, JalaliDateTimeField


class JalaliModelAdmin(admin.ModelAdmin):
    """تمام DateField/DateTimeFieldهای مدل را به‌طور خودکار شمسی می‌کند."""

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, django_models.DateTimeField):
            kwargs["form_class"] = JalaliDateTimeField
        elif isinstance(db_field, django_models.DateField):
            kwargs["form_class"] = JalaliDateField
        return super().formfield_for_dbfield(db_field, request, **kwargs)
