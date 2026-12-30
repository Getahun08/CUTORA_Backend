from datetime import datetime, timedelta, time as dt_time

from django.utils import timezone

from cutora.shops.models import Shop, ShopHours, ShopMembership

from .models import Reservation, TimeOff, WeeklyAvailability


def get_available_slots(shop: Shop, service_id, barber_id=None, date=None):
    from cutora.bookings.models import Service

    service = Service.objects.get(id=service_id, shop=shop, is_active=True)
    duration = timedelta(minutes=service.duration_min)
    buffer = timedelta(minutes=shop.booking_buffer_min)
    slot_duration = duration + buffer

    if date is None:
        date = timezone.now().date()

    weekday = date.weekday()

    shop_hours = ShopHours.objects.filter(shop=shop, weekday=weekday).first()
    if not shop_hours:
        return []

    barbers_qs = ShopMembership.objects.filter(
        shop=shop, role=ShopMembership.Role.BARBER, is_active=True
    )
    if barber_id:
        barbers_qs = barbers_qs.filter(id=barber_id)

    slots = []
    for barber in barbers_qs:
        availability = WeeklyAvailability.objects.filter(
            barber=barber, weekday=weekday
        )
        if not availability.exists():
            continue

        time_offs = TimeOff.objects.filter(
            barber=barber,
            start_dt__date__lte=date,
            end_dt__date__gte=date,
        )

        active_statuses = [
            Reservation.Status.REQUESTED,
            Reservation.Status.CONFIRMED,
            Reservation.Status.RESCHEDULE_REQUESTED,
            Reservation.Status.CHECKED_IN,
        ]
        existing = Reservation.objects.filter(
            barber=barber,
            start_time__date=date,
            status__in=active_statuses,
        ).values_list("start_time", "end_time")

        for avail in availability:
            current = datetime.combine(date, avail.starts_at)
            end_boundary = datetime.combine(date, avail.ends_at)

            current = timezone.make_aware(current) if timezone.is_naive(current) else current
            end_boundary = timezone.make_aware(end_boundary) if timezone.is_naive(end_boundary) else end_boundary

            while current + slot_duration <= end_boundary:
                slot_end = current + slot_duration

                is_off = any(
                    t.start_dt <= current and t.end_dt >= slot_end for t in time_offs
                )
                if is_off:
                    current += timedelta(minutes=15)
                    continue

                is_booked = any(
                    start < slot_end and end > current for start, end in existing
                )
                if is_booked:
                    current += timedelta(minutes=15)
                    continue

                slots.append({
                    "barber_id": str(barber.id),
                    "barber_name": getattr(barber, "barber_profile", None) and barber.barber_profile.display_name or "",
                    "start": current.isoformat(),
                    "end": (current + duration).isoformat(),
                })
                current += timedelta(minutes=15)

    return slots
