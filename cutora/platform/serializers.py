from rest_framework import serializers

from cutora.accounts.models import User
from cutora.audit.models import AuditLog
from cutora.catalog.models import Category, Hairstyle
from cutora.shops.models import Shop


class PlatformShopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ["id", "slug", "name", "status", "email", "created_at"]
        read_only_fields = ["id", "slug", "created_at"]


class PlatformUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "name", "platform_role", "is_active", "date_joined"]
        read_only_fields = ["id", "email", "date_joined"]


class PlatformCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]
        read_only_fields = ["id"]


class PlatformStyleLibrarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Hairstyle
        fields = [
            "id", "name", "slug", "description", "length", "maintenance",
            "hair_types", "face_fit", "typical_minutes",
        ]
        read_only_fields = ["id"]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="")

    class Meta:
        model = AuditLog
        fields = ["id", "actor_email", "actor_role", "action", "target_type", "target_id", "metadata", "at"]


class AIConfigSerializer(serializers.Serializer):
    active_provider = serializers.CharField(max_length=50)
    face_photo_max_days = serializers.IntegerField(min_value=1, max_value=90)
    measurement_retention_days = serializers.IntegerField(min_value=30)


class PlatformMetricsSerializer(serializers.Serializer):
    total_shops = serializers.IntegerField()
    active_shops = serializers.IntegerField()
    total_users = serializers.IntegerField()
    total_orders = serializers.IntegerField()
    total_reservations = serializers.IntegerField()
