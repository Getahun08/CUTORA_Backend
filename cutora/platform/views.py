from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.accounts.models import User
from cutora.audit.models import AuditLog
from cutora.audit.services import log_action
from cutora.bookings.models import Reservation
from cutora.catalog.models import Category, Hairstyle
from cutora.core.permissions import IsSuperAdmin
from cutora.orders.models import StyleOrder
from cutora.shops.models import Shop

from .serializers import (
    AIConfigSerializer,
    AuditLogSerializer,
    PlatformCategorySerializer,
    PlatformMetricsSerializer,
    PlatformShopSerializer,
    PlatformStyleLibrarySerializer,
    PlatformUserSerializer,
)


class PlatformShopListView(generics.ListAPIView):
    serializer_class = PlatformShopSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = Shop.objects.all().order_by("-created_at")


class PlatformShopApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        shop = get_object_or_404(Shop, id=pk)
        shop.status = Shop.Status.ACTIVE
        shop.save(update_fields=["status", "updated_at"])
        log_action(request, "shop_approved", "shop", pk, shop=shop)
        return Response(PlatformShopSerializer(shop).data)


class PlatformShopSuspendView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        shop = get_object_or_404(Shop, id=pk)
        shop.status = Shop.Status.SUSPENDED
        shop.save(update_fields=["status", "updated_at"])
        log_action(request, "shop_suspended", "shop", pk, shop=shop)
        return Response(PlatformShopSerializer(shop).data)


class PlatformUserViewSet(viewsets.ModelViewSet):
    serializer_class = PlatformUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = User.objects.all().order_by("-date_joined")

    def perform_update(self, serializer):
        serializer.save()
        log_action(
            self.request, "user_updated", "user", serializer.instance.id,
            metadata={"fields": list(serializer.validated_data.keys())},
        )


class PlatformCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = PlatformCategorySerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = Category.objects.filter(shop__isnull=True)

    def perform_create(self, serializer):
        serializer.save(shop=None)


class PlatformStyleLibraryViewSet(viewsets.ModelViewSet):
    serializer_class = PlatformStyleLibrarySerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return Hairstyle.objects.filter(shop__isnull=False, source_template_id__isnull=True)


class PlatformAIConfigView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        from django.conf import settings

        return Response({
            "active_provider": "mediapipe",
            "face_photo_max_days": settings.FACE_PHOTO_MAX_DAYS,
            "measurement_retention_days": settings.MEASUREMENT_RETENTION_DAYS,
        })

    def patch(self, request):
        serializer = AIConfigSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        log_action(
            request, "ai_config_updated",
            metadata=serializer.validated_data,
        )
        return Response(serializer.validated_data)


class PlatformAuditLogView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = AuditLog.objects.all().order_by("-at")


class PlatformMetricsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        data = {
            "total_shops": Shop.objects.count(),
            "active_shops": Shop.objects.filter(status=Shop.Status.ACTIVE).count(),
            "total_users": User.objects.filter(is_active=True).count(),
            "total_orders": StyleOrder.objects.count(),
            "total_reservations": Reservation.objects.count(),
        }
        return Response(data)
