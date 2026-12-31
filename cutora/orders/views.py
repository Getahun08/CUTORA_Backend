from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.catalog.models import Hairstyle, HairstyleImage
from cutora.core.exceptions import InvalidStatusTransition
from cutora.core.media import media_url
from cutora.core.permissions import IsBarber, IsBarberOrShopAdmin, IsShopAdmin
from cutora.shops.models import Shop, ShopMembership

from .models import OrderStatusHistory, StyleOrder
from .serializers import (
    OrderCreateSerializer,
    OrderRejectSerializer,
    StaffOrderSerializer,
    StyleOrderSerializer,
)


VALID_TRANSITIONS = {
    "accept": (StyleOrder.Status.PENDING, StyleOrder.Status.ACCEPTED),
    "reject": (StyleOrder.Status.PENDING, StyleOrder.Status.REJECTED),
    "start": (StyleOrder.Status.ACCEPTED, StyleOrder.Status.IN_PROGRESS),
    "complete": (StyleOrder.Status.IN_PROGRESS, StyleOrder.Status.COMPLETED),
}


class OrderCreateView(generics.CreateAPIView):
    serializer_class = OrderCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        shop = get_object_or_404(
            Shop, slug=data["shop_slug"], status=Shop.Status.ACTIVE
        )
        hairstyle = get_object_or_404(
            Hairstyle, id=data["hairstyle_id"], shop=shop, is_active=True
        )

        primary_img = hairstyle.images.filter(is_primary=True).first()
        image_url = ""
        if primary_img:
            image_url = media_url(primary_img.storage_key)

        style_snapshot = {
            "name": hairstyle.name,
            "description": hairstyle.description,
            "length": hairstyle.length,
            "primary_image": image_url,
        }

        barber = None
        if data.get("barber_id"):
            barber = get_object_or_404(
                ShopMembership,
                id=data["barber_id"],
                shop=shop,
                role=ShopMembership.Role.BARBER,
                is_active=True,
            )

        order = StyleOrder.objects.create(
            shop=shop,
            customer=request.user,
            hairstyle=hairstyle,
            style_snapshot=style_snapshot,
            barber=barber,
            reservation_id=data.get("reservation_id"),
            source=data.get("source", StyleOrder.Source.CATALOG),
            ai_recommendation_id=data.get("ai_recommendation_id"),
            instructions=data.get("instructions", ""),
        )

        OrderStatusHistory.objects.create(
            order=order,
            from_status="",
            to_status=StyleOrder.Status.PENDING,
            actor=request.user,
        )

        from cutora.notifications.tasks import send_order_notification

        send_order_notification.delay(str(order.id), "new_order")

        return Response(
            StyleOrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )


class CustomerOrderListView(generics.ListAPIView):
    serializer_class = StyleOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return StyleOrder.objects.filter(
            customer=self.request.user
        ).prefetch_related("status_history").order_by("-created_at")


class OrderCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(StyleOrder, id=pk, customer=request.user)

        if order.status not in [StyleOrder.Status.PENDING, StyleOrder.Status.ACCEPTED]:
            raise InvalidStatusTransition()

        old_status = order.status
        order.status = StyleOrder.Status.CANCELLED
        order.save(update_fields=["status", "status_changed_at", "updated_at"])

        OrderStatusHistory.objects.create(
            order=order,
            from_status=old_status,
            to_status=StyleOrder.Status.CANCELLED,
            actor=request.user,
        )

        return Response(StyleOrderSerializer(order).data)


class StaffOrderListView(generics.ListAPIView):
    serializer_class = StaffOrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        shop_id = self.kwargs["shop_id"]
        qs = StyleOrder.objects.filter(shop_id=shop_id).select_related("customer")

        membership = ShopMembership.objects.filter(
            shop_id=shop_id, user=self.request.user, is_active=True
        ).first()

        if membership and membership.role == ShopMembership.Role.BARBER:
            from django.db.models import Q

            qs = qs.filter(Q(barber=membership) | Q(barber__isnull=True, status=StyleOrder.Status.PENDING))

        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)

        return qs.order_by("-created_at")


class StaffOrderDetailView(generics.RetrieveAPIView):
    serializer_class = StaffOrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        return StyleOrder.objects.filter(shop_id=self.kwargs["shop_id"])


class StaffOrderActionView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def post(self, request, shop_id, pk, action_name):
        order = get_object_or_404(StyleOrder, id=pk, shop_id=shop_id)

        if action_name not in VALID_TRANSITIONS:
            raise InvalidStatusTransition()

        expected_from, new_status = VALID_TRANSITIONS[action_name]
        if order.status != expected_from:
            raise InvalidStatusTransition()

        old_status = order.status
        reason = ""

        if action_name == "reject":
            reject_serializer = OrderRejectSerializer(data=request.data)
            reject_serializer.is_valid(raise_exception=True)
            reason = reject_serializer.validated_data["reason"]
            order.rejection_reason = reason

        if action_name == "accept":
            membership = ShopMembership.objects.filter(
                shop_id=shop_id, user=request.user,
                role=ShopMembership.Role.BARBER, is_active=True
            ).first()
            if membership and not order.barber:
                order.barber = membership

        order.status = new_status
        order.save()

        OrderStatusHistory.objects.create(
            order=order,
            from_status=old_status,
            to_status=new_status,
            actor=request.user,
            reason=reason,
        )

        from cutora.notifications.tasks import send_order_notification

        send_order_notification.delay(str(order.id), action_name)

        return Response(StaffOrderSerializer(order).data)
