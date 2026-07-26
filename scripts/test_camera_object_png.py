#!/usr/bin/env python3
"""Camera object test — detect red/green pillars, save PNG for viewing."""
from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np
from picamera2 import Picamera2

OUT_DIR = Path("/home/pi")
# IMX219: use a large still size so Desktop PNGs are easy to inspect.
# Real-time driving can stay smaller (e.g. 640x480) for speed.
FRAME_SIZE = (1640, 1232)
WARMUP_S = 1.5
CAPTURES = 2
PAUSE_S = 0.5


def detect_objects(bgr: np.ndarray) -> list[dict]:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    red = cv2.bitwise_or(
        cv2.inRange(hsv, (0, 100, 60), (12, 255, 255)),
        cv2.inRange(hsv, (168, 100, 60), (180, 255, 255)),
    )
    green = cv2.inRange(hsv, (30, 40, 20), (95, 255, 255))

    kernel = np.ones((5, 5), np.uint8)
    red = cv2.morphologyEx(red, cv2.MORPH_OPEN, kernel)
    red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, kernel)
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, kernel)
    green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, kernel)

    found: list[dict] = []
    h, w = bgr.shape[:2]
    min_area = max(800.0, 0.0015 * h * w)
    for color, mask in (("red", red), ("green", green)):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = float(cv2.contourArea(contour))
            if area < min_area:
                continue
            x, y, bw, bh = cv2.boundingRect(contour)
            if bh < max(24, h // 40) or bw < max(12, w // 80):
                continue
            found.append(
                {
                    "color": color,
                    "box": (x, y, bw, bh),
                    "area": area,
                    "cx": (x + bw / 2) / w,
                    "cy": (y + bh / 2) / h,
                }
            )
    found.sort(key=lambda o: o["area"], reverse=True)
    return found[:6]


def annotate(bgr: np.ndarray, objects: list[dict]) -> np.ndarray:
    view = bgr.copy()
    h, w = view.shape[:2]
    thickness = max(2, w // 400)
    font_scale = max(0.7, w / 900)
    cv2.line(view, (w // 2, 0), (w // 2, h), (255, 255, 0), thickness)
    for obj in objects:
        x, y, bw, bh = obj["box"]
        color = (0, 0, 255) if obj["color"] == "red" else (0, 255, 0)
        cv2.rectangle(view, (x, y), (x + bw, y + bh), color, thickness)
        cv2.putText(
            view,
            f"{obj['color']} a={obj['area']:.0f}",
            (x, max(28, y - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            color,
            thickness,
        )
    label = f"{w}x{h}  objects={len(objects)}"
    if objects:
        top = objects[0]
        label += f"  top={top['color']} cx={top['cx']:.2f}"
    cv2.putText(
        view, label, (12, 36), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 255, 255), thickness
    )
    return view


def main() -> None:
    print("Camera object test starting...", flush=True)
    cam = Picamera2()
    cam.configure(
        cam.create_still_configuration(main={"size": FRAME_SIZE, "format": "RGB888"})
    )
    cam.start()
    time.sleep(WARMUP_S)

    saved: list[str] = []
    try:
        for i in range(1, CAPTURES + 1):
            # On this Pi, RGB888 buffer is OpenCV BGR byte order.
            frame = cam.capture_array()
            objects = detect_objects(frame)
            view = annotate(frame, objects)

            raw_path = OUT_DIR / f"camera_object_raw_{i}.png"
            det_path = OUT_DIR / f"camera_object_detect_{i}.png"
            cv2.imwrite(str(raw_path), frame)
            cv2.imwrite(str(det_path), view)
            saved.extend([str(raw_path), str(det_path)])

            print(f"\n=== capture {i}/{CAPTURES} ===", flush=True)
            if not objects:
                print("  no red/green objects found", flush=True)
            for obj in objects:
                print(
                    f"  {obj['color']}: area={obj['area']:.0f} "
                    f"cx={obj['cx']:.2f} cy={obj['cy']:.2f} box={obj['box']}",
                    flush=True,
                )
            print(f"  saved {det_path}", flush=True)
            time.sleep(PAUSE_S)
    finally:
        cam.stop()
        cam.close()

    # Also write a convenient latest copy
    latest = OUT_DIR / "camera_object_detect.png"
    if saved:
        import shutil

        shutil.copyfile(OUT_DIR / "camera_object_detect_1.png", latest)
        print(f"\nLATEST: {latest}", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
