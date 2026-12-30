import uuid

from django.conf import settings
from django.db import models

from cutora.bookings.models import Reservation
from cutora.catalog.models import Hairstyle
from cutora.core.models import TimestampedModel
from cutora.shops.models import Shop, ShopMembership


class StyleOrder(TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    class Source(models.TextChoices):
        CATALOG = "CATALOG", "Catalog"
        FAVORITE = "FAVORITE", "Favorite"
        AI = "AI", "AI Recommendation"

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="orders")
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders"
    )
    hairstyle = models.ForeignKey(
        Hairstyle, on_delete=models.SET_NULL, null=True, related_name="orders"
    )
    style_snapshot = models.JSONField(default=dict)
    barber = models.ForeignKey(
        ShopMembership, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_orders"
    )
    reservation = models.OneToOneField(
        Reservation, on_delete=models.SET_NULL, null=True, blank=True, related_name="order"
    )
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.CATALOG)
    ai_recommendation_id = models.UUIDField(null=True, blank=True)
    instructions = models.TextField(max_length=1000, blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    rejection_reason = models.TextField(blank=True, default="")
    status_changed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "orders_style_order"
        indexes = [
            models.Index(fields=["shop", "status", "created_at"]),
            models.Index(fields=["barber", "status"]),
        ]

    def __str__(self):
        return f"Order {self.id} at {self.shop.name}"


class OrderStatusHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(StyleOrder, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=20, blank=True, default="")
    to_status = models.CharField(max_length=20)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    reason = models.TextField(blank=True, default="")
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "orders_order_status_history"
        indexes = [
            models.Index(fields=["order", "at"]),
        ]

    def __str__(self):
        return f"{self.order_id}: {self.from_status} -> {self.to_status}"
