"""Populate the database with a believable demo shop so the dashboards show
something real.

    python manage.py seed_demo            # create (idempotent)
    python manage.py seed_demo --clear    # remove everything it created
    python manage.py seed_demo --clear --then-seed

Everything it creates is tagged by the shop slug (DEMO_SHOP_SLUG) or by the
DEMO_EMAIL_DOMAIN, so --clear can remove exactly the demo data and nothing you
made yourself.
"""

import random
from datetime import datetime, time, timedelta
from pathlib import Path
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.files.storage import storages
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from allauth.account.models import EmailAddress

from cutora.accounts.models import CustomerProfile
from cutora.bookings.models import Reservation, Service, WeeklyAvailability
from cutora.catalog.models import Category, Favorite, Hairstyle, HairstyleImage
from cutora.notifications.models import Notification
from cutora.orders.models import OrderStatusHistory, StyleOrder
from cutora.qr.models import QRCode, QRScanDaily
from cutora.shops.models import (
    BarberProfile,
    Shop,
    ShopCustomer,
    ShopHours,
    ShopMembership,
)

DEMO_SHOP_SLUG = "kings-cut-bole"
DEMO_EMAIL_DOMAIN = "demo.cutora.test"
DEMO_PASSWORD = "DemoPass!2026"

STAFF = [
    ("owner", "Selam Bekele", ShopMembership.Role.SHOP_ADMIN, "Owner. 12 years behind the chair."),
    ("barber.dawit", "Dawit Tesfaye", ShopMembership.Role.BARBER, "Fades and beard sculpting."),
    ("barber.hanna", "Hanna Girma", ShopMembership.Role.BARBER, "Textured cuts and braid work."),
    ("barber.yonas", "Yonas Abera", ShopMembership.Role.BARBER, "Classic scissor cuts."),
]

CUSTOMERS = [
    ("abel", "Abel Mengistu", "STRAIGHT", "MEDIUM"),
    ("bruk", "Bruk Haile", "CURLY", "THICK"),
    ("chaltu", "Chaltu Negash", "COILY", "THICK"),
    ("dani", "Dani Wolde", "WAVY", "MEDIUM"),
    ("eden", "Eden Tsegaye", "CURLY", "THIN"),
    ("fikir", "Fikir Alemu", "STRAIGHT", "THIN"),
    ("gelila", "Gelila Mekonnen", "COILY", "MEDIUM"),
    ("henok", "Henok Desta", "WAVY", "THICK"),
]

CATEGORIES = ["Fades", "Classic Cuts", "Textured", "Beard & Line-up"]

# Each style gets its own photograph from seed_assets/, so the catalogue is
# a visual grid rather than a list of names. The seed previously recorded a
# storage_key for a file it never wrote, so every image 404'd.
STYLE_PHOTOS = {
    "Low Skin Fade": "low-skin-fade.jpg",
    "Mid Drop Fade": "curly-fade.jpg",
    "High Taper Fade": "high-taper.jpg",
    "Classic Side Part": "side-part.jpg",
    "Executive Crop": "executive-crop.jpg",
    "Textured Quiff": "modern-quiff.jpg",
    "Curly Top Taper": "textured-crop.jpg",
    "Afro Shape-Up": "afro-shape.jpg",
    "Buzz Cut": "classic-fade.jpg",
    "Beard Sculpt & Line-up": "beard-sculpt.jpg",
}

SEED_ASSETS = Path(__file__).resolve().parents[2] / "seed_assets"

STYLES = [
    # (name, category, length, maintenance, minutes, hair_types)
    ("Low Skin Fade", "Fades", "SHORT", "HIGH", 35, ["STRAIGHT", "WAVY", "CURLY", "COILY"]),
    ("Mid Drop Fade", "Fades", "SHORT", "HIGH", 40, ["WAVY", "CURLY", "COILY"]),
    ("High Taper Fade", "Fades", "SHORT", "MEDIUM", 35, ["STRAIGHT", "WAVY", "CURLY"]),
    ("Classic Side Part", "Classic Cuts", "MEDIUM", "LOW", 30, ["STRAIGHT", "WAVY"]),
    ("Executive Crop", "Classic Cuts", "SHORT", "LOW", 25, ["STRAIGHT", "WAVY"]),
    ("Textured Quiff", "Textured", "MEDIUM", "MEDIUM", 45, ["WAVY", "CURLY"]),
    ("Curly Top Taper", "Textured", "MEDIUM", "MEDIUM", 45, ["CURLY", "COILY"]),
    ("Afro Shape-Up", "Textured", "MEDIUM", "MEDIUM", 40, ["COILY"]),
    ("Buzz Cut", "Classic Cuts", "SHORT", "LOW", 15, ["STRAIGHT", "WAVY", "CURLY", "COILY"]),
    ("Beard Sculpt & Line-up", "Beard & Line-up", "SHORT", "HIGH", 20, ["STRAIGHT", "WAVY", "CURLY", "COILY"]),
]

