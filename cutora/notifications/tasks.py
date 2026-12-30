from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone


@shared_task
def send_order_notification(order_id, action):
    from cutora.orders.models import StyleOrder
    from .services import create_notification

    order = StyleOrder.objects.select_related("customer", "shop", "barber").get(id=order_id)

    if action == "new_order":
        if order.barber:
            create_notification(
                user=order.barber.user,
                notification_type="new_order",
                payload={
                    "order_id": str(order.id),
                    "style_name": order.style_snapshot.get("name", ""),
                    "customer_name": order.customer.name,
                },
                shop=order.shop,
            )
        else:
            from cutora.shops.models import ShopMembership

            barbers = ShopMembership.objects.filter(
                shop=order.shop, role=ShopMembership.Role.BARBER, is_active=True
            )
            for barber in barbers:
                create_notification(
                    user=barber.user,
                    notification_type="new_order",
                    payload={
                        "order_id": str(order.id),
                        "style_name": order.style_snapshot.get("name", ""),
                        "customer_name": order.customer.name,
                    },
                    shop=order.shop,
                )

    elif action in ("accept", "reject", "complete"):
        create_notification(
            user=order.customer,
            notification_type=f"order_{action}ed",
            payload={
                "order_id": str(order.id),
                "style_name": order.style_snapshot.get("name", ""),
                "reason": order.rejection_reason if action == "reject" else "",
            },
            shop=order.shop,
        )

        subject = f"Order update: {order.style_snapshot.get('name', 'your style')}"
        message = f"Your order has been {action}ed at {order.shop.name}."
        if action == "reject" and order.rejection_reason:
            message += f"\nReason: {order.rejection_reason}"

        try:
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [order.customer.email])
        except Exception:
            pass


@shared_task
def send_booking_confirmation(reservation_id):
    from cutora.bookings.models import Reservation
    from .services import create_notification

    reservation = Reservation.objects.select_related("customer", "shop", "service").get(id=reservation_id)

    create_notification(
        user=reservation.customer,
        notification_type="booking_confirmed",
        payload={
            "reservation_id": str(reservation.id),
            "service_name": reservation.service.name,
            "start_time": reservation.start_time.isoformat(),
            "shop_name": reservation.shop.name,
        },
        shop=reservation.shop,
    )

    try:
        send_mail(
            f"Booking confirmed at {reservation.shop.name}",
            f"Your appointment for {reservation.service.name} is confirmed for {reservation.start_time.strftime('%B %d, %Y at %I:%M %p')}.",
            settings.DEFAULT_FROM_EMAIL,
            [reservation.customer.email],
        )
    except Exception:
        pass


@shared_task
def send_booking_reminders():
    from cutora.bookings.models import Reservation
    from datetime import timedelta

    now = timezone.now()

    reminder_24h = Reservation.objects.filter(
        status=Reservation.Status.CONFIRMED,
        start_time__gte=now + timedelta(hours=23),
        start_time__lt=now + timedelta(hours=25),
        reminder_24h_sent_at__isnull=True,
    ).select_related("customer", "shop", "service")

    for res in reminder_24h:
        try:
            send_mail(
                f"Reminder: appointment tomorrow at {res.shop.name}",
                f"Your appointment for {res.service.name} is tomorrow at {res.start_time.strftime('%I:%M %p')}.",
                settings.DEFAULT_FROM_EMAIL,
                [res.customer.email],
            )
        except Exception:
            pass
        res.reminder_24h_sent_at = now
        res.save(update_fields=["reminder_24h_sent_at"])

    reminder_2h = Reservation.objects.filter(
        status=Reservation.Status.CONFIRMED,
        start_time__gte=now + timedelta(hours=1, minutes=30),
        start_time__lt=now + timedelta(hours=2, minutes=30),
        reminder_2h_sent_at__isnull=True,
    ).select_related("customer", "shop", "service")

    for res in reminder_2h:
        try:
            send_mail(
                f"Reminder: appointment in 2 hours at {res.shop.name}",
                f"Your appointment for {res.service.name} is at {res.start_time.strftime('%I:%M %p')} today.",
                settings.DEFAULT_FROM_EMAIL,
                [res.customer.email],
            )
        except Exception:
            pass
        res.reminder_2h_sent_at = now
        res.save(update_fields=["reminder_2h_sent_at"])
