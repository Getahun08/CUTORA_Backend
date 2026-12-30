from rest_framework import serializers

from .models import Category, Favorite, Hairstyle, HairstyleImage


class HairstyleImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = HairstyleImage
        fields = ["id", "url", "storage_key", "width", "height", "alt_text", "is_primary", "sort_order"]
        read_only_fields = ["id", "url"]

    def get_url(self, obj):
        from django.conf import settings
        if obj.storage_key:
            return f"{settings.PUBLIC_MEDIA_BASE_URL}/{obj.storage_key}"
        return ""


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]
        read_only_fields = ["id"]


class HairstyleListSerializer(serializers.ModelSerializer):
    primary_image = serializers.SerializerMethodField()
    category_name = serializers.CharField(source="category.name", read_only=True, default="")
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Hairstyle
        fields = [
            "id", "name", "slug", "category_name", "length", "maintenance",
            "hair_types", "typical_minutes", "primary_image", "is_favorited",
        ]

    def get_primary_image(self, obj):
        img = obj.images.filter(is_primary=True).first()
        if not img:
            img = obj.images.first()
        if img:
            return HairstyleImageSerializer(img).data
        return None

    def get_is_favorited(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(
                customer=request.user, hairstyle=obj
            ).exists()
        return False


class HairstyleDetailSerializer(serializers.ModelSerializer):
    images = HairstyleImageSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Hairstyle
        fields = [
            "id", "name", "slug", "description", "category", "length",
            "maintenance", "hair_types", "face_fit", "typical_minutes",
            "is_active", "images", "is_favorited", "created_at",
        ]

    def get_is_favorited(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(
                customer=request.user, hairstyle=obj
            ).exists()
        return False


class HairstyleAdminSerializer(serializers.ModelSerializer):
    images = HairstyleImageSerializer(many=True, read_only=True)
    category_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Hairstyle
        fields = [
            "id", "name", "slug", "description", "category_id", "length",
            "maintenance", "hair_types", "face_fit", "typical_minutes",
            "is_active", "source_template_id", "images", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class FavoriteSerializer(serializers.ModelSerializer):
    hairstyle = HairstyleListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ["hairstyle", "created_at"]


class FavoriteCreateSerializer(serializers.Serializer):
    hairstyle_id = serializers.UUIDField()
