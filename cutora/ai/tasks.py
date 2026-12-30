from celery import shared_task
from django.conf import settings
from django.core.files.storage import storages
from django.utils import timezone


@shared_task
def process_ai_session(session_id):
    from .models import AICaptureImage, AISession
    from .providers import FaceViews, MediaPipeProvider
    from .services import score_hairstyles

    session = AISession.objects.get(id=session_id)
    session.status = AISession.Status.PROCESSING
    session.save(update_fields=["status", "updated_at"])

    try:
        images = session.images.filter(deleted_at__isnull=True)
        private_storage = storages["private"]

        has_images = images.exists()

        if has_images:
            views_data = {}
            for img in images:
                file_obj = private_storage.open(img.storage_key)
                views_data[img.view] = file_obj.read()
                file_obj.close()

            face_views = FaceViews(
                front=views_data.get("FRONT", b""),
                left=views_data.get("LEFT", b""),
                right=views_data.get("RIGHT", b""),
            )

            provider = MediaPipeProvider(
                service_url=settings.AI_SERVICE_URL,
                signing_key=settings.AI_SERVICE_SIGNING_KEY,
            )

            measurements = provider.analyze(face_views)

            session.provider = provider.name
            session.provider_version = provider.version
            session.measurements = measurements.raw
            session.face_shape = measurements.face_shape
            session.shape_confidence = measurements.confidence
        else:
            questionnaire = session.questionnaire or {}
            face_shape = questionnaire.get("face_shape", "")
            session.face_shape = face_shape
            session.shape_confidence = AISession.Confidence.UNCERTAIN
            session.provider = "questionnaire"
            session.provider_version = "1.0.0"

        score_hairstyles(session, session.shop_id)

        session.status = AISession.Status.SUCCEEDED
        session.save()

        if has_images and not session.keep_images_until:
            for img in images:
                try:
                    private_storage.delete(img.storage_key)
                except Exception:
                    pass
                img.deleted_at = timezone.now()
                img.save(update_fields=["deleted_at"])

    except Exception as e:
        session.status = AISession.Status.FAILED
        session.save(update_fields=["status", "updated_at"])
        raise
