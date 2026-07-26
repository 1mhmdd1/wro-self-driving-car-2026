#!/usr/bin/env python3
"""Black-tape track following with red/green WRO pillar avoidance.

Run on the Raspberry Pi. Red pillars are passed on the right; green pillars
are passed on the left. Use --camera-only before allowing the car to move.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass

import cv2
import numpy as np
from picamera2 import Picamera2


# Verified Pi-only breadboard GPIO (BCM numbering).
PWMA_PIN = 12
AIN1_PIN = 5
AIN2_PIN = 6
STBY_PIN = 13
SERVO_PIN = 18
START_BUTTON_PIN = 17

FRAME_SIZE = (320, 240)
STEER_TRIM = 6.0
MAX_STEER = 38.0
BASE_SPEED = 0.55
CAUTIOUS_SPEED = 0.50
KP = 28.0
KH = 30.0
STEER_SMOOTHING = 0.55
LOST_MEMORY_FRAMES = 12

BANDS = ((0.82, 0.95), (0.70, 0.82), (0.58, 0.70), (0.48, 0.58))
BAND_WEIGHTS = (0.45, 0.30, 0.15, 0.10)
MIN_PEAK = 6


@dataclass
class Pillar:
    color: str = "none"
    center_x: float = 0.0
    bottom_y: float = 0.0
    area: float = 0.0
    strength: float = 0.0
    box: tuple[int, int, int, int] | None = None

    @property
    def direction(self) -> float:
        # Positive steering is right, negative steering is left.
        return 1.0 if self.color == "red" else -1.0 if self.color == "green" else 0.0


class Drive:
    def __init__(self) -> None:
        from gpiozero import AngularServo, DigitalOutputDevice, PWMOutputDevice

        self.pwm = PWMOutputDevice(PWMA_PIN, frequency=1000, initial_value=0)
        self.ain1 = DigitalOutputDevice(AIN1_PIN, initial_value=False)
        self.ain2 = DigitalOutputDevice(AIN2_PIN, initial_value=False)
        self.stby = DigitalOutputDevice(STBY_PIN, initial_value=False)
        self.servo = AngularServo(
            SERVO_PIN,
            min_angle=-40,
            max_angle=40,
            min_pulse_width=0.001,
            max_pulse_width=0.002,
            initial_angle=STEER_TRIM,
        )

    def enable(self) -> None:
        self.stby.on()

    def forward(self, speed: float) -> None:
        self.ain1.on()
        self.ain2.off()
        self.pwm.value = max(0.0, min(1.0, float(speed)))

    def stop(self) -> None:
        self.pwm.value = 0
        self.ain1.off()
        self.ain2.off()

    def steer(self, angle: float) -> None:
        self.servo.angle = max(-MAX_STEER, min(MAX_STEER, float(angle)))

    def detach_steering(self) -> None:
        """Stop servo pulses while parked to prevent software-PWM twitching."""
        self.servo.detach()

    def close(self) -> None:
        self.stop()
        self.stby.off()
        try:
            self.steer(STEER_TRIM)
            time.sleep(0.2)
        finally:
            self.servo.close()
            self.pwm.close()
            self.ain1.close()
            self.ain2.close()
            self.stby.close()


def make_black_mask(bgr: np.ndarray) -> np.ndarray:
    """Detect black boundary tape in the lower part of the image."""
    h, w = bgr.shape[:2]
    y0 = int(h * 0.45)
    gray = cv2.cvtColor(bgr[y0:, :], cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    adaptive = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 8
    )
    _, dark = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    mask = cv2.bitwise_or(adaptive, dark)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    full = np.zeros((h, w), dtype=np.uint8)
    full[y0:, :] = mask
    return full


def _band_peaks(mask_band: np.ndarray, width: int) -> tuple[int | None, int | None]:
    columns = np.sum(mask_band > 0, axis=0).astype(np.float32)
    if columns.max() < 1:
        return None, None
    columns = np.convolve(columns, np.ones(9, np.float32) / 9, mode="same")
    middle = width // 2
    minimum = max(MIN_PEAK, (float(np.median(columns)) + 3.0) * 0.35)
    left = int(np.argmax(columns[:middle])) if columns[:middle].max() >= minimum else None
    right = (
        middle + int(np.argmax(columns[middle:]))
        if columns[middle:].max() >= minimum
        else None
    )
    if left is not None and right is not None and right - left < 0.2 * width:
        if columns[left] >= columns[right]:
            right = None
        else:
            left = None
    return left, right


class LaneTracker:
    def __init__(self, width: int) -> None:
        self.width = width
        self.lane_width = 0.65 * width

    def update(self, mask: np.ndarray) -> tuple[list[float | None], int, int]:
        h, w = mask.shape[:2]
        centers: list[float | None] = []
        both = 0
        visible = 0
        for y0, y1 in BANDS:
            left, right = _band_peaks(mask[int(h * y0) : int(h * y1), :], w)
            if left is not None and right is not None:
                centers.append(0.5 * (left + right))
                self.lane_width = 0.85 * self.lane_width + 0.15 * (right - left)
                both += 1
                visible += 1
            elif left is not None:
                centers.append(left + 0.5 * self.lane_width)
                visible += 1
            elif right is not None:
                centers.append(right - 0.5 * self.lane_width)
                visible += 1
            else:
                centers.append(None)
        return centers, both, visible


def lane_steering(centers: list[float | None], width: int) -> tuple[float | None, float, float]:
    numerator = 0.0
    denominator = 0.0
    for center, weight in zip(centers, BAND_WEIGHTS):
        if center is not None:
            numerator += weight * (center - width / 2) / (width / 2)
            denominator += weight
    if denominator == 0:
        return None, 0.0, 0.0

    lateral = numerator / denominator
    near = next((center for center in centers if center is not None), None)
    far = next((center for center in reversed(centers) if center is not None), None)
    heading = 0.0
    if near is not None and far is not None and near != far:
        heading = (far - near) / (width / 2)
    return KP * lateral + KH * heading + STEER_TRIM, lateral, heading


def _largest_pillar(mask: np.ndarray, color: str, frame_area: float) -> Pillar:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = Pillar()
    best_score = 0.0
    h, w = mask.shape[:2]
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < 220:
            continue
        x, y, box_w, box_h = cv2.boundingRect(contour)
        if (
            box_h < 14
            or box_h / max(1, box_w) < 1.15
            or box_h > 0.50 * h
            or box_w > 0.28 * w
        ):
            continue
        bottom = (y + box_h) / h
        # Ignore colored walls, signs, and scenery above the track surface.
        if bottom < 0.62:
            continue
        score = area * (0.6 + bottom)
        if score > best_score:
            moments = cv2.moments(contour)
            center_x = (
                moments["m10"] / moments["m00"] if moments["m00"] else x + box_w / 2
            )
            area_fraction = area / frame_area
            proximity = np.clip(
                (area_fraction - 0.003) / 0.045 + max(0.0, bottom - 0.45), 0.0, 1.0
            )
            best = Pillar(
                color=color,
                center_x=float(center_x / w),
                bottom_y=float(bottom),
                area=area,
                strength=float(proximity),
                box=(x, y, box_w, box_h),
            )
            best_score = score
    return best


def detect_pillar(bgr: np.ndarray) -> tuple[Pillar, np.ndarray, np.ndarray]:
    """Return the most relevant red or green upright colored object."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    red_low = cv2.inRange(hsv, np.array((0, 110, 70)), np.array((12, 255, 255)))
    red_high = cv2.inRange(hsv, np.array((168, 110, 70)), np.array((180, 255, 255)))
    red_mask = cv2.bitwise_or(red_low, red_high)
    # The track's green pillar is very dark in the current camera exposure.
    green_mask = cv2.inRange(hsv, np.array((30, 50, 15)), np.array((95, 255, 255)))

    kernel_open = np.ones((3, 3), np.uint8)
    kernel_close = np.ones((7, 7), np.uint8)
    red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_OPEN, kernel_open)
    red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_CLOSE, kernel_close)
    green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_OPEN, kernel_open)
    green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_CLOSE, kernel_close)

    frame_area = float(bgr.shape[0] * bgr.shape[1])
    red = _largest_pillar(red_mask, "red", frame_area)
    green = _largest_pillar(green_mask, "green", frame_area)
    if red.color == "none":
        return green, red_mask, green_mask
    if green.color == "none":
        return red, red_mask, green_mask
    red_score = red.area * (0.6 + red.bottom_y)
    green_score = green.area * (0.6 + green.bottom_y)
    return (red if red_score >= green_score else green), red_mask, green_mask


