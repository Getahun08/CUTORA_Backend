from rest_framework import serializers

from .models import BarberProfile, Shop, ShopHours, ShopMembership

from cutora.core.media import media_url


class ShopPublicSerializer(serializers.ModelSerializer):
    hours = serializers.SerializerMethodField()
    # The client reads shop.logo_url; only logo_key was ever sent, so every
    # shop logo rendered as undefined.
    logo_url = serializers.SerializerMethodField()

    def get_logo_url(self, obj):
        return media_url(obj.logo_key)

    class Meta:
        model = Shop
        fields = [
            "id", "slug", "name", "description", "logo_key", "logo_url", "timezone",
            "address", "phone", "email", "cancellation_cutoff_hours",
            "booking_buffer_min", "requires_booking_approval",
            "allows_barber_choice", "hours",
        ]

    def get_hours(self, obj):
        return ShopHoursSerializer(obj.hours.all(), many=True).data


class ShopListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ["id", "slug", "name", "status", "created_at"]


class ShopAdminSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    def get_logo_url(self, obj):
        return media_url(obj.logo_key)

    class Meta:
        model = Shop
        fields = [
            "id", "slug", "name", "description", "logo_key", "logo_url", "status",
            "timezone", "address", "phone", "email",
            "cancellation_cutoff_hours", "booking_buffer_min",
            "requires_booking_approval", "allows_barber_choice",
        ]
        read_only_fields = ["id", "slug", "status", "logo_url"]


class ShopHoursSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShopHours
        fields = ["id", "weekday", "opens_at", "closes_at"]
        read_only_fields = ["id"]


class BarberProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = BarberProfile
        fields = ["display_name", "bio", "photo_key", "accepts_walk_ins"]


class BarberPublicSerializer(serializers.ModelSerializer):
    profile = BarberProfileSerializer(source="barber_profile", read_only=True)

    class Meta:
        model = ShopMembership
        fields = ["id", "profile"]


class MembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)
    barber_profile = BarberProfileSerializer(read_only=True)

    class Meta:
        model = ShopMembership
        fields = ["id", "user_email", "user_name", "role", "is_active", "barber_profile"]
        read_only_fields = ["id"]


class MemberInviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=ShopMembership.Role.choices)
    display_name = serializers.CharField(max_length=255, required=False, default="")


class ShopSignupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ["name", "description", "timezone", "address", "phone", "email"]

    def create(self, validated_data):
        from django.utils.text import slugify
        import uuid as uuid_mod

        base_slug = slugify(validated_data["name"])
        slug = base_slug
        while Shop.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{uuid_mod.uuid4().hex[:6]}"
        validated_data["slug"] = slug
        validated_data["status"] = Shop.Status.PENDING
        return super().create(validated_data)
