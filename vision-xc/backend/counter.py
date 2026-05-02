"""
Sentinel AI — Entry / Exit Counter
Tracks when objects cross a virtual horizontal line.
Previous frame center vs current frame center crossing detection.
"""
from __future__ import annotations

import logging
from typing import Dict, Tuple

from config import settings
from tracker import TrackedObject

logger = logging.getLogger(__name__)


class LineCrossCounter:
    """
    Counts IN / OUT crossings of a virtual horizontal line.

    The line is drawn at `line_y` pixels from the top of the frame.
    Objects moving top→bottom = IN (entering)
    Objects moving bottom→top = OUT (leaving)
    """

    def __init__(self):
        self.entries: int = 0
        self.exits: int = 0
        self._prev_cy: Dict[int, float] = {}   # track_id → previous cy
        self._line_y: float = 0.0              # set each frame based on frame height

    def reset(self):
        self.entries = 0
        self.exits = 0
        self._prev_cy = {}

    def set_line(self, frame_height: int):
        """Compute line position from frame height."""
        self._line_y = frame_height * settings.CROSSING_LINE_POSITION

    @property
    def line_y(self) -> float:
        return self._line_y

    def update(self, tracks: list[TrackedObject]) -> Tuple[int, int]:
        """
        Compare current cy against previous cy.
        Return (new_entries, new_exits) for this frame.
        """
        new_entries = 0
        new_exits = 0
        current_ids = set()

        for obj in tracks:
            tid = obj.track_id
            cy = obj.cy
            current_ids.add(tid)

            if tid in self._prev_cy:
                prev = self._prev_cy[tid]
                # Crossed downward (top→bottom)
                if prev < self._line_y <= cy:
                    self.entries += 1
                    new_entries += 1
                    logger.debug("IN  crossing: %s #%d", obj.label, tid)
                # Crossed upward (bottom→top)
                elif prev > self._line_y >= cy:
                    self.exits += 1
                    new_exits += 1
                    logger.debug("OUT crossing: %s #%d", obj.label, tid)

            self._prev_cy[tid] = cy

        # Purge IDs no longer tracked
        gone = set(self._prev_cy.keys()) - current_ids
        for tid in gone:
            del self._prev_cy[tid]

        return new_entries, new_exits


# Singleton
counter = LineCrossCounter()
