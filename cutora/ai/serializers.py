from rest_framework import serializers

from cutora.accounts.serializers import ConsentSerializer
from cutora.catalog.serializers import HairstyleListSerializer

from .models import AICaptureImage, AIRecommendation, AISession


class AIRecommendationSerializer(serializers.ModelSerializer):
    hairstyle = HairstyleListSerializer(read_only=True)

    class Meta:
        model = AIRecommendation
        fields = ["id", "hairstyle", "rank", "score", "reasons", "considerations"]


class AISessionSerializer(serializers.ModelSerializer):
    recommendations = AIRecommendationSerializer(many=True, read_only=True)

    class Meta:
        model = AISession
        fields = [
            "id", "status", "face_shape", "shape_confidence",
            "questionnaire", "provider", "recommendations",
            "created_at",
        ]
        read_only_fields = ["id", "status", "face_shape", "shape_confidence", "created_at"]


class AISessionCreateSerializer(serializers.Serializer):
    shop_slug = serializers.SlugField()
    consent_id = serializers.UUIDField()
    questionnaire = serializers.JSONField(required=False, default=dict)
    keep_images = serializers.BooleanField(default=False)


class AISessionListSerializer(serializers.ModelSerializer):
    class Meta:
        model = AISession
        fields = ["id", "status", "face_shape", "shape_confidence", "created_at"]


class ConsentCreateSerializer(serializers.Serializer):
    purpose = serializers.ChoiceField(choices=["FACE_ANALYSIS", "TRY_ON"])
    policy_version = serializers.CharField(max_length=20)
