"""Change a user's email address and/or mark it verified.

createsuperuser does not create the allauth EmailAddress row that
ACCOUNT_EMAIL_VERIFICATION = "mandatory" checks, so a fresh superuser cannot
log in through the web UI until one exists. This command fixes that, and can
also correct a mistyped address.

    python manage.py set_email old@example.com --new you@gmail.com --verified
    python manage.py set_email you@gmail.com --unverified
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from allauth.account.models import EmailAddress


class Command(BaseCommand):
    help = "Change a user's email address and/or its verified state."

    def add_arguments(self, parser):
        parser.add_argument("email", help="Current email address of the user.")
        parser.add_argument("--new", dest="new_email", help="Replace with this address.")
        parser.add_argument(
            "--verified", action="store_true", help="Mark the address verified."
        )
        parser.add_argument(
            "--unverified", action="store_true", help="Mark the address unverified."
        )

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        current = options["email"].strip().lower()
        new_email = (options.get("new_email") or "").strip().lower()

        if options["verified"] and options["unverified"]:
            raise CommandError("Pass --verified or --unverified, not both.")

        try:
            user = User.objects.get(email__iexact=current)
        except User.DoesNotExist:
            raise CommandError(f"No user with email {current!r}.")

        target = new_email or user.email

        if new_email and User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
            raise CommandError(f"Another user already uses {new_email!r}.")

        if new_email:
            user.email = new_email
            self.stdout.write(f"email: {current} -> {new_email}")

        # Collapse any stale allauth rows onto the target address.
        EmailAddress.objects.filter(user=user).exclude(email__iexact=target).delete()
        address, created = EmailAddress.objects.get_or_create(
            user=user, email=target, defaults={"verified": False, "primary": True}
        )
        address.primary = True

        if options["verified"]:
            address.verified = True
            user.email_verified_at = user.email_verified_at or timezone.now()
        elif options["unverified"]:
            address.verified = False
            user.email_verified_at = None

        address.save()
        user.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"{user.email}: verified={address.verified} primary={address.primary} "
                f"({'created' if created else 'updated'})"
            )
        )
