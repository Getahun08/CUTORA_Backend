from rest_framework import serializers

from .models import Reservation, Service, TimeOff, WeeklyAvailability


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "duration_min", "price", "currency", "is_active"]
        read_only_fields = ["id"]


class WeeklyAvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyAvailability
        fields = ["id", "weekday", "starts_at", "ends_at"]
        read_only_fields = ["id"]


class TimeOffSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeOff
        fields = ["id", "start_dt", "end_dt"]
        read_only_fields = ["id"]


class ReservationSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)
    barber_name = serializers.SerializerMethodField()
    cancel_until = serializers.SerializerMethodField()

    class Meta:
        model = Reservation
        fields = [
            "id", "shop_id", "service_name", "barber_name", "status",
            "start_time", "end_time", "price_snapshot", "currency_snapshot",
            "notes", "cancel_reason", "cancel_until", "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]

    def get_barber_name(self, obj):
        profile = getattr(obj.barber, "barber_profile", None)
        return profile.display_name if profile else ""

    def get_cancel_until(self, obj):
        from datetime import timedelta

        cutoff = obj.start_time - timedelta(hours=obj.shop.cancellation_cutoff_hours)
        return cutoff.isoformat()


class ReservationCreateSerializer(serializers.Serializer):
    shop = serializers.SlugField()
    service_id = serializers.UUIDField()
    barber_id = serializers.UUIDField()
    start = serializers.DateTimeField()
    notes = serializers.CharField(max_length=500, required=False, default="")


class AvailabilityQuerySerializer(serializers.Serializer):
    service = serializers.UUIDField()
    barber = serializers.UUIDField(required=False)
    date = serializers.DateField()


class StaffReservationSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Reservation
        fields = [
            "id", "customer_name", "service_name", "status",
            "start_time", "end_time", "notes", "created_at",
        ]
