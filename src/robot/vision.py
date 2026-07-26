"""Camera perception: red/green WRO pillars (+ optional black-tape helpers)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

FRAME_SIZE = (320, 240)


@dataclass
class Pillar:
    color: str = "none"  # red | green | none
    center_x: float = 0.0
    bottom_y: float = 0.0
    area: float = 0.0
    strength: float = 0.0
    box: tuple[int, int, int, int] | None = None

    @property
    def direction(self) -> float:
        # +steer = right, -steer = left (WRO: RED -> PASS RIGHT, GREEN -> PASS LEFT)
        if self.color == "red":
            return 1.0
        if self.color == "green":
            return -1.0
        return 0.0


def _largest_pillar(mask: np.ndarray, color: str, frame_area: float) -> Pillar:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = Pillar()
    best_score = 0.0
    h, w = mask.shape[:2]
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < 85:  # lowered from 160 for taller camera perspective
            continue
        x, y, box_w, box_h = cv2.boundingRect(contour)
        if box_h < 10 or box_h / max(1, box_w) < 0.85 or box_h > 0.75 * h or box_w > 0.50 * w:
            continue
        bottom = (y + box_h) / h
        if bottom < 0.18:  # lowered from 0.38 so taller mast detects pillars early
            continue
        score = area * (0.6 + bottom)
        if score > best_score:
            moments = cv2.moments(contour)
            center_x = moments["m10"] / moments["m00"] if moments["m00"] else x + box_w / 2
            area_fraction = area / frame_area
            proximity = float(
                np.clip((area_fraction - 0.001) / 0.035 + max(0.0, bottom - 0.18) * 1.1, 0.0, 1.0)
            )
            best = Pillar(
                color=color,
                center_x=float(center_x / w),
                bottom_y=float(bottom),
                area=area,
                strength=proximity,
                box=(x, y, box_w, box_h),
            )
            best_score = score
    return best


def detect_pillar(bgr: np.ndarray) -> Pillar:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    red = cv2.bitwise_or(
        cv2.inRange(hsv, np.array((0, 85, 50)), np.array((15, 255, 255))),
        cv2.inRange(hsv, np.array((160, 85, 50)), np.array((180, 255, 255))),
    )
    green = cv2.inRange(hsv, np.array((32, 40, 15)), np.array((98, 255, 255)))
    k_open = np.ones((3, 3), np.uint8)
    k_close = np.ones((7, 7), np.uint8)
    red = cv2.morphologyEx(cv2.morphologyEx(red, cv2.MORPH_OPEN, k_open), cv2.MORPH_CLOSE, k_close)
    green = cv2.morphologyEx(
        cv2.morphologyEx(green, cv2.MORPH_OPEN, k_open), cv2.MORPH_CLOSE, k_close
    )
    area = float(bgr.shape[0] * bgr.shape[1])
    r = _largest_pillar(red, "red", area)
    g = _largest_pillar(green, "green", area)
    if r.color == "none":
        return g
    if g.color == "none":
        return r
    rs = r.area * (0.6 + r.bottom_y)
    gs = g.area * (0.6 + g.bottom_y)
    return r if rs >= gs else g


def pillar_steer_bias(pillar: Pillar) -> float:
    """Steer offset in degrees: RED -> PASS RIGHT (+), GREEN -> PASS LEFT (-)."""
    if pillar.color == "none":
        return 0.0
    return pillar.direction * (18.0 + 20.0 * pillar.strength)


def start_camera():
    from picamera2 import Picamera2
    import time

    camera = Picamera2()
    camera.configure(
        camera.create_preview_configuration(main={"size": FRAME_SIZE, "format": "RGB888"})
    )
    camera.start()
    time.sleep(1.0)
    return camera


def save_debug(bgr: np.ndarray, pillar: Pillar, text: str) -> None:
    view = bgr.copy()
    h, w = view.shape[:2]
    cv2.line(view, (w // 2, 0), (w // 2, h), (255, 255, 0), 1)
    if pillar.box is not None:
        x, y, bw, bh = pillar.box
        color = (0, 0, 255) if pillar.color == "red" else (0, 255, 0)
        cv2.rectangle(view, (x, y), (x + bw, y + bh), color, 2)
        cv2.putText(
            view,
            f"{pillar.color} s={pillar.strength:.2f}",
            (x, max(15, y - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
        )
    cv2.putText(view, text[:52], (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    cv2.imwrite("/home/pi/obstacle_debug.jpg", view)
