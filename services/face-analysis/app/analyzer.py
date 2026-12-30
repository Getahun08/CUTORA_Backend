import io
import logging
import math
from typing import Optional

import numpy as np
from PIL import Image

from .config import settings
from .models import (
    Confidence,
    FaceClassification,
    FaceMeasurements,
    FaceShape,
    FaceView,
    ViewResult,
)

logger = logging.getLogger(__name__)

try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logger.warning("MediaPipe not available, using fallback mode")


FOREHEAD_LANDMARKS = [70, 63, 105, 66, 107, 338, 299, 296, 334, 293, 300]
LEFT_CHEEK_LANDMARKS = [234]
RIGHT_CHEEK_LANDMARKS = [454]
JAW_LEFT_LANDMARKS = [172]
JAW_RIGHT_LANDMARKS = [397]
CHIN_LANDMARK = 152
FOREHEAD_TOP_LANDMARK = 10
LEFT_EAR_LANDMARK = 234
RIGHT_EAR_LANDMARK = 454
JAW_TIP_LANDMARKS = [172, 397]
NOSE_TIP_LANDMARK = 1


class FaceAnalyzer:
    def __init__(self):
        self._detector = None
        if MEDIAPIPE_AVAILABLE:
            self._init_detector()

    def _init_detector(self):
        try:
            base_options = mp_python.BaseOptions(
                model_asset_path=settings.MODEL_PATH,
            )
            options = vision.FaceLandmarkerOptions(
                base_options=base_options,
                output_face_blendshapes=False,
                output_facial_transformation_matrixes=True,
                num_faces=2,
            )
            self._detector = vision.FaceLandmarker.create_from_options(options)
            logger.info("MediaPipe FaceLandmarker loaded successfully")
        except Exception as e:
            logger.error("Failed to load MediaPipe model: %s", e)
            self._detector = None

    @property
    def is_loaded(self) -> bool:
        return self._detector is not None

    def _validate_image(self, image_bytes: bytes) -> Image.Image:
        if len(image_bytes) > settings.MAX_IMAGE_SIZE:
            raise ValueError(f"Image exceeds {settings.MAX_IMAGE_SIZE // (1024*1024)} MB limit")

        try:
            img = Image.open(io.BytesIO(image_bytes))
        except Exception:
            raise ValueError("Invalid image data")

        if img.width > settings.MAX_IMAGE_DIMENSION or img.height > settings.MAX_IMAGE_DIMENSION:
            raise ValueError(f"Image dimensions exceed {settings.MAX_IMAGE_DIMENSION}px limit")

        if img.mode != "RGB":
            img = img.convert("RGB")

        return img

    def _get_landmarks(self, image_bytes: bytes) -> list:
        if not self._detector:
            raise RuntimeError("Face landmarker model not loaded")

        img = self._validate_image(image_bytes)
        np_image = np.array(img)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np_image)
        result = self._detector.detect(mp_image)

        if not result.face_landmarks:
            raise ValueError("No face detected in image")
        if len(result.face_landmarks) > 1:
            raise ValueError("Multiple faces detected; submit one face per image")

        return result.face_landmarks[0]

    def _compute_distance(self, lm1, lm2) -> float:
        return math.sqrt(
            (lm1.x - lm2.x) ** 2
            + (lm1.y - lm2.y) ** 2
            + (lm1.z - lm2.z) ** 2
        )

    def _measure_front(self, landmarks: list) -> FaceMeasurements:
        face_top = landmarks[FOREHEAD_TOP_LANDMARK]
        face_bottom = landmarks[CHIN_LANDMARK]
        face_length = self._compute_distance(face_top, face_bottom)

        face_left = landmarks[LEFT_EAR_LANDMARK]
        face_right = landmarks[RIGHT_EAR_LANDMARK]
        face_width = self._compute_distance(face_left, face_right)

        length_to_width = face_length / face_width if face_width > 0 else 1.0

        forehead_left = landmarks[70]
        forehead_right = landmarks[300]
        forehead_width = self._compute_distance(forehead_left, forehead_right)
        forehead_ratio = forehead_width / face_width if face_width > 0 else 1.0

        cheek_left = landmarks[LEFT_CHEEK_LANDMARKS[0]]
        cheek_right = landmarks[RIGHT_CHEEK_LANDMARKS[0]]
        cheekbone_width = self._compute_distance(cheek_left, cheek_right)
        cheekbone_ratio = cheekbone_width / face_width if face_width > 0 else 1.0

        jaw_left = landmarks[JAW_LEFT_LANDMARKS[0]]
        jaw_right = landmarks[JAW_RIGHT_LANDMARKS[0]]
        jaw_width = self._compute_distance(jaw_left, jaw_right)
        jaw_ratio = jaw_width / face_width if face_width > 0 else 1.0

        return FaceMeasurements(
            face_length_to_width_ratio=round(length_to_width, 3),
            forehead_width_ratio=round(forehead_ratio, 3),
            cheekbone_width_ratio=round(cheekbone_ratio, 3),
            jaw_width_ratio=round(jaw_ratio, 3),
        )

    def _measure_side(self, landmarks: list) -> dict:
        nose = landmarks[NOSE_TIP_LANDMARK]
        chin = landmarks[CHIN_LANDMARK]
        ear = landmarks[LEFT_EAR_LANDMARK]

        jaw_vec_x = chin.x - ear.x
        jaw_vec_y = chin.y - ear.y
        horizontal_x = 1.0
        horizontal_y = 0.0

        dot = jaw_vec_x * horizontal_x + jaw_vec_y * horizontal_y
        mag_jaw = math.sqrt(jaw_vec_x**2 + jaw_vec_y**2)
        if mag_jaw > 0:
            cos_angle = dot / mag_jaw
            cos_angle = max(-1.0, min(1.0, cos_angle))
            jaw_angle = math.degrees(math.acos(cos_angle))
        else:
            jaw_angle = 0.0

        forehead = landmarks[FOREHEAD_TOP_LANDMARK]
        face_depth = abs(nose.z - ear.z)
        chin_depth = abs(chin.z - ear.z)
        chin_projection = chin_depth / face_depth if face_depth > 0 else 0.5

        return {
            "jaw_angle": round(jaw_angle, 1),
            "chin_projection": round(chin_projection, 3),
        }

    def analyze(self, image_bytes: bytes, view: FaceView) -> ViewResult:
        landmarks = self._get_landmarks(image_bytes)

        if view == FaceView.FRONT:
            measurements = self._measure_front(landmarks)
        else:
            front_measurements = self._measure_front(landmarks)
            side_data = self._measure_side(landmarks)
            measurements = FaceMeasurements(
                face_length_to_width_ratio=front_measurements.face_length_to_width_ratio,
                forehead_width_ratio=front_measurements.forehead_width_ratio,
                cheekbone_width_ratio=front_measurements.cheekbone_width_ratio,
                jaw_width_ratio=front_measurements.jaw_width_ratio,
                jaw_angle=side_data["jaw_angle"],
                chin_projection=side_data["chin_projection"],
            )

        return ViewResult(view=view, measurements=measurements)

    def classify(self, measurements: FaceMeasurements) -> FaceClassification:
        ratio = measurements.face_length_to_width_ratio
        forehead = measurements.forehead_width_ratio
        jaw = measurements.jaw_width_ratio
        cheekbone = measurements.cheekbone_width_ratio

        scores: dict[FaceShape, float] = {shape: 0.0 for shape in FaceShape}

        if 1.3 <= ratio <= 1.5 and abs(forehead - jaw) < 0.15:
            scores[FaceShape.OVAL] += 2.0
        elif 1.2 <= ratio <= 1.4:
            scores[FaceShape.OVAL] += 1.0

        if ratio < 1.25 and abs(forehead - jaw) < 0.1:
            scores[FaceShape.ROUND] += 2.0
        elif ratio < 1.3:
            scores[FaceShape.ROUND] += 1.0

        if ratio < 1.3 and abs(forehead - jaw) < 0.08 and jaw > 0.85:
            scores[FaceShape.SQUARE] += 2.0
        elif ratio < 1.35 and jaw > 0.8:
            scores[FaceShape.SQUARE] += 1.0

        if ratio > 1.5:
            scores[FaceShape.OBLONG] += 2.0
        elif ratio > 1.4:
            scores[FaceShape.OBLONG] += 1.0

        if forehead > jaw + 0.12 and cheekbone > jaw + 0.08:
            scores[FaceShape.HEART] += 2.0
        elif forehead > jaw + 0.06:
            scores[FaceShape.HEART] += 1.0

        if cheekbone > forehead + 0.08 and cheekbone > jaw + 0.08:
            scores[FaceShape.DIAMOND] += 2.0
        elif cheekbone > forehead + 0.04 and cheekbone > jaw + 0.04:
            scores[FaceShape.DIAMOND] += 1.0

        sorted_shapes = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        best_shape = sorted_shapes[0][0]
        best_score = sorted_shapes[0][1]
        second_score = sorted_shapes[1][1] if len(sorted_shapes) > 1 else 0.0

        margin = best_score - second_score
        if best_score >= 2.0 and margin >= 1.0:
            confidence = Confidence.CLEAR
        elif best_score >= 1.0 and margin >= 0.5:
            confidence = Confidence.LIKELY
        else:
            confidence = Confidence.UNCERTAIN

        return FaceClassification(shape=best_shape, confidence=confidence)


analyzer = FaceAnalyzer()
