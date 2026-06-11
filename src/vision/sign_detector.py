"""Red/green traffic sign pillars — WRO Obstacle Challenge."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple

import cv2
import numpy as np


class SignSide(Enum):
    NONE = 0
    KEEP_RIGHT = 1  # red pillar
    KEEP_LEFT = 2   # green pillar


@dataclass
class SignResult:
    side: SignSide
    offset: float  # extra steer bias -1..1


def _largest_blob_center(
    mask: np.ndarray, min_area: float = 400.0
) -> Optional[Tuple[float, float]]:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    best_area = min_area
    for c in contours:
        area = cv2.contourArea(c)
        if area > best_area:
            best_area = area
            m = cv2.moments(c)
            if m["m00"]:
                best = (m["m10"] / m["m00"], m["m01"] / m["m00"])
    return best


def detect_sign(
    frame: np.ndarray,
    red_low: Tuple[int, int, int],
    red_high: Tuple[int, int, int],
    green_low: Tuple[int, int, int],
    green_high: Tuple[int, int, int],
) -> SignResult:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    red_mask = cv2.inRange(hsv, np.array(red_low), np.array(red_high))
    green_mask = cv2.inRange(hsv, np.array(green_low), np.array(green_high))

    red_c = _largest_blob_center(red_mask)
    green_c = _largest_blob_center(green_mask)

    h, w = frame.shape[:2]
    if red_c and (not green_c or red_c[1] < green_c[1]):
        # Red sign: keep pillar on right → steer slightly right when sign ahead
        bias = (red_c[0] - w * 0.6) / (w * 0.4)
        return SignResult(SignSide.KEEP_RIGHT, max(-1.0, min(1.0, bias)))
    if green_c:
        bias = (w * 0.4 - green_c[0]) / (w * 0.4)
        return SignResult(SignSide.KEEP_LEFT, max(-1.0, min(1.0, bias)))
    return SignResult(SignSide.NONE, 0.0)
