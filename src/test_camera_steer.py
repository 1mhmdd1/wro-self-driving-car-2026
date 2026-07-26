#!/usr/bin/env python3
"""WRO Pi Car — Camera Vision & Steering Servo Diagnostic Test (Robust Multi-Driver).

Tests CSI Camera / USB Camera perception + MG996 Steering Servo in real time.
MOTOR IS KEPT 100% STOPPED (NO FORWARD/REVERSE MOVEMENT).

How to test:
  1. Hold a RED object in front of the camera  -> Wheels steer RIGHT (+38°).
  2. Hold a GREEN object in front of the camera -> Wheels steer LEFT (-38°).
  3. Remove objects -> Wheels return to CENTER (0°).
"""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot.drive import Drive
from v2.v2_vision import V2VisionEngine


class CameraCaptureWrapper:
    """Robust camera wrapper supporting Picamera2 & V4L2 OpenCV fallback."""

    def __init__(self) -> None:
        self.driver_type = "none"
        self.picam2 = None
        self.cap = None

        # 1. Try Picamera2
        try:
            from picamera2 import Picamera2
            print("Attempting Picamera2 initialization...", flush=True)
            self.picam2 = Picamera2()
            cam_cfg = self.picam2.create_video_configuration(main={"size": (640, 480), "format": "RGB888"})
            self.picam2.configure(cam_cfg)
            self.picam2.start()
            time.sleep(1.2)
            self.driver_type = "picamera2"
            print("Picamera2 started successfully!", flush=True)
            return
        except Exception as err:
            print(f"Picamera2 init failed ({err}). Trying V4L2 OpenCV fallback...", flush=True)

        # 2. Fallback to OpenCV V4L2 VideoCapture
        try:
            self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            if self.cap.isOpened():
                self.driver_type = "v4l2"
                print("OpenCV V4L2 Camera started successfully!", flush=True)
                return
        except Exception as err:
            print(f"V4L2 OpenCV init failed ({err}).", flush=True)

        raise RuntimeError("No working camera found! Check CSI ribbon cable connection.")

    def read_bgr(self) -> np.ndarray | None:
        if self.driver_type == "picamera2" and self.picam2 is not None:
            rgb = self.picam2.capture_array("main")
            if rgb is None or rgb.size == 0:
                return None
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

        elif self.driver_type == "v4l2" and self.cap is not None:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                return None
            return frame
        return None

    def close(self) -> None:
        if self.picam2 is not None:
            try:
                self.picam2.stop()
            except Exception:
                pass
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass


def main() -> None:
    parser = argparse.ArgumentParser(description="WRO Camera & Steering Servo Test")
    parser.add_argument("--timeout", type=float, default=60.0, help="Test duration in seconds (default 60)")
    args = parser.parse_args()

    print("\n============================================================", flush=True)
    print("  CAMERA VISION & STEERING SERVO DIAGNOSTIC TEST", flush=True)
    print("============================================================", flush=True)
    print("  MOTOR IS 100% STOPPED (STATIC TEST)", flush=True)
    print("  * RED object in view   -> Servo steers RIGHT (+38.0°)", flush=True)
    print("  * GREEN object in view -> Servo steers LEFT (-38.0°)", flush=True)
    print("  * No object            -> Servo centers to NEUTRAL (0.0°)", flush=True)
    print(f"  Running test for {args.timeout:.0f} seconds... Press Ctrl+C to quit early.", flush=True)
    print("============================================================\n", flush=True)

    drive = Drive(trim_deg=0.0)
    vision = V2VisionEngine(width=640, height=480)
    cam = None

    try:
        drive.enable()
        drive.stop()  # MOTOR STOPPED
        drive.center_steering(0.5)

        cam = CameraCaptureWrapper()
        start_time = time.monotonic()
        last_log = 0.0

        while time.monotonic() - start_time < args.timeout:
            now = time.monotonic()

            # 1. Capture Frame
            frame_bgr = cam.read_bgr()
            if frame_bgr is None or frame_bgr.size == 0:
                time.sleep(0.03)
                continue

            # 2. Perception Engine: Detect Red or Green Pillar
            pillar = vision.detect_pillars(frame_bgr)

            # 3. Compute Steering Angle
            if pillar.color == "red":
                steer_angle = 38.0  # Steer RIGHT
                action_text = "STEER RIGHT (+38.0°)"
            elif pillar.color == "green":
                steer_angle = -38.0  # Steer LEFT
                action_text = "STEER LEFT (-38.0°)"
            else:
                steer_angle = 0.0  # Center neutral
                action_text = "CENTER (0.0°)"

            # 4. Execute Steering Servo Output (Motor stays STOPPED)
            drive.steer(steer_angle)
            drive.stop()

            # 5. Print Live Status
            if now - last_log >= 0.10:
                color_str = pillar.color.upper() if pillar.color else "NONE"
                sys.stdout.write(
                    f"\r\033[K[CAM TEST] Detected: {color_str:5s} | Area: {pillar.area:5d}px | "
                    f"Action: {action_text:22s} | Elapsed: {now - start_time:.1f}s"
                )
                sys.stdout.flush()
                last_log = now

            time.sleep(0.03)

        print("\n\nTest time completed cleanly!", flush=True)

    except KeyboardInterrupt:
        print("\n\nTest stopped by user.", flush=True)
    except Exception as err:
        print(f"\n\nCamera/Servo Test Error: {err}", flush=True)
        traceback.print_exc()
    finally:
        print("\nCleaning up camera & steering servo...", flush=True)
        if cam is not None:
            cam.close()
        drive.center_steering(0.3)
        drive.close()
        print("Done!", flush=True)


if __name__ == "__main__":
    main()
