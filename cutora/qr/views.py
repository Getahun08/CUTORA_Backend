from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.core.permissions import IsShopAdmin

from .models import QRCode, QRScanDaily
from .serializers import QRCodeCreateSerializer, QRCodeSerializer


class QRResolveView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, code):
        qr = QRCode.objects.select_related("shop").filter(code=code).first()

        if not qr:
            return Response(
                {"error": {"code": "not_found", "message": "QR code not found.", "fields": {}}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not qr.is_active or qr.revoked_at:
            return Response({
                "shop_slug": qr.shop.slug,
                "shop_name": qr.shop.name,
                "is_active": False,
                "message": "This QR code is no longer active.",
            })

        if qr.shop.status != "ACTIVE":
            return Response({
                "shop_slug": qr.shop.slug,
                "shop_name": qr.shop.name,
                "is_active": False,
                "message": "This shop is not currently available.",
            })

        today = timezone.now().date()
        scan, created = QRScanDaily.objects.get_or_create(qr=qr, date=today, defaults={"count": 1})
        if not created:
            QRScanDaily.objects.filter(id=scan.id).update(count=F("count") + 1)

        return Response({
            "shop_slug": qr.shop.slug,
            "shop_name": qr.shop.name,
            "is_active": True,
        })


class StaffQRCodeViewSet(viewsets.ModelViewSet):
    serializer_class = QRCodeSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return QRCode.objects.filter(
            shop_id=self.kwargs["shop_id"]
        ).prefetch_related("daily_scans")

    def create(self, request, *args, **kwargs):
        serializer = QRCodeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        qr = QRCode.objects.create(
            shop_id=self.kwargs["shop_id"],
            label=serializer.validated_data.get("label", ""),
        )
        return Response(
            QRCodeSerializer(qr).data,
            status=status.HTTP_201_CREATED,
        )

    def destroy(self, request, *args, **kwargs):
        qr = self.get_object()
        qr.is_active = False
        qr.revoked_at = timezone.now()
        qr.save(update_fields=["is_active", "revoked_at", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
