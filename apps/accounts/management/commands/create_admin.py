"""دستور ساخت/اطمینان از حساب مدیر پیش‌فرض.

استفاده:
    python manage.py create_admin
    python manage.py create_admin --username admin --password 'admin+123'
    python manage.py create_admin --reset          # گذرواژه را دوباره تنظیم می‌کند

اگر کاربر از قبل وجود داشته باشد، گذرواژه‌اش تغییر نمی‌کند (مگر --reset)
و فقط دسترسی staff/superuser تضمین می‌شود. این دستور در install.sh اجرا می‌شود.
"""
from __future__ import annotations

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()


class Command(BaseCommand):
    help = "ساخت حساب مدیر پیش‌فرض (پیش‌فرض: admin / admin+123)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            default=os.environ.get("ADMIN_USERNAME", "admin"),
            help="نام کاربری مدیر (پیش‌فرض: admin یا متغیر ADMIN_USERNAME)",
        )
        parser.add_argument(
            "--password",
            default=os.environ.get("ADMIN_PASSWORD", "admin+123"),
            help="گذرواژه مدیر (پیش‌فرض: admin+123 یا متغیر ADMIN_PASSWORD)",
        )
        parser.add_argument(
            "--email",
            default=os.environ.get("ADMIN_EMAIL", "admin@example.local"),
            help="ایمیل مدیر",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="گذرواژه کاربر موجود را هم دوباره تنظیم کن",
        )

    def handle(self, *args, **options):
        username = options["username"]
        password = options["password"]
        email = options["email"]

        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "is_staff": True, "is_superuser": True},
        )

        changed_fields = []
        if not user.is_staff:
            user.is_staff = True
            changed_fields.append("is_staff")
        if not user.is_superuser:
            user.is_superuser = True
            changed_fields.append("is_superuser")
        if changed_fields:
            user.save(update_fields=changed_fields)

        if created or options["reset"]:
            user.set_password(password)
            user.save(update_fields=["password"])
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ حساب مدیر «{username}» ساخته/به‌روزرسانی شد (گذرواژه: {password})"
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"ℹ️ حساب مدیر «{username}» از قبل وجود دارد؛ گذرواژه تغییر نکرد "
                    f"(برای بازنشانی از --reset استفاده کنید)."
                )
            )
