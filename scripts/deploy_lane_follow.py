"""Deploy black-tape corridor lane follow v4 on the Pi.

Based on the best earlier run, plus:
- stronger tape detection (adaptive dark threshold + peak prominence)
- less zig-zag (higher smooth, lower gains on straights)
- lost mid-corner: hard commit turn briefly, then REVERSE + STOP (no wall creep)
"""
from __future__ import annotations

import argparse
import base64
import sys
import time

import paramiko

HOST = "10.115.2.234"
USER = "pi"
PASSWORD = "pi123"
KEY = r"C:\Users\user\.ssh\id_ed25519"

LANE_SCRIPT = r'''#!/usr/bin/env python3
"""Black dual-tape corridor follow v4 — strong detect, calm steer, no wall-hug."""
from time import sleep, time

import cv2
import numpy as np
from gpiozero import AngularServo, DigitalOutputDevice, PWMOutputDevice
from picamera2 import Picamera2

PWMA = PWMOutputDevice(12, frequency=1000)
AIN1 = DigitalOutputDevice(5)
AIN2 = DigitalOutputDevice(6)
STBY = DigitalOutputDevice(13)
servo = AngularServo(
    18, min_angle=-40, max_angle=40, min_pulse_width=0.001, max_pulse_width=0.002
)

MAX_SECONDS = 60
BASE_SPEED = 0.55
CORNER_SPEED = 0.42
STEER_TRIM = 6.0
KP = 28.0              # calmer than before (less zig-zag)
KH = 30.0              # still lead corners
SMOOTH = 0.55          # high = less left/right creep
MAX_STEER = 40.0
MEM_STEER = 38.0
MEM_FRAMES = 18
MIN_PEAK = 6
BANDS = [(0.82, 0.95), (0.70, 0.82), (0.58, 0.70), (0.48, 0.58)]
BAND_W = [0.45, 0.30, 0.15, 0.10]


def stop():
    PWMA.value = 0
    AIN1.off()
    AIN2.off()


def forward(speed):
    AIN1.on()
    AIN2.off()
    PWMA.value = float(max(0.0, min(1.0, speed)))


def reverse(speed=0.55):
    AIN1.off()
    AIN2.on()
    PWMA.value = float(max(0.0, min(1.0, speed)))


def cleanup():
    stop()
    STBY.off()
    try:
        servo.angle = STEER_TRIM
        sleep(0.2)
        servo.close()
    except Exception:
        pass
    PWMA.close()
    AIN1.close()
    AIN2.close()
    STBY.close()


def make_black_mask(bgr):
    """Adaptive dark mask — stronger than fixed gray threshold on terrazzo."""
    h, w = bgr.shape[:2]
    # work in lower 55% only (lane area)
    y0 = int(h * 0.45)
    roi = bgr[y0:, :]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    # adaptive: black tape is locally darker than floor speckles
    adapt = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 8
    )
    # also keep globally dark pixels (helps solid tape)
    _, dark = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mask = cv2.bitwise_or(adapt, dark)
    # clean
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    full = np.zeros((h, w), dtype=np.uint8)
    full[y0:, :] = mask
    return full


def band_peaks(mask_band, w):
    col = np.sum(mask_band > 0, axis=0).astype(np.float32)
    if col.max() < 1:
        return None, None
    col = np.convolve(col, np.ones(9, np.float32) / 9, mode="same")
    mid = w // 2
    # require peak to beat median (prominence) so speckles don't win
    med = float(np.median(col)) + 3.0
    lx = rx = None
    left = col[:mid].copy()
    right = col[mid:].copy()
    if left.max() >= max(MIN_PEAK, med * 0.35):
        lx = int(np.argmax(left))
    if right.max() >= max(MIN_PEAK, med * 0.35):
        rx = mid + int(np.argmax(right))
    if lx is not None and rx is not None and (rx - lx) < 0.2 * w:
        # same blob — keep stronger
        if col[lx] >= col[rx]:
            rx = None
        else:
            lx = None
    return lx, rx


class Tracker:
    def __init__(self, w):
        self.w = w
        self.width = 0.65 * w

    def update(self, mask):
        h, w = mask.shape[:2]
        centers = []
        both = 0
        anyc = 0
        for i, (f0, f1) in enumerate(BANDS):
            band = mask[int(h * f0):int(h * f1), :]
            lx, rx = band_peaks(band, w)
            if lx is not None and rx is not None:
                centers.append(0.5 * (lx + rx))
                self.width = 0.85 * self.width + 0.15 * (rx - lx)
                both += 1
                anyc += 1
            elif lx is not None:
                centers.append(lx + 0.5 * self.width)
                anyc += 1
            elif rx is not None:
                centers.append(rx - 0.5 * self.width)
                anyc += 1
            else:
                centers.append(None)
        return centers, both, anyc


def compute_steer(centers, w):
    num = den = 0.0
    for c, wt in zip(centers, BAND_W):
        if c is not None:
            num += wt * (c - w / 2) / (w / 2)
            den += wt
    if den == 0:
        return None, 0.0, 0.0
    lateral = num / den
    near = next((c for c in centers if c is not None), None)
    far = next((c for c in reversed(centers) if c is not None), None)
    heading = 0.0
    if near is not None and far is not None and far is not near:
        heading = (far - near) / (w / 2)
    steer = KP * lateral + KH * heading + STEER_TRIM
    return steer, lateral, heading


print("Starting camera...")
cam = Picamera2()
cam.configure(
    cam.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
)
cam.start()
sleep(1.0)

rgb = cam.capture_array()
H, W = rgb.shape[:2]
tr = Tracker(W)
bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
mask = make_black_mask(bgr)
cv2.imwrite("/home/pi/lane_mask.jpg", mask)
c0, b0, a0 = tr.update(mask)
print(f"DEBUG both={b0} any={a0} width={tr.width:.0f} centers={[None if c is None else int(c) for c in c0]}")

STBY.on()
servo.angle = STEER_TRIM
print(f"Lane follow v4 max {MAX_SECONDS}s")

t0 = time()
steer_state = STEER_TRIM
last_good = STEER_TRIM
blind = 0
try:
    while time() - t0 < MAX_SECONDS:
        rgb = cam.capture_array()
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        mask = make_black_mask(bgr)
        centers, both, anyc = tr.update(mask)
        result = compute_steer(centers, W)

        if result[0] is None or anyc == 0:
            blind += 1
            turning = abs(last_good - STEER_TRIM) >= 10.0
            if turning and blind <= MEM_FRAMES:
                # hard corner commit — motor slow, wheels locked in turn
                sign = 1.0 if last_good >= STEER_TRIM else -1.0
                mem = sign * MEM_STEER
                servo.angle = mem
                forward(CORNER_SPEED)
                print(f"CORNER steer={mem:+.0f} blind={blind}", flush=True)
                sleep(0.08)
                continue

            # after that: reverse off wall, then FULL STOP (no creep)
            if blind == MEM_FRAMES + 1:
                print("REVERSE off obstacle", flush=True)
                servo.angle = STEER_TRIM
                reverse(0.55)
                sleep(0.5)
            stop()
            print("STOPPED — waiting for lines", flush=True)
            sleep(0.2)
            # if still blind a long time, abort motors stay off
            continue

        blind = 0
        steer_t, lat, head = result
        # only trust single-line weakly
        if both == 0 and anyc <= 1:
            steer_t = 0.5 * steer_t + 0.5 * last_good
        steer_t = max(-MAX_STEER, min(MAX_STEER, steer_t))
        steer_state = SMOOTH * steer_state + (1.0 - SMOOTH) * steer_t
        steer = max(-MAX_STEER, min(MAX_STEER, steer_state))
        last_good = steer

        if abs(steer) > 18:
            speed = CORNER_SPEED
        else:
            speed = BASE_SPEED

        # need at least some detection quality
        if both == 0 and anyc < 2:
            speed = CORNER_SPEED

        servo.angle = steer
        forward(speed)
        print(
            f"lat={lat:+.2f} head={head:+.2f} steer={steer:+.0f} "
            f"both={both} any={anyc} v={speed:.2f}",
            flush=True,
        )
        sleep(0.08)
finally:
    print("Stopping...")
    cleanup()
    try:
        cam.stop()
    except Exception:
        pass
    print("Done")
'''


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=15)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=15)
    return client


def run(client: paramiko.SSHClient, cmd: str, timeout: float = 200) -> int:
    print(f"$ {cmd[:100]}...")
    _stdin, stdout, stderr = client.exec_command(cmd, get_pty=True)
    deadline = time.time() + timeout
    while time.time() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
            sys.stdout.flush()
        time.sleep(0.12)
    sys.stdout.write(stdout.read().decode(errors="ignore"))
    err = stderr.read().decode(errors="ignore")
    if err:
        sys.stdout.write(err)
    code = stdout.channel.recv_exit_status()
    print(f"EXIT {code}")
    return code


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()

    client = connect()
    b64 = base64.b64encode(LANE_SCRIPT.encode()).decode()
    setup = f"echo {b64} | base64 -d > ~/lane_follow_test.py && echo SCRIPT_READY"
    rc = run(client, setup, timeout=60)
    if rc != 0:
        client.close()
        sys.exit(rc)

    if args.run:
        print("Starting lane follow v4")
        rc = run(client, "python3 ~/lane_follow_test.py", timeout=110)

    client.close()
    sys.exit(rc)


if __name__ == "__main__":
    main()
