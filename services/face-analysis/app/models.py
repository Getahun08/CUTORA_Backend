from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FaceView(str, Enum):
    FRONT = "FRONT"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class FaceMeasurements(BaseModel):
    face_length_to_width_ratio: float = Field(description="Ratio of face length to width from front view")
    forehead_width_ratio: float = Field(description="Forehead width relative to face width")
    cheekbone_width_ratio: float = Field(description="Cheekbone width relative to face width")
    jaw_width_ratio: float = Field(description="Jaw width relative to face width")
    jaw_angle: Optional[float] = Field(None, description="Jaw angle from side view in degrees")
    chin_projection: Optional[float] = Field(None, description="Chin projection ratio from side view")


class FaceShape(str, Enum):
    OVAL = "oval"
    ROUND = "round"
    SQUARE = "square"
    OBLONG = "oblong"
    HEART = "heart"
    DIAMOND = "diamond"


class Confidence(str, Enum):
    CLEAR = "clear"
    LIKELY = "likely"
    UNCERTAIN = "uncertain"


class FaceClassification(BaseModel):
    shape: FaceShape
    confidence: Confidence


class ViewResult(BaseModel):
    view: FaceView
    measurements: FaceMeasurements


class AnalysisResponse(BaseModel):
    views: list[ViewResult]
    classification: FaceClassification
    provider: str = "mediapipe"
    provider_version: str = "0.10.21"


class HealthResponse(BaseModel):
    status: str = "ok"
    provider: str = "mediapipe"
    model_loaded: bool = False


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
