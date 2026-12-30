import uuid

from django.conf import settings
from django.db import models

from cutora.core.models import TimestampedModel


class Shop(TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"

    slug = models.SlugField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    logo_key = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    timezone = models.CharField(max_length=50, default="UTC")
    address = models.TextField(blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    cancellation_cutoff_hours = models.PositiveIntegerField(default=2)
    booking_buffer_min = models.PositiveIntegerField(default=15)
    requires_booking_approval = models.BooleanField(default=False)
    allows_barber_choice = models.BooleanField(default=True)

    class Meta:
        db_table = "shops_shop"

    def __str__(self):
        return self.name


class ShopMembership(TimestampedModel):
    class Role(models.TextChoices):
        SHOP_ADMIN = "SHOP_ADMIN", "Shop Admin"
        BARBER = "BARBER", "Barber"

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "shops_shop_membership"
        unique_together = [("shop", "user", "role")]
        constraints = [
            models.UniqueConstraint(fields=["id", "shop"], name="membership_id_shop_unique"),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.role} at {self.shop.name}"


class BarberProfile(models.Model):
    membership = models.OneToOneField(
        ShopMembership, on_delete=models.CASCADE, primary_key=True, related_name="barber_profile"
    )
    display_name = models.CharField(max_length=255)
    bio = models.TextField(blank=True, default="")
    photo_key = models.CharField(max_length=500, blank=True, default="")
    accepts_walk_ins = models.BooleanField(default=True)

    class Meta:
        db_table = "shops_barber_profile"

    def __str__(self):
        return self.display_name


class ShopHours(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="hours")
    weekday = models.IntegerField(choices=[(i, i) for i in range(7)])
    opens_at = models.TimeField()
    closes_at = models.TimeField()

    class Meta:
        db_table = "shops_shop_hours"
        unique_together = [("shop", "weekday")]

    def __str__(self):
        return f"{self.shop.name} - Day {self.weekday}"


class ShopCustomer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="shop_customers")
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shop_visits"
    )
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_visit_at = models.DateTimeField(auto_now=True)
    visit_count = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "shops_shop_customer"
        unique_together = [("shop", "customer")]

    def __str__(self):
        return f"{self.customer.email} at {self.shop.name}"
