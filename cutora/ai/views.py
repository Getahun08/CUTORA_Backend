import hashlib
import io
import uuid

from django.conf import settings
from django.core.files.storage import storages
from django.shortcuts import get_object_or_404
from django.utils import timezone
from PIL import Image as PILImage
from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from cutora.accounts.models import ConsentRecord
from cutora.accounts.serializers import ConsentSerializer
from cutora.shops.models import Shop

from .models import AICaptureImage, AISession
from .serializers import (
    AISessionCreateSerializer,
    AISessionListSerializer,
    AISessionSerializer,
    ConsentCreateSerializer,
)


class ConsentCreateView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = ConsentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        consent = ConsentRecord.objects.create(
            user=request.user,
            purpose=serializer.validated_data["purpose"],
            policy_version=serializer.validated_data["policy_version"],
        )
        return Response(
            ConsentSerializer(consent).data,
            status=status.HTTP_201_CREATED,
        )


class ConsentWithdrawView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        consent = get_object_or_404(ConsentRecord, id=pk, user=request.user)
        consent.withdrawn_at = timezone.now()
        consent.save(update_fields=["withdrawn_at"])

        sessions = AISession.objects.filter(consent=consent)
        for session in sessions:
            for img in session.images.filter(deleted_at__isnull=True):
                private_storage = storages["private"]
                try:
                    private_storage.delete(img.storage_key)
                except Exception:
                    pass
                img.deleted_at = timezone.now()
                img.save(update_fields=["deleted_at"])

        return Response(status=status.HTTP_204_NO_CONTENT)


class AISessionCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request):
        shop_slug = request.data.get("shop_slug", "")
        consent_id = request.data.get("consent_id", "")
        questionnaire_raw = request.data.get("questionnaire", "{}")

        import json

        try:
            questionnaire = json.loads(questionnaire_raw) if isinstance(questionnaire_raw, str) else questionnaire_raw
        except (json.JSONDecodeError, TypeError):
            questionnaire = {}

        shop = get_object_or_404(Shop, slug=shop_slug, status=Shop.Status.ACTIVE)
        consent = get_object_or_404(
            ConsentRecord, id=consent_id, user=request.user, withdrawn_at__isnull=True
        )

        keep_images = request.data.get("keep_images", "false").lower() == "true"
        keep_until = None
        if keep_images:
            from datetime import timedelta

            keep_until = timezone.now() + timedelta(days=settings.FACE_PHOTO_MAX_DAYS)

        session = AISession.objects.create(
            customer=request.user,
            shop=shop,
            consent=consent,
            questionnaire=questionnaire,
            keep_images_until=keep_until,
        )

        private_storage = storages["private"]
        views_mapping = {"front": "FRONT", "left": "LEFT", "right": "RIGHT"}
        has_images = False

        for file_key, view_name in views_mapping.items():
            file = request.FILES.get(file_key)
            if not file:
                continue

            if file.size > settings.MAX_IMAGE_SIZE:
                session.delete()
                return Response(
                    {"error": {"code": "file_too_large", "message": f"{file_key} image must be under 8 MB.", "fields": {}}},
                    status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                )

            try:
                img = PILImage.open(file)
                img.verify()
                file.seek(0)
                img = PILImage.open(file)
                if img.width > settings.MAX_IMAGE_DIMENSION or img.height > settings.MAX_IMAGE_DIMENSION:
                    session.delete()
                    return Response(
                        {"error": {"code": "image_too_large", "message": "Image dimensions exceed limit.", "fields": {}}},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            except Exception:
                session.delete()
                return Response(
                    {"error": {"code": "invalid_image", "message": f"Could not process {file_key} image.", "fields": {}}},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            output = io.BytesIO()
            img.save(output, format="JPEG")
            output.seek(0)
            image_bytes = output.getvalue()

            sha = hashlib.sha256(image_bytes).hexdigest()
            storage_key = f"faces/{session.id}/{uuid.uuid4().hex}.jpg"
            output.seek(0)
            private_storage.save(storage_key, output)

            AICaptureImage.objects.create(
                session=session,
                view=view_name,
                storage_key=storage_key,
                sha256=sha,
                size_bytes=len(image_bytes),
            )
            has_images = True

        from .tasks import process_ai_session

        process_ai_session.delay(str(session.id))

        return Response(
            AISessionSerializer(session).data,
            status=status.HTTP_202_ACCEPTED,
        )


class AISessionDetailView(generics.RetrieveAPIView):
    serializer_class = AISessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AISession.objects.filter(
            customer=self.request.user
        ).prefetch_related("recommendations__hairstyle__images")


class AISessionListView(generics.ListAPIView):
    serializer_class = AISessionListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AISession.objects.filter(
            customer=self.request.user
        ).order_by("-created_at")


class AISessionDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        session = get_object_or_404(AISession, id=pk, customer=request.user)

        private_storage = storages["private"]
        for img in session.images.filter(deleted_at__isnull=True):
            try:
                private_storage.delete(img.storage_key)
            except Exception:
                pass
            img.deleted_at = timezone.now()
            img.save(update_fields=["deleted_at"])

        session.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AIImageLinkView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, view_name):
        session = get_object_or_404(AISession, id=pk, customer=request.user)
        image = get_object_or_404(
            AICaptureImage,
            session=session,
            view=view_name.upper(),
            deleted_at__isnull=True,
        )

        private_storage = storages["private"]
        url = private_storage.url(image.storage_key)
        return Response({"url": url, "expires_in": 300})
