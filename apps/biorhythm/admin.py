"""ثبت مدل مقایسهٔ بیوریتم در پنل مدیریت."""
from __future__ import annotations

from django.contrib import admin

from apps.jalali_admin import JalaliModelAdmin
from apps.localization.dates import local_date, local_datetime

from .models import BiorhythmComparison


@admin.register(BiorhythmComparison)
class BiorhythmComparisonAdmin(JalaliModelAdmin):
    list_display = ("user", "name", "birth_date_jalali", "updated_at_jalali")
    search_fields = ("user__username", "name")

    @admin.display(description="تاریخ تولد شخص دیگر", ordering="birth_date")
    def birth_date_jalali(self, obj: BiorhythmComparison) -> str:
        return local_date(obj.birth_date)

    @admin.display(description="آخرین به‌روزرسانی", ordering="updated_at")
    def updated_at_jalali(self, obj: BiorhythmComparison) -> str:
        return local_datetime(obj.updated_at)