SERVICES = [
    ("Haircut", 30, "400.00"),
    ("Haircut + Beard", 50, "650.00"),
    ("Beard Trim", 20, "250.00"),
    ("Kids Cut", 25, "300.00"),
    ("Full Grooming Package", 75, "1100.00"),
]

FACE_SHAPES = ["OVAL", "ROUND", "SQUARE", "OBLONG", "HEART", "DIAMOND"]


class Command(BaseCommand):
    help = "Create (or remove) a demo shop with staff, customers, catalog, orders and bookings."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete the demo data.")
        parser.add_argument(
            "--then-seed", action="store_true", help="With --clear, recreate afterwards."
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear()
            if not options["then_seed"]:
                return
        self._seed()

    # ---------------------------------------------------------------- clear

    @transaction.atomic
    def _clear(self):
        User = get_user_model()
        shop = Shop.objects.filter(slug=DEMO_SHOP_SLUG).first()
        if shop:
            # Cascades through memberships, catalog, orders, reservations, QR.
            shop.delete()
            self.stdout.write("removed demo shop and everything attached to it")
        n, _ = User.objects.filter(email__endswith=f"@{DEMO_EMAIL_DOMAIN}").delete()
        self.stdout.write(f"removed {n} demo user rows")
        self.stdout.write(self.style.SUCCESS("demo data cleared"))

    # ----------------------------------------------------------------- seed

    @transaction.atomic
    def _seed(self):
        random.seed(20261229)  # stable output across runs
        User = get_user_model()
        now = timezone.now()

        # ---- shop -------------------------------------------------------
        shop, _ = Shop.objects.update_or_create(
            slug=DEMO_SHOP_SLUG,
            defaults=dict(
                name="Kings Cut Barbershop — Bole",
                description=(
                    "Premium grooming in the heart of Bole. Skin fades, beard "
                    "sculpting and classic scissor work, seven days a week."
                ),
                status=Shop.Status.ACTIVE,
                timezone="Africa/Addis_Ababa",
                address="Bole Medhanialem, Addis Ababa",
                phone="+251 911 234 567",
                email=f"hello@{DEMO_EMAIL_DOMAIN}",
                cancellation_cutoff_hours=2,
                booking_buffer_min=10,
                requires_booking_approval=False,
                allows_barber_choice=True,
            ),
        )

        # Mon-Sat 09:00-20:00, Sun 10:00-18:00
        for weekday in range(7):
            opens, closes = (time(10, 0), time(18, 0)) if weekday == 6 else (time(9, 0), time(20, 0))
            ShopHours.objects.update_or_create(
                shop=shop, weekday=weekday,
                defaults=dict(opens_at=opens, closes_at=closes),
            )

        # ---- staff ------------------------------------------------------
        memberships = {}
        for handle, full_name, role, bio in STAFF:
            user = self._user(handle, full_name)
            m, _ = ShopMembership.objects.get_or_create(
                shop=shop, user=user, role=role, defaults={"is_active": True}
            )
            BarberProfile.objects.update_or_create(
                membership=m,
                defaults=dict(display_name=full_name, bio=bio, accepts_walk_ins=True),
            )
            memberships[handle] = m
            if role == ShopMembership.Role.BARBER:
                for weekday in range(6):  # Mon-Sat
                    WeeklyAvailability.objects.get_or_create(
                        shop=shop, barber=m, weekday=weekday,
                        defaults=dict(starts_at=time(9, 0), ends_at=time(18, 0)),
                    )

        barbers = [m for h, m in memberships.items() if h.startswith("barber.")]

        # ---- catalog ----------------------------------------------------
        categories = {}
        for name in CATEGORIES:
            slug = name.lower().replace(" & ", "-").replace(" ", "-")
            categories[name], _ = Category.objects.get_or_create(
                shop=shop, slug=slug, defaults={"name": name}
            )

        styles = []
        for name, cat, length, maint, minutes, hair_types in STYLES:
            slug = name.lower().replace(" ", "-").replace("&", "and").replace("--", "-")
            style, _ = Hairstyle.objects.update_or_create(
                shop=shop, slug=slug,
                defaults=dict(
                    name=name,
                    category=categories[cat],
                    description=f"{name}. Finished with a clean line-up and styling advice.",
                    length=length,
                    maintenance=maint,
                    hair_types=hair_types,
                    face_fit={
                        fs: random.choice(["GOOD", "GOOD", "NEUTRAL", "AVOID"])
                        for fs in FACE_SHAPES
                    },
                    typical_minutes=minutes,
                    is_active=True,
                ),
            )
            photo = STYLE_PHOTOS.get(name)
            storage_key = f"demo/styles/{slug}.jpg"
            source = SEED_ASSETS / photo if photo else None

            if source and source.exists():
                storage = storages["default"]
                # Overwrite so re-seeding refreshes the artwork.
                if storage.exists(storage_key):
                    storage.delete(storage_key)
                with source.open("rb") as fh:
                    storage.save(storage_key, File(fh))

            HairstyleImage.objects.update_or_create(
                hairstyle=style, is_primary=True,
                defaults=dict(
                    storage_key=storage_key,
                    width=480, height=600,
                    alt_text=f"{name} hairstyle",
                    sort_order=0,
                ),
            )
            styles.append(style)

        # ---- services ---------------------------------------------------
        services = []
        for name, duration, price in SERVICES:
            s, _ = Service.objects.update_or_create(
                shop=shop, name=name,
                defaults=dict(
                    duration_min=duration, price=Decimal(price),
                    currency="ETB", is_active=True,
                ),
            )
            services.append(s)

        # ---- customers --------------------------------------------------
        customers = []
        for handle, full_name, hair_type, thickness in CUSTOMERS:
            user = self._user(handle, full_name)
            CustomerProfile.objects.update_or_create(
                user=user,
                defaults=dict(
                    hair_type=hair_type, thickness=thickness,
                    preferences={"max_maintenance": random.choice(["LOW", "MEDIUM", "HIGH"])},
                ),
            )
            ShopCustomer.objects.update_or_create(
                shop=shop, customer=user,
                defaults={"visit_count": random.randint(1, 9)},
            )
            for style in random.sample(styles, random.randint(1, 3)):
                Favorite.objects.get_or_create(customer=user, hairstyle=style)
            customers.append(user)

        # ---- orders -----------------------------------------------------
        # A spread of statuses so the queue, history and analytics all show data.
        plan = (
            [StyleOrder.Status.PENDING] * 4
            + [StyleOrder.Status.ACCEPTED] * 3
            + [StyleOrder.Status.IN_PROGRESS] * 2
            + [StyleOrder.Status.COMPLETED] * 9
            + [StyleOrder.Status.REJECTED] * 1
            + [StyleOrder.Status.CANCELLED] * 1
        )
        # The staff dashboard counts TODAY's orders only, so put a live mix on
        # today and spread the rest back over the month for history/analytics.
        today_plan = [
            StyleOrder.Status.PENDING, StyleOrder.Status.PENDING, StyleOrder.Status.PENDING,
            StyleOrder.Status.ACCEPTED, StyleOrder.Status.ACCEPTED,
            StyleOrder.Status.IN_PROGRESS,
            StyleOrder.Status.COMPLETED, StyleOrder.Status.COMPLETED,
            StyleOrder.Status.COMPLETED, StyleOrder.Status.COMPLETED,
        ]
        plan = today_plan + plan

        made_orders = 0
        if not StyleOrder.objects.filter(shop=shop).exists():
            for i, status in enumerate(plan):
                customer = random.choice(customers)
                style = random.choice(styles)
                if i < len(today_plan):
                    created = now - timedelta(hours=random.randint(0, 8), minutes=random.randint(0, 59))
                else:
                    created = now - timedelta(days=random.randint(1, 25), hours=random.randint(0, 12))
                order = StyleOrder.objects.create(
                    shop=shop, customer=customer, hairstyle=style,
                    style_snapshot={
                        "name": style.name,
                        "length": style.length,
                        "maintenance": style.maintenance,
                        "typical_minutes": style.typical_minutes,
                    },
                    barber=random.choice(barbers),
                    source=random.choice(
                        [StyleOrder.Source.CATALOG, StyleOrder.Source.CATALOG,
                         StyleOrder.Source.FAVORITE, StyleOrder.Source.AI]
                    ),
                    instructions=random.choice([
                        "", "", "Keep the top a little longer please.",
                        "Tight on the sides, natural hairline.",
                        "Same as last time.",
                    ]),
                    status=status,
                )
                StyleOrder.objects.filter(pk=order.pk).update(created_at=created)
                OrderStatusHistory.objects.create(
                    order=order, from_status="", to_status=StyleOrder.Status.PENDING,
                    actor=customer,
                )
                if status != StyleOrder.Status.PENDING:
                    OrderStatusHistory.objects.create(
                        order=order, from_status=StyleOrder.Status.PENDING,
                        to_status=status, actor=order.barber.user,
                    )
                made_orders += 1

        # ---- reservations ------------------------------------------------
        made_res = 0
        if not Reservation.objects.filter(shop=shop).exists():
            slot_hours = [9, 10, 11, 12, 14, 15, 16, 17]
            for day_offset in range(-7, 8):          # last week .. next week
                day = (now + timedelta(days=day_offset)).date()
                for _ in range(random.randint(1, 3)):
                    barber = random.choice(barbers)
                    service = random.choice(services)
                    hour = random.choice(slot_hours)
                    start = timezone.make_aware(
                        datetime.combine(day, time(hour, random.choice([0, 30])))
                    )
                    end = start + timedelta(minutes=service.duration_min)
                    if Reservation.objects.filter(
                        barber=barber, start_time__lt=end, end_time__gt=start
                    ).exists():
                        continue
                    if day_offset < 0:
                        status = random.choice([
                            Reservation.Status.COMPLETED,
                            Reservation.Status.COMPLETED,
                            Reservation.Status.NO_SHOW,
                        ])
                    elif day_offset == 0:
                        status = random.choice([
                            Reservation.Status.CHECKED_IN, Reservation.Status.CONFIRMED
                        ])
                    else:
                        status = random.choice([
                            Reservation.Status.CONFIRMED,
                            Reservation.Status.CONFIRMED,
                            Reservation.Status.REQUESTED,
                        ])
                    Reservation.objects.create(
                        shop=shop, customer=random.choice(customers), barber=barber,
                        service=service, status=status,
                        start_time=start, end_time=end,
                        price_snapshot=service.price, currency_snapshot=service.currency,
                        notes=random.choice(["", "", "First visit."]),
                    )
                    made_res += 1

        # ---- QR codes ----------------------------------------------------
        for label in ["Front Window", "Reception Desk", "Waiting Area"]:
            qr, _ = QRCode.objects.get_or_create(
                shop=shop, label=label, defaults={"is_active": True}
            )
            for d in range(14):
                QRScanDaily.objects.update_or_create(
                    qr=qr, date=(now - timedelta(days=d)).date(),
                    defaults={"count": random.randint(2, 40)},
                )

        # ---- notifications -------------------------------------------------
        if not Notification.objects.filter(shop=shop).exists():
            for customer in customers[:5]:
                Notification.objects.create(
                    user=customer, shop=shop, type="order_accepted",
                    payload={"shop": shop.name, "message": "Your style request was accepted."},
                    read_at=None if random.random() < 0.6 else now,
                )

        # ---- summary ---------------------------------------------------
        out = self.stdout
        out.write("")
        out.write(self.style.SUCCESS(f"Demo shop ready: {shop.name}"))
        out.write(f"   shop id      {shop.id}")
        out.write(f"   slug         /s/{shop.slug}")
        out.write(f"   staff        {ShopMembership.objects.filter(shop=shop).count()}")
        out.write(f"   customers    {ShopCustomer.objects.filter(shop=shop).count()}")
        out.write(f"   categories   {Category.objects.filter(shop=shop).count()}")
        out.write(f"   hairstyles   {Hairstyle.objects.filter(shop=shop).count()}")
        out.write(f"   services     {Service.objects.filter(shop=shop).count()}")
        out.write(f"   orders       {StyleOrder.objects.filter(shop=shop).count()}")
        out.write(f"   reservations {Reservation.objects.filter(shop=shop).count()}")
        out.write(f"   QR codes     {QRCode.objects.filter(shop=shop).count()}")
        out.write("")
        out.write(f"   every demo login uses the password: {DEMO_PASSWORD}")
        out.write(f"   shop admin:  owner@{DEMO_EMAIL_DOMAIN}")
        out.write(f"   barber:      barber.dawit@{DEMO_EMAIL_DOMAIN}")
        out.write(f"   customer:    abel@{DEMO_EMAIL_DOMAIN}")
        out.write(f"   staff dashboard: /staff/{shop.id}")

    # ---------------------------------------------------------------- helper

    def _user(self, handle, full_name):
        """A verified demo account with a known password."""
        User = get_user_model()
        email = f"{handle}@{DEMO_EMAIL_DOMAIN}"
        user, created = User.objects.get_or_create(email=email, defaults={"name": full_name})
        if created or not user.has_usable_password():
            user.set_password(DEMO_PASSWORD)
        user.name = full_name
        user.email_verified_at = user.email_verified_at or timezone.now()
        user.save()
        EmailAddress.objects.update_or_create(
            user=user, email=email, defaults={"verified": True, "primary": True}
        )
        return user
