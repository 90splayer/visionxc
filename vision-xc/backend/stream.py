"""
Sentinel AI — Video Capture & Annotation Pipeline
Handles frame capture from webcam / file / RTSP, runs the full AI pipeline,
draws overlays, and yields annotated JPEG frames for MJPEG streaming.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import AsyncGenerator, Optional

import cv2
import numpy as np

from alerts import alert_engine
from config import settings
from counter import counter
from detector import detector
from tracker import tracker

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Colour palette for track IDs
# ---------------------------------------------------------------------------
_PALETTE = [
    (0, 212, 255),   # cyan
    (57, 255, 20),   # neon green
    (255, 165, 0),   # orange
    (238, 130, 238), # violet
    (255, 69, 0),    # red-orange
    (30, 144, 255),  # dodger blue
    (255, 215, 0),   # gold
    (50, 205, 50),   # lime
]

def _track_color(track_id: int) -> tuple:
    return _PALETTE[track_id % len(_PALETTE)]


# ---------------------------------------------------------------------------
# Shared state (written by pipeline thread, read by API)
# ---------------------------------------------------------------------------

class StreamState:
    def __init__(self):
        self.running: bool = False
        self.source_type: str = ""
        self.source: str = ""
        self.people_now: int = 0
        self.vehicles_now: int = 0
        self.fps: float = 0.0
        self._frame: Optional[bytes] = None
        self._lock = threading.Lock()
        self.error: Optional[str] = None

    def set_frame(self, jpeg: bytes):
        with self._lock:
            self._frame = jpeg

    def get_frame(self) -> Optional[bytes]:
        with self._lock:
            return self._frame


state = StreamState()


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _draw_overlay(
    frame: np.ndarray,
    tracks,
    line_y: int,
    entries: int,
    exits: int,
    fps: float,
) -> np.ndarray:
    h, w = frame.shape[:2]

    # --- Virtual counting line ---
    cv2.line(frame, (0, line_y), (w, line_y), (0, 212, 255), 2)
    cv2.putText(frame, "COUNT LINE", (10, line_y - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 212, 255), 1, cv2.LINE_AA)

    # --- Tracked objects ---
    for obj in tracks:
        color = _track_color(obj.track_id)
        x1, y1, x2, y2 = int(obj.x1), int(obj.y1), int(obj.x2), int(obj.y2)

        # Bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Label background
        label = f"{obj.label} #{obj.track_id} {obj.confidence:.0%}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (x1, y1 - th - 6), (x1 + tw + 4, y1), color, -1)
        cv2.putText(frame, label, (x1 + 2, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)

        # Center dot
        cx, cy = int(obj.cx), int(obj.cy)
        cv2.circle(frame, (cx, cy), 3, color, -1)

    # --- HUD (top-right overlay) ---
    hud_lines = [
        f"FPS: {fps:.1f}",
        f"IN:  {entries}",
        f"OUT: {exits}",
    ]
    for i, txt in enumerate(hud_lines):
        cv2.putText(frame, txt, (w - 120, 24 + i * 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 212, 255), 1, cv2.LINE_AA)

    # --- Sentinel watermark ---
    cv2.putText(frame, "SENTINEL AI", (8, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 212, 255), 1, cv2.LINE_AA)

    return frame


# ---------------------------------------------------------------------------
# Pipeline thread
# ---------------------------------------------------------------------------

def _pipeline(source_type: str, source: str):
    """Runs in a background thread. Captures frames → detects → tracks → annotates → streams."""
    global state

    logger.info("Pipeline starting: type=%s source=%s", source_type, source)

    # Open capture
    if source_type == "webcam":
        cap_src = int(source) if source.isdigit() else 0
    elif source_type == "file":
        cap_src = source
    elif source_type == "rtsp":
        cap_src = source
    else:
        state.error = f"Unknown source type: {source_type}"
        state.running = False
        return

    cap = cv2.VideoCapture(cap_src)
    if not cap.isOpened():
        state.error = "Camera unavailable — could not open video source."
        state.running = False
        logger.error("Could not open video source: %s", cap_src)
        return

    state.error = None
    tracker.reset()
    counter.reset()
    alert_engine.reset()

    frame_interval = 1.0 / settings.STREAM_FPS
    prev_time = time.time()

    while state.running:
        loop_start = time.time()
        ret, frame = cap.read()

        if not ret:
            if source_type == "file":
                # Loop the video file
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            logger.warning("Frame read failed — stopping pipeline.")
            state.error = "Camera feed lost."
            break

        # Resize for speed (keep aspect)
        h, w = frame.shape[:2]
        target_w = 960
        if w > target_w:
            scale = target_w / w
            frame = cv2.resize(frame, (target_w, int(h * scale)))
            h, w = frame.shape[:2]

        # AI pipeline
        detections = detector.detect(frame)
        tracks = tracker.update(detections)

        # Counting
        counter.set_line(h)
        counter.update(tracks)

        # Alerts
        alert_engine.update(tracks)

        # Update shared metrics
        state.people_now = sum(1 for t in tracks if t.is_person())
        state.vehicles_now = sum(1 for t in tracks if t.is_vehicle())

        # FPS
        now = time.time()
        fps = 1.0 / max(now - prev_time, 1e-6)
        state.fps = fps
        prev_time = now

        # Draw overlays
        annotated = _draw_overlay(
            frame, tracks, int(counter.line_y),
            counter.entries, counter.exits, fps,
        )

        # Encode as JPEG
        ok, buf = cv2.imencode(
            ".jpg", annotated,
            [cv2.IMWRITE_JPEG_QUALITY, settings.STREAM_QUALITY],
        )
        if ok:
            state.set_frame(buf.tobytes())

        # Throttle to target FPS
        elapsed = time.time() - loop_start
        sleep_for = frame_interval - elapsed
        if sleep_for > 0:
            time.sleep(sleep_for)

    cap.release()
    state.running = False
    logger.info("Pipeline stopped.")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def start_pipeline(source_type: str, source: str):
    """Start the capture + AI pipeline in a daemon thread."""
    if state.running:
        stop_pipeline()
        time.sleep(0.5)

    state.running = True
    state.source_type = source_type
    state.source = source

    t = threading.Thread(target=_pipeline, args=(source_type, source), daemon=True)
    t.start()
    logger.info("Pipeline thread started.")


def stop_pipeline():
    """Signal the pipeline to stop and wait briefly."""
    state.running = False
    state.source_type = ""
    state.source = ""
    time.sleep(0.3)


async def frame_generator() -> AsyncGenerator[bytes, None]:
    """
    Async generator that yields MJPEG multipart frames.
    Suitable for a StreamingResponse.
    """
    boundary = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
    while True:
        frame = state.get_frame()
        if frame:
            yield boundary + frame + b"\r\n"
        await asyncio.sleep(1 / settings.STREAM_FPS)
