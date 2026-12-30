from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class FaceViews:
    front: bytes
    left: bytes
    right: bytes


@dataclass
class FaceMeasurements:
    face_length_to_width: float = 0.0
    forehead_width: float = 0.0
    cheekbone_width: float = 0.0
    jaw_width: float = 0.0
    jaw_angle: float = 0.0
    chin_projection: float = 0.0
    face_shape: str = ""
    confidence: str = ""
    raw: dict = field(default_factory=dict)


class FaceAnalysisProvider(Protocol):
    name: str
    version: str

    def analyze(self, views: FaceViews) -> FaceMeasurements: ...


class MediaPipeProvider:
    name = "mediapipe"
    version = "0.10.14"

    def __init__(self, service_url: str, signing_key: str):
        self.service_url = service_url
        self.signing_key = signing_key

    def analyze(self, views: FaceViews) -> FaceMeasurements:
        import hashlib
        import hmac
        import json

        import urllib.request

        payload = {
            "front": self._encode(views.front),
            "left": self._encode(views.left),
            "right": self._encode(views.right),
        }
        body = json.dumps(payload).encode()

        signature = hmac.new(
            self.signing_key.encode(), body, hashlib.sha256
        ).hexdigest()

        req = urllib.request.Request(
            f"{self.service_url}/analyze",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Signature": signature,
            },
        )

        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read())

        return FaceMeasurements(
            face_length_to_width=result.get("face_length_to_width", 0),
            forehead_width=result.get("forehead_width", 0),
            cheekbone_width=result.get("cheekbone_width", 0),
            jaw_width=result.get("jaw_width", 0),
            jaw_angle=result.get("jaw_angle", 0),
            chin_projection=result.get("chin_projection", 0),
            face_shape=result.get("face_shape", ""),
            confidence=result.get("confidence", ""),
            raw=result,
        )

    def _encode(self, data: bytes) -> str:
        import base64

        return base64.b64encode(data).decode()


class FakeProvider:
    name = "fake"
    version = "1.0.0"

    def __init__(self):
        from django.conf import settings

        if not settings.DEBUG:
            raise RuntimeError("FakeProvider cannot be used in production")

    def analyze(self, views: FaceViews) -> FaceMeasurements:
        return FaceMeasurements(
            face_length_to_width=1.3,
            forehead_width=0.65,
            cheekbone_width=0.72,
            jaw_width=0.58,
            jaw_angle=125.0,
            chin_projection=0.4,
            face_shape="OVAL",
            confidence="CLEAR",
            raw={"provider": "fake"},
        )
