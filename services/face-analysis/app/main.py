import hashlib
import hmac
import logging
import time

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from .analyzer import analyzer
from .config import settings
from .models import (
    AnalysisResponse,
    ErrorResponse,
    FaceView,
    HealthResponse,
)

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CUTORA Face Analysis Service",
    description="Private face geometry analysis service using MediaPipe",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url=None,
)


@app.middleware("http")
async def verify_signature(request: Request, call_next):
    if request.url.path in ("/health", "/docs", "/openapi.json"):
        return await call_next(request)

    signature = request.headers.get("X-Signature")
    timestamp = request.headers.get("X-Timestamp")

    if not signature or not timestamp:
        return JSONResponse(
            status_code=401,
            content={"error": "Missing signature headers"},
        )

    try:
        ts = int(timestamp)
        if abs(time.time() - ts) > 300:
            return JSONResponse(
                status_code=401,
                content={"error": "Request timestamp expired"},
            )
    except ValueError:
        return JSONResponse(
            status_code=401,
            content={"error": "Invalid timestamp"},
        )

    body = await request.body()
    expected = hmac.new(
        settings.AI_SERVICE_SIGNING_KEY.encode(),
        f"{timestamp}:{request.url.path}".encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected):
        return JSONResponse(
            status_code=401,
            content={"error": "Invalid signature"},
        )

    return await call_next(request)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        provider="mediapipe",
        model_loaded=analyzer.is_loaded,
    )


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def analyze_faces(
    front: UploadFile = File(..., description="Front face view image"),
    left: UploadFile = File(None, description="Left side face view image"),
    right: UploadFile = File(None, description="Right side face view image"),
):
    if not analyzer.is_loaded:
        raise HTTPException(status_code=503, detail="Face analysis model not loaded")

    views = []
    errors = []

    for upload, view_type in [
        (front, FaceView.FRONT),
        (left, FaceView.LEFT),
        (right, FaceView.RIGHT),
    ]:
        if upload is None:
            continue

        try:
            image_bytes = await upload.read()
            result = analyzer.analyze(image_bytes, view_type)
            views.append(result)
        except ValueError as e:
            errors.append(f"{view_type.value}: {str(e)}")
        except Exception as e:
            logger.exception("Error analyzing %s view", view_type.value)
            errors.append(f"{view_type.value}: Analysis failed")

    if errors and not views:
        raise HTTPException(status_code=400, detail="; ".join(errors))

    if not views:
        raise HTTPException(status_code=400, detail="No valid images provided")

    front_result = next((v for v in views if v.view == FaceView.FRONT), None)
    if front_result is None:
        raise HTTPException(status_code=400, detail="Front view is required for classification")

    combined_measurements = front_result.measurements.model_copy()

    for v in views:
        if v.view in (FaceView.LEFT, FaceView.RIGHT):
            if v.measurements.jaw_angle is not None:
                combined_measurements.jaw_angle = v.measurements.jaw_angle
            if v.measurements.chin_projection is not None:
                combined_measurements.chin_projection = v.measurements.chin_projection
            break

    classification = analyzer.classify(combined_measurements)

    return AnalysisResponse(
        views=views,
        classification=classification,
    )
