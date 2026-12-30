from rest_framework import serializers

from .models import ConsentRecord, CustomerProfile, User


class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["hair_type", "thickness", "preferences"]


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "name", "phone", "date_joined"]
        read_only_fields = ["id", "email", "date_joined"]


class MyMembershipSerializer(serializers.Serializer):
    """A shop the current user belongs to, and in what capacity.

    The SPA needs this right after login to decide where to send the user:
    a shop admin or barber lands on that shop's dashboard, everyone else on
    their customer account.
    """

    shop_id = serializers.UUIDField(source="shop.id", read_only=True)
    shop_slug = serializers.SlugField(source="shop.slug", read_only=True)
    shop_name = serializers.CharField(source="shop.name", read_only=True)
    role = serializers.CharField(read_only=True)


class MeSerializer(serializers.ModelSerializer):
    profile = CustomerProfileSerializer(source="customer_profile", required=False)
    memberships = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "email", "name", "phone", "date_joined",
            "platform_role", "memberships", "profile",
        ]
        read_only_fields = ["id", "email", "date_joined", "platform_role", "memberships"]

    def get_memberships(self, obj):
        qs = obj.memberships.filter(is_active=True).select_related("shop")
        return MyMembershipSerializer(qs, many=True).data

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("customer_profile", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if profile_data is not None:
            profile, _ = CustomerProfile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance


class MeExportSerializer(serializers.ModelSerializer):
    profile = CustomerProfileSerializer(source="customer_profile", read_only=True)
    consents = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "email", "name", "phone", "date_joined",
            "profile", "consents",
        ]

    def get_consents(self, obj):
        return ConsentSerializer(obj.consents.all(), many=True).data


class ConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentRecord
        fields = ["id", "purpose", "policy_version", "granted_at", "withdrawn_at"]
        read_only_fields = ["id", "granted_at", "withdrawn_at"]
