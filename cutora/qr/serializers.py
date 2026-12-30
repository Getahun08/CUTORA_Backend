from rest_framework import serializers

from .models import QRCode, QRScanDaily


class QRCodeSerializer(serializers.ModelSerializer):
    total_scans = serializers.SerializerMethodField()

    class Meta:
        model = QRCode
        fields = ["id", "code", "label", "is_active", "revoked_at", "total_scans", "created_at"]
        read_only_fields = ["id", "code", "revoked_at", "created_at"]

    def get_total_scans(self, obj):
        return sum(s.count for s in obj.daily_scans.all())


class QRCodeCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = QRCode
        fields = ["label"]


class QRResolveSerializer(serializers.Serializer):
    shop_slug = serializers.CharField()
    shop_name = serializers.CharField()
    is_active = serializers.BooleanField()
