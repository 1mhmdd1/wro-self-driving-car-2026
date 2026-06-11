"""Parallel parking helper — magenta barriers + slot alignment."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ParkingResult:
    active: bool
    throttle: int
    steer: int


def parking_step(frame: np.ndarray) -> ParkingResult:
    """Placeholder: align to magenta (255,0,255) barriers then slow reverse.

    Replace with full state machine once practice field is available.
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # Magenta in HSV spans two ranges
    low1 = np.array([140, 80, 80])
    high1 = np.array([170, 255, 255])
    mask = cv2.inRange(hsv, low1, high1)
    coverage = mask.mean() / 255.0

    if coverage < 0.02:
        return ParkingResult(active=True, throttle=20, steer=0)
    if coverage < 0.08:
        return ParkingResult(active=True, throttle=15, steer=-10)
    return ParkingResult(active=True, throttle=0, steer=0)
