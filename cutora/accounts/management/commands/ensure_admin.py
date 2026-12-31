"""Create or update the platform superuser from environment variables.

Render's free compute plan has no web shell, so `createsuperuser` cannot be
run interactively against a deployed instance. This command does the same job
non-interactively and idempotently, which makes it safe to call from
buildCommand on every deploy.

It also creates the allauth EmailAddress row that
ACCOUNT_EMAIL_VERIFICATION = "mandatory" checks. createsuperuser does not,
so a superuser made without it cannot log in through the web UI -- the usual
remedy being `set_email <addr> --verified`, which again needs a shell.

Reads:

    ADMIN_EMAIL       required; the login address
    ADMIN_PASSWORD    required; applied on every run, so this env var is the
                      source of truth for the password
    ADMIN_NAME        optional; defaults to the local part of ADMIN_EMAIL

With ADMIN_EMAIL or ADMIN_PASSWORD unset the command does nothing and exits
cleanly, so a deploy that has not configured them still succeeds.

The password is never written to stdout; build logs are retained by the
platform and are visible to anyone with dashboard access.
"""

import os

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from allauth.account.models import EmailAddress


class Command(BaseCommand):
    help = "Create or update the superuser described by the ADMIN_* env vars."

    def handle(self, *args, **options):
        email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD") or ""

        # Checked before opening a transaction: @transaction.atomic on handle()
        # would connect to the database first, so an unconfigured deploy would
        # fail here rather than skipping.
        if not email or not password:
            self.stdout.write(
                "ensure_admin: ADMIN_EMAIL/ADMIN_PASSWORD not set, skipping."
            )
            return

        name = (os.environ.get("ADMIN_NAME") or "").strip() or email.split("@")[0]

        with transaction.atomic():
            self._upsert(email, password, name)

    def _upsert(self, email, password, name):
        User = get_user_model()
        user = User.objects.filter(email__iexact=email).first()
        created = user is None

        if created:
            user = User(email=email, name=name)

        # Declarative: whatever the env vars say is what the account becomes.
        user.set_password(password)
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        # Required, and distinct from is_superuser: core/permissions.py gates
        # the whole /api/v1/platform/ surface on platform_role, and the SPA
        # routes by it too. UserManager.create_superuser sets it, but this
        # builds the User directly, so without this the account would have
        # Django-admin access and no platform access.
        user.platform_role = User.PlatformRole.SUPER_ADMIN
        if not user.name:
            user.name = name

        try:
            user.full_clean(exclude=["password"])
        except ValidationError as exc:
            # Surface the field errors rather than a bare 500 later on.
            self.stderr.write(self.style.ERROR(f"ensure_admin: invalid user: {exc}"))
            raise

        user.save()

        # allauth looks the address up on its own table, not User.email.
        EmailAddress.objects.filter(user=user).exclude(email__iexact=email).delete()
        address, _ = EmailAddress.objects.get_or_create(
            user=user, email=email, defaults={"verified": True, "primary": True}
        )
        address.verified = True
        address.primary = True
        address.save()

        user.email_verified_at = user.email_verified_at or timezone.now()
        user.save(update_fields=["email_verified_at"])

        self.stdout.write(
            self.style.SUCCESS(
                f"ensure_admin: {'created' if created else 'updated'} {user.email} "
                f"(superuser, email verified)"
            )
        )
