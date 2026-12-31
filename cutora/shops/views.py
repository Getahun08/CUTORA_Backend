import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.storage import storages
from django.shortcuts import get_object_or_404
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.audit.services import log_action

from cutora.accounts.models import User
from cutora.core.media import media_url
from cutora.core.permissions import IsBarberOrShopAdmin, IsShopAdmin, IsSuperAdmin
from cutora.core.views import ShopScopedViewSet

from .models import BarberProfile, Shop, ShopHours, ShopMembership
from .serializers import (
    BarberPublicSerializer,
    MemberInviteSerializer,
    MembershipSerializer,
    ShopAdminSerializer,
    ShopHoursSerializer,
    ShopListSerializer,
    ShopPublicSerializer,
    ShopSignupSerializer,
)


class ShopPublicView(generics.RetrieveAPIView):
    serializer_class = ShopPublicSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return Shop.objects.filter(status=Shop.Status.ACTIVE)


class ShopBarberListView(generics.ListAPIView):
    serializer_class = BarberPublicSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        shop = get_object_or_404(Shop, slug=self.kwargs["slug"], status=Shop.Status.ACTIVE)
        return ShopMembership.objects.filter(
            shop=shop, role=ShopMembership.Role.BARBER, is_active=True
        ).select_related("barber_profile")


class ShopSignupView(generics.CreateAPIView):
    serializer_class = ShopSignupSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        shop = serializer.save()
        ShopMembership.objects.create(
            shop=shop, user=self.request.user, role=ShopMembership.Role.SHOP_ADMIN
        )


class StaffShopView(generics.RetrieveUpdateAPIView):
    serializer_class = ShopAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_object(self):
        return get_object_or_404(Shop, id=self.kwargs["shop_id"])


class StaffShopLogoView(APIView):
    """Upload or replace a shop's logo. Shop admins only.

    Mirrors the catalog image upload: same size cap and allowed types. The
    shop's own logo is theirs to change; the CUTORA logo is not.
    """

    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]
    parser_classes = [MultiPartParser]

    def post(self, request, shop_id=None):
        shop = get_object_or_404(Shop, id=shop_id)
        file = request.FILES.get("logo")
        if not file:
            return Response(
                {"error": {"code": "missing_image", "message": "No image file provided.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if file.size > settings.MAX_IMAGE_SIZE:
            return Response(
                {"error": {"code": "file_too_large", "message": "Logo must be under 8 MB.", "fields": {}}},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )
        if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
            return Response(
                {"error": {"code": "unsupported_type", "message": "Use a JPEG, PNG or WebP image.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        storage = storages["default"]
        key = f"shops/{shop.id}/logo/{uuid.uuid4().hex}{Path(file.name).suffix.lower()}"
        storage.save(key, file)
        shop.logo_key = key
        shop.save(update_fields=["logo_key"])

        log_action(request, "shop_logo_updated", metadata={"shop_id": str(shop.id)})
        return Response({"logo_key": key, "logo_url": media_url(key)})


class StaffShopHoursView(generics.ListCreateAPIView):
    serializer_class = ShopHoursSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return ShopHours.objects.filter(shop_id=self.kwargs["shop_id"]).order_by("weekday")

    def perform_create(self, serializer):
        serializer.save(shop_id=self.kwargs["shop_id"])


class StaffShopHoursUpdateView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ShopHoursSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return ShopHours.objects.filter(shop_id=self.kwargs["shop_id"])


class StaffMemberViewSet(
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = MembershipSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return ShopMembership.objects.filter(
            shop_id=self.kwargs["shop_id"]
        ).select_related("user", "barber_profile")

    @action(detail=False, methods=["post"])
    def invite(self, request, shop_id=None):
        serializer = MemberInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, created = User.objects.get_or_create(
            email=serializer.validated_data["email"].lower(),
            defaults={"name": serializer.validated_data.get("display_name", "")},
        )

        membership, mem_created = ShopMembership.objects.get_or_create(
            shop_id=shop_id,
            user=user,
            role=serializer.validated_data["role"],
            defaults={"is_active": True},
        )

        if not mem_created:
            membership.is_active = True
            membership.save(update_fields=["is_active"])

        if serializer.validated_data["role"] == ShopMembership.Role.BARBER:
            BarberProfile.objects.get_or_create(
                membership=membership,
                defaults={
                    "display_name": serializer.validated_data.get("display_name", user.name),
                },
            )

        return Response(
            MembershipSerializer(membership).data,
            status=status.HTTP_201_CREATED if mem_created else status.HTTP_200_OK,
        )


class StaffDashboardView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get(self, request, shop_id=None):
        from cutora.orders.models import StyleOrder
        from django.utils import timezone

        today = timezone.now().date()
        orders = StyleOrder.objects.filter(
            shop_id=shop_id, created_at__date=today
        )

        membership = ShopMembership.objects.filter(
            shop_id=shop_id, user=request.user, is_active=True
        ).first()

        if membership and membership.role == ShopMembership.Role.BARBER:
            orders = orders.filter(
                models.Q(barber=membership) | models.Q(barber__isnull=True)
            )

        from django.db import models as db_models

        counts = {}
        for s in StyleOrder.Status.values:
            counts[s.lower()] = orders.filter(status=s).count()

        return Response(counts)
