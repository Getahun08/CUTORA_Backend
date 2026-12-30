import hashlib
import io
import uuid

from django.conf import settings
from django.core.files.storage import storages
from django.shortcuts import get_object_or_404
from PIL import Image as PILImage
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from cutora.core.permissions import IsShopAdmin
from cutora.shops.models import Shop

from .filters import HairstyleFilter
from .models import Category, Favorite, Hairstyle, HairstyleImage
from .serializers import (
    CategorySerializer,
    FavoriteCreateSerializer,
    FavoriteSerializer,
    HairstyleAdminSerializer,
    HairstyleDetailSerializer,
    HairstyleImageSerializer,
    HairstyleListSerializer,
)


class PublicHairstyleListView(generics.ListAPIView):
    serializer_class = HairstyleListSerializer
    permission_classes = [permissions.AllowAny]
    filterset_class = HairstyleFilter

    def get_queryset(self):
        shop = get_object_or_404(Shop, slug=self.kwargs["slug"], status=Shop.Status.ACTIVE)
        return Hairstyle.objects.filter(
            shop=shop, is_active=True
        ).select_related("category").prefetch_related("images")


class PublicHairstyleDetailView(generics.RetrieveAPIView):
    serializer_class = HairstyleDetailSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        shop = get_object_or_404(Shop, slug=self.kwargs["slug"], status=Shop.Status.ACTIVE)
        return Hairstyle.objects.filter(
            shop=shop, is_active=True
        ).select_related("category").prefetch_related("images")


class FavoriteViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "hairstyle_id"

    def get_queryset(self):
        return Favorite.objects.filter(
            customer=self.request.user
        ).select_related("hairstyle__category").prefetch_related("hairstyle__images")

    def create(self, request, *args, **kwargs):
        serializer = FavoriteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        hairstyle = get_object_or_404(
            Hairstyle, id=serializer.validated_data["hairstyle_id"], is_active=True
        )
        fav, created = Favorite.objects.get_or_create(
            customer=request.user, hairstyle=hairstyle
        )
        return Response(
            FavoriteSerializer(fav).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def destroy(self, request, *args, **kwargs):
        Favorite.objects.filter(
            customer=request.user, hairstyle_id=self.kwargs["hairstyle_id"]
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StaffCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return Category.objects.filter(shop_id=self.kwargs["shop_id"])

    def perform_create(self, serializer):
        serializer.save(shop_id=self.kwargs["shop_id"])


class StaffHairstyleViewSet(viewsets.ModelViewSet):
    serializer_class = HairstyleAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsShopAdmin]

    def get_queryset(self):
        return Hairstyle.objects.filter(
            shop_id=self.kwargs["shop_id"]
        ).select_related("category").prefetch_related("images")

    def perform_create(self, serializer):
        serializer.save(shop_id=self.kwargs["shop_id"])

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def images(self, request, shop_id=None, pk=None):
        hairstyle = self.get_object()
        file = request.FILES.get("image")
        if not file:
            return Response(
                {"error": {"code": "missing_image", "message": "No image file provided.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if file.size > settings.MAX_IMAGE_SIZE:
            return Response(
                {"error": {"code": "file_too_large", "message": "Image must be under 8 MB.", "fields": {}}},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            )

        content_type = file.content_type
        if content_type not in settings.ALLOWED_IMAGE_TYPES:
            return Response(
                {"error": {"code": "invalid_type", "message": "Only JPEG, PNG and WebP images are allowed.", "fields": {}}},
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )

        try:
            img = PILImage.open(file)
            img.verify()
            file.seek(0)
            img = PILImage.open(file)
            if img.width > settings.MAX_IMAGE_DIMENSION or img.height > settings.MAX_IMAGE_DIMENSION:
                return Response(
                    {"error": {"code": "image_too_large", "message": f"Image dimensions must be under {settings.MAX_IMAGE_DIMENSION}px.", "fields": {}}},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception:
            return Response(
                {"error": {"code": "invalid_image", "message": "Could not process image.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        output = io.BytesIO()
        img_format = "JPEG" if content_type == "image/jpeg" else "PNG" if content_type == "image/png" else "WEBP"
        img.save(output, format=img_format)
        output.seek(0)

        storage_key = f"catalog/{shop_id}/{uuid.uuid4().hex}.{img_format.lower()}"
        public_storage = storages["default"]
        public_storage.save(storage_key, output)

        is_primary = not hairstyle.images.filter(is_primary=True).exists()
        order = hairstyle.images.count()

        image_obj = HairstyleImage.objects.create(
            hairstyle=hairstyle,
            storage_key=storage_key,
            width=img.width,
            height=img.height,
            is_primary=is_primary,
            sort_order=order,
        )

        return Response(
            HairstyleImageSerializer(image_obj).data,
            status=status.HTTP_201_CREATED,
        )
