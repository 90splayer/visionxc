"""
Sentinel AI — FastAPI Backend
Provides REST endpoints for camera control, metrics, alerts, and MJPEG stream.
"""
from __future__ import annotations

import logging
import os
import shutil
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from alerts import alert_engine
from config import settings
from counter import counter
from detector import detector
from stream import frame_generator, start_pipeline, state, stop_pipeline

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("sentinel.api")

UPLOAD_DIR = Path("/tmp/sentinel_uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Lifespan: load model at startup
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Loading YOLO model…")
    try:
        detector.load()
        logger.info("YOLO model ready.")
    except Exception as exc:
        logger.error("Model load failed: %s", exc)
    yield
    stop_pipeline()
    logger.info("Sentinel AI shutdown.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Sentinel AI",
    description="Real-Time Smart Surveillance API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CameraStartRequest(BaseModel):
    source_type: Literal["webcam", "file", "rtsp"]
    source: str = "0"  # device index, file path, or RTSP URL


class CameraResponse(BaseModel):
    status: str
    message: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model_loaded": detector.is_loaded,
        "stream_running": state.running,
    }


@app.post("/camera/start", response_model=CameraResponse)
async def camera_start(req: CameraStartRequest):
    if not detector.is_loaded:
        raise HTTPException(503, "YOLO model not loaded. Check server logs.")

    start_pipeline(req.source_type, req.source)
    # Give it a moment to fail fast
    time.sleep(0.8)

    if state.error:
        stop_pipeline()
        raise HTTPException(422, state.error)

    return CameraResponse(status="started", message=f"Stream started: {req.source_type}")


@app.post("/camera/stop", response_model=CameraResponse)
async def camera_stop():
    stop_pipeline()
    return CameraResponse(status="stopped", message="Stream stopped.")


@app.post("/camera/upload")
async def camera_upload(file: UploadFile = File(...)):
    """Accept an uploaded video file and start streaming it."""
    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(400, "Only video files are accepted.")

    dest = UPLOAD_DIR / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    if not detector.is_loaded:
        raise HTTPException(503, "YOLO model not loaded.")

    start_pipeline("file", str(dest))
    time.sleep(0.8)

    if state.error:
        stop_pipeline()
        raise HTTPException(422, state.error)

    return {"status": "started", "file": file.filename}


@app.get("/metrics")
async def metrics():
    return {
        "people_now": state.people_now,
        "vehicles_now": state.vehicles_now,
        "entries": counter.entries,
        "exits": counter.exits,
        "alerts_today": alert_engine.alerts_today,
        "fps": round(state.fps, 1),
        "stream_running": state.running,
        "source_type": state.source_type,
        "error": state.error,
    }


@app.get("/alerts")
async def alerts(limit: int = 50):
    return {"alerts": alert_engine.alerts[:limit]}


@app.get("/stream")
async def stream():
    """MJPEG stream endpoint."""
    if not state.running:
        raise HTTPException(404, "No active stream. Start camera first.")

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@app.get("/config")
async def get_config():
    """Return current runtime configuration."""
    return {
        "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
        "loitering_seconds": settings.LOITERING_SECONDS,
        "crowd_threshold": settings.CROWD_THRESHOLD,
        "stopped_vehicle_seconds": settings.STOPPED_VEHICLE_SECONDS,
        "crossing_line_position": settings.CROSSING_LINE_POSITION,
        "off_hours_start": settings.OFF_HOURS_START,
        "off_hours_end": settings.OFF_HOURS_END,
        "stream_fps": settings.STREAM_FPS,
        "yolo_model": settings.YOLO_MODEL,
    }
