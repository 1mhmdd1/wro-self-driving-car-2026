"""Lane center detection from white track surface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np


@dataclass
class LaneResult:
    lateral_error: float  # -1..1, negative = line left of center
    confidence: float


def _roi_trapezoid(h: int, w: int) -> np.ndarray:
    mask = np.zeros((h, w), dtype=np.uint8)
    pts = np.array(
        [
            [int(w * 0.1), h],
            [int(w * 0.9), h],
            [int(w * 0.55), int(h * 0.45)],
            [int(w * 0.45), int(h * 0.45)],
        ],
        np.int32,
    )
    cv2.fillConvexPoly(mask, pts, 255)
    return mask


def detect_lane(
    frame: np.ndarray,
    white_low: Tuple[int, int, int],
    white_high: Tuple[int, int, int],
) -> LaneResult:
    h, w = frame.shape[:2]
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(white_low), np.array(white_high))
    mask = cv2.bitwise_and(mask, mask, mask=_roi_trapezoid(h, w))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    moments = cv2.moments(mask)
    if moments["m00"] < 500:
        return LaneResult(lateral_error=0.0, confidence=0.0)

    cx = moments["m10"] / moments["m00"]
    error = (cx - w / 2) / (w / 2)
    confidence = min(1.0, moments["m00"] / (h * w * 0.15))
    return LaneResult(lateral_error=float(error), confidence=float(confidence))
