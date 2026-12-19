"""مدل‌های بیوریتم: ذخیرهٔ تاریخ تولد شخص مقایسه برای هر کاربر.

هر کاربر حداکثر یک «شخص مقایسه» دارد تا تاریخ تولد او پس از خروج از سامانه
نیز باقی بماند. همهٔ دسترسی‌ها در ویوها با فیلتر user=request.user انجام
می‌شود و دادهٔ کاربران دیگر هرگز دیده یا حذف نمی‌شود.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.localization.translations import tr


class TimeStampedModel(models.Model):
    """سری تایم‌استمپ مشترک مدل‌های بیوریتم."""

    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین به‌روزرسانی", auto_now=True)

    class Meta:
        abstract = True


class BiorhythmComparison(TimeStampedModel):
    """تاریخ تولد (و نام اختیاری) شخص دیگری برای مقایسهٔ بیوریتم با کاربر."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="biorhythm_comparison",
        verbose_name="کاربر",
    )
    name = models.CharField("نام شخص (اختیاری)", max_length=120, blank=True)
    birth_date = models.DateField("تاریخ تولد شخص دیگر")

    class Meta:
        verbose_name = "مقایسهٔ بیوریتم"
        verbose_name_plural = "مقایسه‌های بیوریتم"
        ordering = ["user__username"]

    def __str__(self) -> str:
        label = self.name.strip() or tr("شخص مقابل")
        return f"{label} — {self.birth_date.isoformat()}"

    @property
    def display_name(self) -> str:
        return self.name.strip() or tr("شخص مقابل")
