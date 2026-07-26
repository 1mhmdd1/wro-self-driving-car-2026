"""WRO Future Engineers V2 — Advanced OpenCV Perception Engine.

Ported and tuned from top public WRO FE repositories (GearGuruz & Team Echo Drift):
  • Preprocessing: Gaussian Blur 5x5 + CLAHE V-channel contrast normalization (8x8 grid, 2.0 clip)
  • Morphological Ellipse Filtering: 3x3 open + 5x5 close matching rounded pillar silhouettes
  • Official WRO 2026 Color Ranges:
      - RED Pillar: Hue wrapping [0..12] U [168..179], Sat [80..255], Val [70..255] -> Pass RIGHT
      - GREEN Pillar: Hue [40..85], Sat [70..255], Val [70..255] -> Pass LEFT
      - MAGENTA Parking Line: Hue [135..170], Sat [80..255], Val [80..255] (#FF00FF)
      - ORANGE Section Line: Hue [5..22], Sat [120..255], Val [110..255] (#FF6600)
      - BLUE Section Line: Hue [95..135], Sat [110..255], Val [80..255] (#0033FF)
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np

PillarColor = Literal["red", "green"]


@dataclass
class PillarDetection:
    color: PillarColor | None
    area: int
    cx: int
    bottom_y: float
    pass_direction: str  # "RIGHT" for red, "LEFT" for green, "NONE" if no pillar


@dataclass
class ParkingDetection:
    detected: bool
    area: int
    cx: int
    cy: int


# HSV Color Ranges (Tuned to Official WRO 2026 Rules)
COLOR_RANGES = {
    "red1": ((0, 80, 70), (12, 255, 255)),
    "red2": ((168, 80, 70), (179, 255, 255)),
    "green": ((40, 70, 70), (85, 255, 255)),
    "magenta": ((135, 80, 80), (170, 255, 255)),
    "orange": ((5, 120, 110), (22, 255, 255)),
    "blue": ((95, 110, 80), (135, 255, 255)),
}


class V2VisionEngine:
    """Advanced OpenCV Perception Engine with Picamera2 Integration."""

    def __init__(self, width: int = 640, height: int = 480) -> None:
        self.w = width
        self.h = height
        self.frame_area = width * height
        self.min_pillar_area = int(0.002 * self.frame_area)    # ~600 px at 640x480
        self.min_magenta_area = int(0.0035 * self.frame_area)  # ~1000 px at 640x480

        # Morphological structuring elements (ellipse kernels for rounded silhouettes)
        self.k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self.k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    def preprocess_hsv(self, frame_bgr: np.ndarray) -> np.ndarray:
        """Apply 5x5 Gaussian Blur and CLAHE contrast normalization on V-channel."""
        blurred = cv2.GaussianBlur(frame_bgr, (5, 5), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        v = self.clahe.apply(v)
        return cv2.merge([h, s, v])

    def clean_mask(self, mask: np.ndarray) -> np.ndarray:
        """Morphological open (3x3) then close (5x5) to remove noise and smooth contours."""
        m = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.k3, iterations=1)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, self.k5, iterations=1)
        return m

    def detect_all_masks(self, frame_bgr: np.ndarray) -> dict[str, np.ndarray]:
        """Compute binary masks for red, green, magenta, orange, blue."""
        hsv = self.preprocess_hsv(frame_bgr)
        r1 = cv2.inRange(hsv, COLOR_RANGES["red1"][0], COLOR_RANGES["red1"][1])
        r2 = cv2.inRange(hsv, COLOR_RANGES["red2"][0], COLOR_RANGES["red2"][1])
        red_mask = self.clean_mask(cv2.bitwise_or(r1, r2))

        masks = {"red": red_mask}
        for name in ("green", "magenta", "orange", "blue"):
            m = cv2.inRange(hsv, COLOR_RANGES[name][0], COLOR_RANGES[name][1])
            masks[name] = self.clean_mask(m)
        return masks

    def detect_pillars(self, frame_bgr: np.ndarray) -> PillarDetection:
        """Detect largest Red or Green pillar and determine pass direction."""
        masks = self.detect_all_masks(frame_bgr)
        red_area = int(cv2.countNonZero(masks["red"]))
        green_area = int(cv2.countNonZero(masks["green"]))

        # Check if either pillar passes min area threshold
        target_color: PillarColor | None = None
        target_mask: np.ndarray | None = None
        target_area = 0

        if red_area >= self.min_pillar_area and red_area >= green_area:
            target_color = "red"
            target_mask = masks["red"]
            target_area = red_area
        elif green_area >= self.min_pillar_area and green_area > red_area:
            target_color = "green"
            target_mask = masks["green"]
            target_area = green_area

        if target_color is None or target_mask is None:
            return PillarDetection(None, 0, self.w // 2, 0.0, "NONE")

        # Find largest contour
        cnts, _ = cv2.findContours(target_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return PillarDetection(None, 0, self.w // 2, 0.0, "NONE")

        c = max(cnts, key=cv2.contourArea)
        M = cv2.moments(c)
        if M["m00"] <= 0:
            return PillarDetection(None, 0, self.w // 2, 0.0, "NONE")

        cx = int(M["m10"] / M["m00"])
        _x, y, _w, h = cv2.boundingRect(c)
        bottom_y = float((y + h) / self.h)

        pass_dir = "RIGHT" if target_color == "red" else "LEFT"
        return PillarDetection(target_color, target_area, cx, bottom_y, pass_dir)

    def detect_magenta_parking(self, frame_bgr: np.ndarray) -> ParkingDetection:
        """Detect Official WRO Magenta (#FF00FF) parking line/box."""
        masks = self.detect_all_masks(frame_bgr)
        m_mask = masks["magenta"]
        m_area = int(cv2.countNonZero(m_mask))

        if m_area < self.min_magenta_area:
            return ParkingDetection(False, m_area, self.w // 2, self.h)

        cnts, _ = cv2.findContours(m_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return ParkingDetection(False, m_area, self.w // 2, self.h)

        c = max(cnts, key=cv2.contourArea)
        M = cv2.moments(c)
        if M["m00"] <= 0:
            return ParkingDetection(False, m_area, self.w // 2, self.h)

        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        return ParkingDetection(True, m_area, cx, cy)
