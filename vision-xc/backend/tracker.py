"""
Sentinel AI — Multi-Object Tracker
Implements a lightweight ByteTrack-inspired tracker using IoU + Kalman filter.
Falls back gracefully if lap (linear assignment) is installed.

Each tracked object gets a persistent integer ID across frames.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from config import settings
from detector import Detection

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Kalman Filter for 2-D bounding box state
# State: [x, y, w, h, vx, vy, vw, vh]
# ---------------------------------------------------------------------------

class KalmanBoxTracker:
    """Tracks a single bounding box with a Kalman filter."""

    _count = 0  # global ID counter

    def __init__(self, bbox: List[float], class_id: int, label: str):
        KalmanBoxTracker._count += 1
        self.id: int = KalmanBoxTracker._count
        self.class_id = class_id
        self.label = label
        self.hits = 1
        self.hit_streak = 1
        self.age = 0
        self.time_since_update = 0

        # Simple constant-velocity Kalman state: [cx, cy, w, h, vcx, vcy, vw, vh]
        x1, y1, x2, y2 = bbox
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        w = x2 - x1
        h = y2 - y1
        self._state = np.array([cx, cy, w, h, 0., 0., 0., 0.], dtype=float)

        # Uncertainty (simple diagonal)
        self._P = np.eye(8) * 10.0
        self._Q = np.eye(8) * 0.1   # process noise
        self._R = np.eye(4) * 1.0   # measurement noise

        # Transition
        self._F = np.eye(8)
        for i in range(4):
            self._F[i, i + 4] = 1.0  # position += velocity

        # Measurement matrix (observe position only)
        self._H = np.zeros((4, 8))
        self._H[:4, :4] = np.eye(4)

    def predict(self) -> np.ndarray:
        """Predict next state."""
        self._state = self._F @ self._state
        self._P = self._F @ self._P @ self._F.T + self._Q
        self.age += 1
        self.time_since_update += 1
        if self.time_since_update > 0:
            self.hit_streak = 0
        return self._to_xyxy()

    def update(self, bbox: List[float]):
        """Update with a new measurement."""
        x1, y1, x2, y2 = bbox
        z = np.array([(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1])

        # Kalman gain
        S = self._H @ self._P @ self._H.T + self._R
        K = self._P @ self._H.T @ np.linalg.inv(S)

        self._state = self._state + K @ (z - self._H @ self._state)
        self._P = (np.eye(8) - K @ self._H) @ self._P

        self.hits += 1
        self.hit_streak += 1
        self.time_since_update = 0

    def _to_xyxy(self) -> np.ndarray:
        cx, cy, w, h = self._state[:4]
        return np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])

    @property
    def bbox(self) -> List[float]:
        arr = self._to_xyxy()
        return arr.tolist()

    @property
    def center(self) -> Tuple[float, float]:
        cx, cy = self._state[0], self._state[1]
        return cx, cy


# ---------------------------------------------------------------------------
# IoU helpers
# ---------------------------------------------------------------------------

def iou(bb1: List[float], bb2: List[float]) -> float:
    """Compute intersection-over-union of two bboxes [x1,y1,x2,y2]."""
    ix1 = max(bb1[0], bb2[0])
    iy1 = max(bb1[1], bb2[1])
    ix2 = min(bb1[2], bb2[2])
    iy2 = min(bb1[3], bb2[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    area1 = (bb1[2] - bb1[0]) * (bb1[3] - bb1[1])
    area2 = (bb2[2] - bb2[0]) * (bb2[3] - bb2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def linear_assignment(cost_matrix: np.ndarray) -> np.ndarray:
    """Hungarian algorithm. Uses scipy if lap unavailable."""
    try:
        import lap
        _, row_ind, col_ind = lap.lapjv(cost_matrix, extend_cost=True)
        return np.array([[r, c] for r, c in enumerate(row_ind) if c >= 0])
    except ImportError:
        from scipy.optimize import linear_sum_assignment
        row_ind, col_ind = linear_sum_assignment(cost_matrix)
        return np.stack([row_ind, col_ind], axis=1)


# ---------------------------------------------------------------------------
# Main Tracker
# ---------------------------------------------------------------------------

@dataclass
class TrackedObject:
    """Snapshot of a tracked object for a single frame."""
    track_id: int
    class_id: int
    label: str
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float = 1.0

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2

    @property
    def bbox(self) -> List[float]:
        return [self.x1, self.y1, self.x2, self.y2]

    def is_person(self) -> bool:
        return self.class_id == 0

    def is_vehicle(self) -> bool:
        return self.class_id in (2, 3, 5, 7)


class ByteTracker:
    """
    Simplified ByteTrack-style multi-object tracker.
    Associates detections across frames via IoU matching + Kalman prediction.
    """

    IOU_THRESHOLD = 0.3
    MIN_IOU_THRESHOLD = 0.1

    def __init__(self):
        self._trackers: List[KalmanBoxTracker] = []
        KalmanBoxTracker._count = 0  # reset IDs on new session

    def reset(self):
        self._trackers = []
        KalmanBoxTracker._count = 0

    def update(self, detections: List[Detection]) -> List[TrackedObject]:
        """
        Match detections to existing tracks and return confirmed tracked objects.
        """
        # Step 1: Predict all existing trackers
        predicted_boxes = []
        for t in self._trackers:
            predicted_boxes.append(t.predict())

        # Step 2: Build cost matrix (1 - IoU)
        dets = detections
        n_dets = len(dets)
        n_trks = len(self._trackers)

        matched_det_ids = set()
        matched_trk_ids = set()

        if n_dets > 0 and n_trks > 0:
            cost = np.zeros((n_trks, n_dets))
            for ti, trk in enumerate(self._trackers):
                for di, det in enumerate(dets):
                    cost[ti, di] = 1.0 - iou(trk.bbox, det.bbox_xyxy)

            assignments = linear_assignment(cost)

            for ti, di in assignments:
                if cost[ti, di] < (1.0 - self.IOU_THRESHOLD):
                    self._trackers[ti].update(dets[di].bbox_xyxy)
                    matched_det_ids.add(di)
                    matched_trk_ids.add(ti)

        # Step 3: Create new trackers for unmatched high-confidence detections
        for di, det in enumerate(dets):
            if di not in matched_det_ids:
                self._trackers.append(
                    KalmanBoxTracker(det.bbox_xyxy, det.class_id, det.label)
                )

        # Step 4: Remove dead trackers
        self._trackers = [
            t for t in self._trackers
            if t.time_since_update <= settings.TRACKER_MAX_AGE
        ]

        # Step 5: Return confirmed tracks
        results: List[TrackedObject] = []
        for t in self._trackers:
            if t.hits >= settings.TRACKER_MIN_HITS or t.time_since_update == 0:
                x1, y1, x2, y2 = t.bbox
                # Find matching detection confidence
                conf = 1.0
                for det in dets:
                    if iou([x1, y1, x2, y2], det.bbox_xyxy) > 0.3:
                        conf = det.confidence
                        break
                results.append(
                    TrackedObject(
                        track_id=t.id,
                        class_id=t.class_id,
                        label=t.label,
                        x1=x1, y1=y1, x2=x2, y2=y2,
                        confidence=conf,
                    )
                )

        return results


# Singleton
tracker = ByteTracker()
