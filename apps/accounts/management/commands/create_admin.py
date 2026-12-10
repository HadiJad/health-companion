"""Create or verify the default administrator account.

Usage:
    python manage.py create_admin
    python manage.py create_admin --username admin --password 'admin+123'
    python manage.py create_admin --reset          # reset the password

If the user already exists its password is left unchanged (unless --reset is
given) and only staff/superuser access is enforced. install.sh runs this command.
"""
from __future__ import annotations

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()


class Command(BaseCommand):
    help = "Create the default administrator account (default: admin / admin+123)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            default=os.environ.get("ADMIN_USERNAME", "admin"),
            help="Administrator username (default: admin or ADMIN_USERNAME env var)",
        )
        parser.add_argument(
            "--password",
            default=os.environ.get("ADMIN_PASSWORD", "admin+123"),
            help="Administrator password (default: admin+123 or ADMIN_PASSWORD env var)",
        )
        parser.add_argument(
            "--email",
            default=os.environ.get("ADMIN_EMAIL", "admin@example.local"),
            help="Administrator email address",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Reset the password of an existing administrator",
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
                    f"Administrator account '{username}' created/updated "
                    f"(password: {password})"
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"Administrator account '{username}' already exists; password "
                    f"unchanged (use --reset to reset it)."
                )
            )

