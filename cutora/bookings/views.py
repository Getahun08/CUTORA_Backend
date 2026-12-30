from datetime import timedelta

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.core.exceptions import InvalidStatusTransition, SlotUnavailable
from cutora.core.permissions import IsBarberOrShopAdmin, IsShopAdmin
from cutora.shops.models import Shop, ShopMembership

from .models import Reservation, Service, TimeOff, WeeklyAvailability
from .serializers import (
    AvailabilityQuerySerializer,
    ReservationCreateSerializer,
    ReservationSerializer,
    ServiceSerializer,
    StaffReservationSerializer,
    TimeOffSerializer,
    WeeklyAvailabilitySerializer,
)
from .services import get_available_slots


class PublicServiceListView(generics.ListAPIView):
    serializer_class = ServiceSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        shop = get_object_or_404(Shop, slug=self.kwargs["slug"], status=Shop.Status.ACTIVE)
        return Service.objects.filter(shop=shop, is_active=True)


class PublicAvailabilityView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, slug):
        shop = get_object_or_404(Shop, slug=slug, status=Shop.Status.ACTIVE)
        serializer = AvailabilityQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)

        slots = get_available_slots(
            shop=shop,
            service_id=serializer.validated_data["service"],
            barber_id=serializer.validated_data.get("barber"),
            date=serializer.validated_data["date"],
        )
        return Response({"slots": slots})


class ReservationCreateView(generics.CreateAPIView):
    serializer_class = ReservationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        shop = get_object_or_404(
            Shop, slug=serializer.validated_data["shop"], status=Shop.Status.ACTIVE
        )
        service = get_object_or_404(
            Service, id=serializer.validated_data["service_id"], shop=shop, is_active=True
        )
        barber = get_object_or_404(
            ShopMembership,
            id=serializer.validated_data["barber_id"],
            shop=shop,
            role=ShopMembership.Role.BARBER,
            is_active=True,
        )

        start = serializer.validated_data["start"]
        end = start + timedelta(minutes=service.duration_min)

        initial_status = (
            Reservation.Status.REQUESTED
            if shop.requires_booking_approval
            else Reservation.Status.CONFIRMED
        )

        try:
            with transaction.atomic():
                overlapping = Reservation.objects.filter(
                    barber=barber,
                    start_time__lt=end,
                    end_time__gt=start,
                    status__in=[
                        Reservation.Status.REQUESTED,
                        Reservation.Status.CONFIRMED,
                        Reservation.Status.RESCHEDULE_REQUESTED,
                        Reservation.Status.CHECKED_IN,
                    ],
                ).select_for_update().exists()

                if overlapping:
                    fresh_slots = get_available_slots(
                        shop=shop,
                        service_id=service.id,
                        barber_id=barber.id,
                        date=start.date(),
                    )
                    raise SlotUnavailable()

                reservation = Reservation.objects.create(
                    shop=shop,
                    customer=request.user,
                    barber=barber,
                    service=service,
                    status=initial_status,
                    start_time=start,
                    end_time=end,
                    price_snapshot=service.price,
                    currency_snapshot=service.currency,
                    notes=serializer.validated_data.get("notes", ""),
                )
        except SlotUnavailable:
            fresh_slots = get_available_slots(
                shop=shop,
                service_id=service.id,
                barber_id=barber.id,
                date=start.date(),
            )
            return Response(
                {
                    "error": {
                        "code": "slot_unavailable",
                        "message": "That time was just booked. Please pick another slot.",
                        "fields": {},
                    },
                    "available_slots": fresh_slots,
                },
                status=status.HTTP_409_CONFLICT,
            )

        from cutora.notifications.tasks import send_booking_confirmation

        send_booking_confirmation.delay(str(reservation.id))

        return Response(
            ReservationSerializer(reservation).data,
            status=status.HTTP_201_CREATED,
        )


class CustomerReservationListView(generics.ListAPIView):
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Reservation.objects.filter(
            customer=self.request.user
        ).select_related("service", "barber__barber_profile", "shop").order_by("-start_time")


class ReservationCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, id=pk, customer=request.user)

        if reservation.status not in [Reservation.Status.CONFIRMED, Reservation.Status.REQUESTED]:
            raise InvalidStatusTransition()

        cutoff = reservation.start_time - timedelta(hours=reservation.shop.cancellation_cutoff_hours)
        if timezone.now() > cutoff:
            return Response(
                {
                    "error": {
                        "code": "past_cutoff",
                        "message": "Cancellation window has passed. Please request a reschedule.",
                        "fields": {},
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        reservation.status = Reservation.Status.CANCELLED
        reservation.cancel_reason = request.data.get("reason", "")
        reservation.save(update_fields=["status", "cancel_reason", "updated_at"])
        return Response(ReservationSerializer(reservation).data)


class ReservationRescheduleRequestView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, id=pk, customer=request.user)

        if reservation.status != Reservation.Status.CONFIRMED:
            raise InvalidStatusTransition()

        reservation.status = Reservation.Status.RESCHEDULE_REQUESTED
        reservation.notes = request.data.get("notes", reservation.notes)
        reservation.save(update_fields=["status", "notes", "updated_at"])
        return Response(ReservationSerializer(reservation).data)


class StaffScheduleView(generics.ListAPIView):
    serializer_class = StaffReservationSerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        shop_id = self.kwargs["shop_id"]
        qs = Reservation.objects.filter(shop_id=shop_id).select_related("customer", "service")

        membership = ShopMembership.objects.filter(
            shop_id=shop_id, user=self.request.user, is_active=True
        ).first()
        if membership and membership.role == ShopMembership.Role.BARBER:
            qs = qs.filter(barber=membership)

        date = self.request.query_params.get("date")
        if date:
            qs = qs.filter(start_time__date=date)

        return qs.order_by("start_time")


class StaffReservationActionView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def post(self, request, shop_id, pk, action_name):
        reservation = get_object_or_404(Reservation, id=pk, shop_id=shop_id)

        transitions = {
            "approve": (Reservation.Status.REQUESTED, Reservation.Status.CONFIRMED),
            "check-in": (Reservation.Status.CONFIRMED, Reservation.Status.CHECKED_IN),
            "complete": (Reservation.Status.CHECKED_IN, Reservation.Status.COMPLETED),
            "no-show": (Reservation.Status.CONFIRMED, Reservation.Status.NO_SHOW),
        }

        if action_name not in transitions:
            raise InvalidStatusTransition()

        expected_from, new_status = transitions[action_name]
        if reservation.status != expected_from:
            raise InvalidStatusTransition()

        reservation.status = new_status
        reservation.save(update_fields=["status", "updated_at"])
        return Response(StaffReservationSerializer(reservation).data)


class StaffBarberAvailabilityView(generics.ListCreateAPIView):
    serializer_class = WeeklyAvailabilitySerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        return WeeklyAvailability.objects.filter(
            shop_id=self.kwargs["shop_id"],
            barber_id=self.kwargs["barber_id"],
        ).order_by("weekday")

    def perform_create(self, serializer):
        serializer.save(
            shop_id=self.kwargs["shop_id"],
            barber_id=self.kwargs["barber_id"],
        )


class StaffBarberAvailabilityDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = WeeklyAvailabilitySerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        return WeeklyAvailability.objects.filter(
            shop_id=self.kwargs["shop_id"],
            barber_id=self.kwargs["barber_id"],
        )


class StaffTimeOffViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = TimeOffSerializer
    permission_classes = [permissions.IsAuthenticated, IsBarberOrShopAdmin]

    def get_queryset(self):
        return TimeOff.objects.filter(
            shop_id=self.kwargs["shop_id"],
            barber_id=self.kwargs["barber_id"],
        ).order_by("start_dt")

    def perform_create(self, serializer):
        serializer.save(
            shop_id=self.kwargs["shop_id"],
            barber_id=self.kwargs["barber_id"],
        )


class StaffServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return Service.objects.filter(shop_id=self.kwargs["shop_id"])

    def perform_create(self, serializer):
        serializer.save(shop_id=self.kwargs["shop_id"])
