"""
سیگنال‌ها — ساخت خودکار Profile برای هر کاربر جدید.
توجه: سن در هیچ‌جایی ذخیره نمی‌شود؛ فقط birth_date نگهداری می‌شود.
"""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_ensure_profile(sender, instance, created, **kwargs):
    """برای هر کاربر تازه‌ساخته یک پروفایل خالی می‌سازد."""
    if created:
        from apps.tracking.models import Profile  # import محلی برای جلوگیری از وابستگی چرخشی

        Profile.objects.get_or_create(user=instance)
