"""
Sentinel AI — YOLO Detection Engine
Wraps Ultralytics YOLOv8 for object detection.
Returns structured Detection objects for downstream processing.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List

import numpy as np

from config import settings

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Single detection result from YOLO."""
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    class_id: int
    label: str

    @property
    def bbox_xyxy(self) -> List[float]:
        return [self.x1, self.y1, self.x2, self.y2]

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    def is_person(self) -> bool:
        return self.class_id == 0

    def is_vehicle(self) -> bool:
        return self.class_id in (2, 3, 5, 7)


class Detector:
    """
    Wraps YOLOv8 inference.
    Thread-safe: the YOLO model is loaded once and reused each frame.
    """

    def __init__(self):
        self._model = None

    def load(self):
        """Download and load the YOLO model (called once at startup)."""
        try:
            import torch
            from ultralytics import YOLO

            # PyTorch 2.6+ changed weights_only default to True, which breaks
            # Ultralytics model loading. Patch torch.load to force weights_only=False
            # for trusted Ultralytics checkpoints only.
            _original_torch_load = torch.load

            def _patched_torch_load(f, *args, **kwargs):
                kwargs.setdefault("weights_only", False)
                return _original_torch_load(f, *args, **kwargs)

            torch.load = _patched_torch_load

            logger.info("Loading YOLO model: %s", settings.YOLO_MODEL)
            self._model = YOLO(settings.YOLO_MODEL)

            # Restore original torch.load after model is loaded
            torch.load = _original_torch_load

            # Warm up with a dummy frame so first real frame isn't slow
            dummy = np.zeros((640, 640, 3), dtype=np.uint8)
            self._model(dummy, verbose=False)
            logger.info("YOLO model loaded and warmed up.")

        except Exception as exc:
            logger.error("Failed to load YOLO model: %s", exc)
            raise RuntimeError(
                f"Could not load YOLO model '{settings.YOLO_MODEL}'. "
                "Try: pip install -U ultralytics torch torchvision"
            ) from exc

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run inference on a single BGR frame.
        Returns a list of Detection objects for target classes only.
        """
        if self._model is None:
            raise RuntimeError("Detector not loaded. Call detector.load() first.")

        results = self._model(
            frame,
            conf=settings.CONFIDENCE_THRESHOLD,
            classes=list(settings.TARGET_CLASSES.keys()),
            verbose=False,
        )[0]

        detections: List[Detection] = []
        if results.boxes is None:
            return detections

        for box in results.boxes:
            cls_id = int(box.cls[0].item())
            if cls_id not in settings.TARGET_CLASSES:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0].item())
            label = settings.TARGET_CLASSES[cls_id]

            detections.append(
                Detection(
                    x1=x1, y1=y1, x2=x2, y2=y2,
                    confidence=conf,
                    class_id=cls_id,
                    label=label,
                )
            )

        return detections


# Singleton instance shared across the app
detector = Detector()
