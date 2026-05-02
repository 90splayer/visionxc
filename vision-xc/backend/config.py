"""
Sentinel AI — Centralised Configuration
Reads from environment variables / .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Detection
    CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.45"))
    YOLO_MODEL: str = os.getenv("YOLO_MODEL", "yolov8n.pt")

    # Classes we care about (COCO class IDs)
    TARGET_CLASSES: dict = {
        0: "person",
        2: "car",
        3: "motorcycle",
        5: "bus",
        7: "truck",
    }

    # Tracking
    TRACKER_MAX_AGE: int = int(os.getenv("TRACKER_MAX_AGE", "30"))
    TRACKER_MIN_HITS: int = int(os.getenv("TRACKER_MIN_HITS", "3"))

    # Counting — virtual line
    CROSSING_LINE_POSITION: float = float(os.getenv("CROSSING_LINE_POSITION", "0.5"))

    # Alert thresholds
    LOITERING_SECONDS: int = int(os.getenv("LOITERING_SECONDS", "10"))
    CROWD_THRESHOLD: int = int(os.getenv("CROWD_THRESHOLD", "8"))
    STOPPED_VEHICLE_SECONDS: int = int(os.getenv("STOPPED_VEHICLE_SECONDS", "15"))
    OFF_HOURS_START: int = int(os.getenv("OFF_HOURS_START", "22"))
    OFF_HOURS_END: int = int(os.getenv("OFF_HOURS_END", "6"))

    # Streaming
    STREAM_FPS: int = int(os.getenv("STREAM_FPS", "20"))
    STREAM_QUALITY: int = int(os.getenv("STREAM_QUALITY", "85"))

    # CORS
    ALLOWED_ORIGINS: list = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")


settings = Settings()
