import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    class PlatformRole(models.TextChoices):
        NONE = "NONE", "None"
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=30, blank=True, default="")
    platform_role = models.CharField(
        max_length=20, choices=PlatformRole.choices, default=PlatformRole.NONE
    )
    email_verified_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "accounts_user"

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        super().save(*args, **kwargs)


class CustomerProfile(models.Model):
    class HairType(models.TextChoices):
        STRAIGHT = "STRAIGHT", "Straight"
        WAVY = "WAVY", "Wavy"
        CURLY = "CURLY", "Curly"
        COILY = "COILY", "Coily"

    class Thickness(models.TextChoices):
        THIN = "THIN", "Thin"
        MEDIUM = "MEDIUM", "Medium"
        THICK = "THICK", "Thick"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, primary_key=True, related_name="customer_profile"
    )
    hair_type = models.CharField(
        max_length=20, choices=HairType.choices, blank=True, default=""
    )
    thickness = models.CharField(
        max_length=20, choices=Thickness.choices, blank=True, default=""
    )
    preferences = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_customer_profile"

    def __str__(self):
        return f"Profile for {self.user.email}"


class ConsentRecord(models.Model):
    class Purpose(models.TextChoices):
        FACE_ANALYSIS = "FACE_ANALYSIS", "Face Analysis"
        TRY_ON = "TRY_ON", "Virtual Try-On"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="consents")
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    policy_version = models.CharField(max_length=20)
    granted_at = models.DateTimeField(auto_now_add=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_consent_record"
        indexes = [
            models.Index(fields=["user", "purpose"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.purpose}"
