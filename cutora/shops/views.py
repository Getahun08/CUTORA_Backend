from django.shortcuts import get_object_or_404
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from cutora.accounts.models import User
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