def pillar_steering(pillar: Pillar) -> float:
    if pillar.color == "none":
        return 0.0
    # Start changing course while far away, then increase the offset as it nears.
    return pillar.direction * (10.0 + 20.0 * pillar.strength)


def save_debug(
    bgr: np.ndarray,
    lane_mask: np.ndarray,
    pillar: Pillar,
    steer: float | None,
    mode: str,
) -> None:
    view = bgr.copy()
    h, w = view.shape[:2]
    cv2.line(view, (w // 2, 0), (w // 2, h), (255, 255, 0), 1)
    for y0, y1 in BANDS:
        cv2.line(view, (0, int(h * y0)), (w, int(h * y0)), (180, 180, 180), 1)
        cv2.line(view, (0, int(h * y1)), (w, int(h * y1)), (180, 180, 180), 1)
    if pillar.box is not None:
        x, y, box_w, box_h = pillar.box
        color = (0, 0, 255) if pillar.color == "red" else (0, 255, 0)
        cv2.rectangle(view, (x, y), (x + box_w, y + box_h), color, 2)
        cv2.putText(
            view,
            f"{pillar.color} {pillar.area:.0f} s={pillar.strength:.2f}",
            (x, max(15, y - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
        )
    text = f"{mode} steer={'--' if steer is None else f'{steer:+.0f}'}"
    cv2.putText(view, text, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    cv2.imwrite("/home/pi/obstacle_debug.jpg", view)
    cv2.imwrite("/home/pi/obstacle_lane_mask.jpg", lane_mask)


def start_camera() -> Picamera2:
    camera = Picamera2()
    camera.configure(
        camera.create_preview_configuration(main={"size": FRAME_SIZE, "format": "RGB888"})
    )
    camera.start()
    time.sleep(1.0)
    return camera


def camera_only(camera: Picamera2, seconds: float) -> None:
    print(f"Camera-only color check for {seconds:.0f}s (motor GPIO is not opened)")
    deadline = time.monotonic() + seconds
    next_save = 0.0
    while time.monotonic() < deadline:
        # Picamera2's RGB888 buffer is byte-ordered BGR for OpenCV on this Pi.
        bgr = camera.capture_array()
        lane_mask = make_black_mask(bgr)
        pillar, _, _ = detect_pillar(bgr)
        now = time.monotonic()
        if pillar.color != "none":
            print(
                f"{pillar.color.upper()} x={pillar.center_x:.2f} "
                f"bottom={pillar.bottom_y:.2f} area={pillar.area:.0f} "
                f"strength={pillar.strength:.2f}",
                flush=True,
            )
        if now >= next_save:
            save_debug(bgr, lane_mask, pillar, None, "CAMERA ONLY")
            next_save = now + 0.5
        time.sleep(0.05)


def wait_for_start_button() -> object:
    from gpiozero import Button

    button = Button(START_BUTTON_PIN, pull_up=True, bounce_time=0.08)
    print("READY - place the car, stand clear, then press START", flush=True)
    if button.is_pressed:
        print("Release START button first", flush=True)
        button.wait_for_release()
    button.wait_for_press()
    print("START pressed - moving in 2 seconds", flush=True)
    time.sleep(2.0)
    return button


def test_start_button(seconds: float) -> None:
    """Read GPIO17 without opening motor, servo, or camera devices."""
    from gpiozero import Button

    button = Button(START_BUTTON_PIN, pull_up=True, bounce_time=0.05)
    previous = button.is_pressed
    presses = 0
    print(
        f"BUTTON TEST {seconds:.0f}s - current={'PRESSED' if previous else 'released'}",
        flush=True,
    )
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline:
            current = button.is_pressed
            if current != previous:
                print("PRESSED" if current else "released", flush=True)
                if current:
                    presses += 1
                previous = current
            time.sleep(0.02)
    finally:
        button.close()
    print(f"BUTTON TEST DONE - detected {presses} press(es)", flush=True)


def drive_track(camera: Picamera2, seconds: float, use_button: bool) -> None:
    drive = Drive()
    button = None
    tracker = LaneTracker(FRAME_SIZE[0])
    last_pillar = Pillar()
    pillar_seen_at = -10.0
    steer_state = STEER_TRIM
    last_good = STEER_TRIM
    blind_frames = 0
    next_debug = 0.0

    try:
        drive.stop()
        drive.steer(STEER_TRIM)
        time.sleep(0.35)
        drive.detach_steering()
        if use_button:
            button = wait_for_start_button()
        else:
            print("No-button mode: moving in 3 seconds", flush=True)
            time.sleep(3.0)

        drive.steer(STEER_TRIM)
        drive.enable()
        started = time.monotonic()
        while time.monotonic() - started < seconds:
            bgr = camera.capture_array()
            lane_mask = make_black_mask(bgr)
            centers, both, visible = tracker.update(lane_mask)
            lane_result, lateral, heading = lane_steering(centers, FRAME_SIZE[0])
            pillar, _, _ = detect_pillar(bgr)
            now = time.monotonic()

            if pillar.color != "none":
                last_pillar = pillar
                pillar_seen_at = now
            elif now - pillar_seen_at < 0.65:
                pillar = last_pillar

            if lane_result is None or visible == 0:
                blind_frames += 1
                if pillar.color != "none" and blind_frames <= LOST_MEMORY_FRAMES:
                    target = STEER_TRIM + pillar_steering(pillar)
                    mode = f"COMMIT {pillar.color.upper()}"
                    speed = CAUTIOUS_SPEED
                elif (
                    abs(last_good - STEER_TRIM) >= 10.0
                    and blind_frames <= LOST_MEMORY_FRAMES
                ):
                    target = last_good
                    mode = "CORNER MEMORY"
                    speed = CAUTIOUS_SPEED
                else:
                    drive.stop()
                    mode = "STOP - TRACK LOST"
                    print(mode, flush=True)
                    if now >= next_debug:
                        save_debug(bgr, lane_mask, pillar, None, mode)
                        next_debug = now + 0.5
                    time.sleep(0.10)
                    continue
            else:
                blind_frames = 0
                obstacle_bias = pillar_steering(pillar)
                target = lane_result + obstacle_bias
                if both == 0 and visible <= 1:
                    target = 0.5 * target + 0.5 * last_good
                speed = CAUTIOUS_SPEED if pillar.color != "none" or both == 0 else BASE_SPEED
                mode = (
                    f"PASS {pillar.color.upper()}"
                    if pillar.color != "none"
                    else "LANE"
                )

            target = max(-MAX_STEER, min(MAX_STEER, target))
            steer_state = (
                STEER_SMOOTHING * steer_state + (1.0 - STEER_SMOOTHING) * target
            )
            steer = max(-MAX_STEER, min(MAX_STEER, steer_state))
            last_good = steer
            drive.steer(steer)
            drive.forward(speed)

            print(
                f"{mode} steer={steer:+.0f} v={speed:.2f} "
                f"lane={visible}/{both} lat={lateral:+.2f} head={heading:+.2f} "
                f"pillar={pillar.color} strength={pillar.strength:.2f}",
                flush=True,
            )
            if now >= next_debug:
                save_debug(bgr, lane_mask, pillar, steer, mode)
                next_debug = now + 0.5
            time.sleep(0.06)
    finally:
        print("STOPPING", flush=True)
        drive.close()
        if button is not None:
            button.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera-only", action="store_true")
    parser.add_argument("--button-test", action="store_true")
    parser.add_argument("--no-button", action="store_true")
    parser.add_argument("--seconds", type=float, default=90.0)
    args = parser.parse_args()

    if args.button_test:
        test_start_button(args.seconds)
        return

    camera = start_camera()
    try:
        if args.camera_only:
            camera_only(camera, args.seconds)
        else:
            drive_track(camera, args.seconds, use_button=not args.no_button)
    except KeyboardInterrupt:
        print("Interrupted")
    finally:
        camera.stop()
        camera.close()
        print("Done")


if __name__ == "__main__":
    main()
