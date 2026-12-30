import uuid

from django.conf import settings
from django.db import models

from cutora.core.models import TimestampedModel
from cutora.shops.models import BarberProfile, Shop, ShopMembership


class Service(TimestampedModel):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="services")
    name = models.CharField(max_length=255)
    duration_min = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="ETB")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "bookings_service"
        indexes = [
            models.Index(fields=["shop", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} - {self.shop.name}"


class WeeklyAvailability(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="barber_availability")
    barber = models.ForeignKey(
        ShopMembership, on_delete=models.CASCADE, related_name="weekly_availability"
    )
    weekday = models.IntegerField(choices=[(i, i) for i in range(7)])
    starts_at = models.TimeField()
    ends_at = models.TimeField()

    class Meta:
        db_table = "bookings_weekly_availability"
        constraints = [
            models.CheckConstraint(
                check=models.Q(starts_at__lt=models.F("ends_at")),
                name="availability_starts_before_ends",
            ),
        ]

    def __str__(self):
        return f"{self.barber} - Day {self.weekday}"


class TimeOff(TimestampedModel):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="time_offs")
    barber = models.ForeignKey(
        ShopMembership, on_delete=models.CASCADE, related_name="time_offs"
    )
    start_dt = models.DateTimeField()
    end_dt = models.DateTimeField()

    class Meta:
        db_table = "bookings_time_off"

    def __str__(self):
        return f"{self.barber} off {self.start_dt} - {self.end_dt}"


class Reservation(TimestampedModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        RESCHEDULE_REQUESTED = "RESCHEDULE_REQUESTED", "Reschedule Requested"
        CHECKED_IN = "CHECKED_IN", "Checked In"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
        NO_SHOW = "NO_SHOW", "No Show"

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="reservations")
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reservations"
    )
    barber = models.ForeignKey(
        ShopMembership, on_delete=models.CASCADE, related_name="reservations"
    )
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="reservations")
    status = models.CharField(
        max_length=30, choices=Status.choices, default=Status.CONFIRMED
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    currency_snapshot = models.CharField(max_length=3, default="ETB")
    notes = models.TextField(blank=True, default="")
    cancel_reason = models.TextField(blank=True, default="")
    reminder_24h_sent_at = models.DateTimeField(null=True, blank=True)
    reminder_2h_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "bookings_reservation"
        indexes = [
            models.Index(fields=["shop", "status", "start_time"]),
            models.Index(fields=["customer", "start_time"]),
            models.Index(fields=["barber", "start_time"]),
        ]

    def __str__(self):
        return f"Reservation {self.id} at {self.shop.name}"
