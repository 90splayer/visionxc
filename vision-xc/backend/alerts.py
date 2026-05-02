"""
Sentinel AI — Alert Engine
Detects anomalous behaviour from tracked objects:
  • Loitering      — person in frame > N seconds
  • Crowding       — too many people at once
  • Off-Hours      — motion during restricted time window
  • Stopped Vehicle — vehicle stationary > N seconds
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Dict, List

from config import settings
from tracker import TrackedObject

logger = logging.getLogger(__name__)

MAX_ALERTS = 200  # rolling buffer cap


class Alert:
    def __init__(self, alert_type: str, message: str, severity: str = "warning"):
        self.id = int(time.time() * 1000)
        self.alert_type = alert_type
        self.message = message
        self.severity = severity  # info | warning | critical
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.alert_type,
            "message": self.message,
            "severity": self.severity,
            "timestamp": self.timestamp,
        }


class AlertEngine:
    def __init__(self):
        self._alerts: List[Alert] = []
        self._first_seen: Dict[int, float] = {}    # track_id → first epoch time
        self._position_history: Dict[int, list] = {}  # track_id → list of (cx,cy)
        self._crowd_alerted_at: float = 0.0
        self._offhours_alerted_at: float = 0.0

    def reset(self):
        self._alerts.clear()
        self._first_seen.clear()
        self._position_history.clear()
        self._crowd_alerted_at = 0.0
        self._offhours_alerted_at = 0.0

    @property
    def alerts(self) -> List[dict]:
        return [a.to_dict() for a in reversed(self._alerts)]

    @property
    def alerts_today(self) -> int:
        today = datetime.now(timezone.utc).date().isoformat()
        return sum(1 for a in self._alerts if a.timestamp.startswith(today))

    def _push(self, alert: Alert):
        self._alerts.append(alert)
        if len(self._alerts) > MAX_ALERTS:
            self._alerts.pop(0)
        logger.info("[ALERT] %s: %s", alert.alert_type, alert.message)

    def _is_stationary(self, history: list, threshold_px: float = 15.0) -> bool:
        """Returns True if all recorded positions are within threshold_px."""
        if len(history) < 5:
            return False
        xs = [p[0] for p in history[-20:]]
        ys = [p[1] for p in history[-20:]]
        return (max(xs) - min(xs)) < threshold_px and (max(ys) - min(ys)) < threshold_px

    def update(self, tracks: list[TrackedObject]):
        now = time.time()
        current_hour = datetime.now().hour
        current_ids = set()

        # ---- Per-track checks ------------------------------------------------
        people_count = sum(1 for t in tracks if t.is_person())

        for obj in tracks:
            tid = obj.track_id
            current_ids.add(tid)

            # Track first-seen time
            if tid not in self._first_seen:
                self._first_seen[tid] = now
            elapsed = now - self._first_seen[tid]

            # Track position history
            if tid not in self._position_history:
                self._position_history[tid] = []
            self._position_history[tid].append((obj.cx, obj.cy))
            if len(self._position_history[tid]) > 100:
                self._position_history[tid].pop(0)

            # --- Loitering (persons only) ---
            if obj.is_person() and elapsed > settings.LOITERING_SECONDS:
                # Only alert once per ID
                key = f"loiter_{tid}"
                if not any(a.alert_type == key for a in self._alerts[-20:]):
                    self._push(Alert(
                        alert_type=key,
                        message=f"Person #{tid} loitering for {int(elapsed)}s in frame",
                        severity="warning",
                    ))

            # --- Stopped Vehicle ---
            if obj.is_vehicle() and elapsed > settings.STOPPED_VEHICLE_SECONDS:
                if self._is_stationary(self._position_history[tid]):
                    key = f"stopped_{tid}"
                    if not any(a.alert_type == key for a in self._alerts[-20:]):
                        self._push(Alert(
                            alert_type=key,
                            message=f"{obj.label.capitalize()} #{tid} stationary for {int(elapsed)}s",
                            severity="warning",
                        ))

        # ---- Scene-level checks ----------------------------------------------

        # --- Crowding ---
        if people_count >= settings.CROWD_THRESHOLD:
            if now - self._crowd_alerted_at > 30:  # re-alert every 30s max
                self._push(Alert(
                    alert_type="crowding",
                    message=f"Crowd detected: {people_count} people in frame (threshold: {settings.CROWD_THRESHOLD})",
                    severity="critical",
                ))
                self._crowd_alerted_at = now

        # --- Off-Hours Motion ---
        if tracks:
            start = settings.OFF_HOURS_START
            end = settings.OFF_HOURS_END
            in_window = (
                (start <= end and start <= current_hour < end) or
                (start > end and (current_hour >= start or current_hour < end))
            )
            if in_window and now - self._offhours_alerted_at > 60:
                self._push(Alert(
                    alert_type="off_hours",
                    message=f"Off-hours motion detected at {datetime.now().strftime('%H:%M')}",
                    severity="critical",
                ))
                self._offhours_alerted_at = now

        # Purge stale tracking data
        gone = set(self._first_seen.keys()) - current_ids
        for tid in gone:
            self._first_seen.pop(tid, None)
            self._position_history.pop(tid, None)


# Singleton
alert_engine = AlertEngine()
