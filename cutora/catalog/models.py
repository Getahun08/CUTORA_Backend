import uuid

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models

from cutora.core.models import TimestampedModel
from cutora.shops.models import Shop


class Category(TimestampedModel):
    shop = models.ForeignKey(
        Shop, on_delete=models.CASCADE, related_name="categories", null=True, blank=True
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100)

    class Meta:
        db_table = "catalog_category"
        unique_together = [("shop", "slug")]

    def __str__(self):
        return self.name


class Hairstyle(TimestampedModel):
    class Length(models.TextChoices):
        SHORT = "SHORT", "Short"
        MEDIUM = "MEDIUM", "Medium"
        LONG = "LONG", "Long"

    class Maintenance(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="hairstyles")
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="hairstyles"
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    description = models.TextField(blank=True, default="")
    length = models.CharField(max_length=10, choices=Length.choices, default=Length.MEDIUM)
    maintenance = models.CharField(
        max_length=10, choices=Maintenance.choices, default=Maintenance.MEDIUM
    )
    hair_types = ArrayField(
        models.CharField(max_length=20), default=list, blank=True
    )
    face_fit = models.JSONField(default=dict, blank=True)
    typical_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    source_template_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "catalog_hairstyle"
        unique_together = [("shop", "slug")]
        indexes = [
            models.Index(fields=["shop", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.shop.name})"


class HairstyleImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hairstyle = models.ForeignKey(Hairstyle, on_delete=models.CASCADE, related_name="images")
    storage_key = models.CharField(max_length=500)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    alt_text = models.CharField(max_length=255, blank=True, default="")
    is_primary = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "catalog_hairstyle_image"
        ordering = ["sort_order"]

    def __str__(self):
        return f"Image for {self.hairstyle.name}"


class Favorite(models.Model):
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites"
    )
    hairstyle = models.ForeignKey(Hairstyle, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "catalog_favorite"
        unique_together = [("customer", "hairstyle")]

    def __str__(self):
        return f"{self.customer.email} -> {self.hairstyle.name}"
