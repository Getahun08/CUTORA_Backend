from rest_framework import serializers

from cutora.catalog.serializers import HairstyleImageSerializer

from .models import OrderStatusHistory, StyleOrder


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.name", read_only=True, default="")

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "from_status", "to_status", "actor_name", "reason", "at"]


class StyleOrderSerializer(serializers.ModelSerializer):
    style_name = serializers.SerializerMethodField()
    style_image = serializers.SerializerMethodField()
    barber_name = serializers.SerializerMethodField()
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = StyleOrder
        fields = [
            "id", "shop_id", "style_name", "style_image", "style_snapshot",
            "barber_name", "source", "instructions", "status",
            "rejection_reason", "status_changed_at", "status_history",
            "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]

    def get_style_name(self, obj):
        return obj.style_snapshot.get("name", "")

    def get_style_image(self, obj):
        return obj.style_snapshot.get("primary_image", "")

    def get_barber_name(self, obj):
        if obj.barber and hasattr(obj.barber, "barber_profile"):
            return obj.barber.barber_profile.display_name
        return ""


class OrderCreateSerializer(serializers.Serializer):
    shop_slug = serializers.SlugField()
    hairstyle_id = serializers.UUIDField()
    barber_id = serializers.UUIDField(required=False, allow_null=True)
    reservation_id = serializers.UUIDField(required=False, allow_null=True)
    source = serializers.ChoiceField(choices=StyleOrder.Source.choices, default=StyleOrder.Source.CATALOG)
    ai_recommendation_id = serializers.UUIDField(required=False, allow_null=True)
    instructions = serializers.CharField(max_length=1000, required=False, default="")


class StaffOrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    style_name = serializers.SerializerMethodField()
    style_image = serializers.SerializerMethodField()

    class Meta:
        model = StyleOrder
        fields = [
            "id", "customer_name", "style_name", "style_image",
            "instructions", "status", "source", "rejection_reason",
            "status_changed_at", "created_at",
        ]

    def get_style_name(self, obj):
        return obj.style_snapshot.get("name", "")

    def get_style_image(self, obj):
        return obj.style_snapshot.get("primary_image", "")


class OrderRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)
