import os


class Settings:
    AI_SERVICE_SIGNING_KEY: str = os.environ.get("AI_SERVICE_SIGNING_KEY", "dev-signing-key")
    DEBUG: bool = os.environ.get("DEBUG", "false").lower() == "true"
    MODEL_PATH: str = os.environ.get(
        "FACE_LANDMARKER_MODEL_PATH",
        "face_landmarker_v2_with_blendshapes.task",
    )
    MAX_IMAGE_SIZE: int = 8 * 1024 * 1024  # 8 MB
    MAX_IMAGE_DIMENSION: int = 4096


settings = Settings()
