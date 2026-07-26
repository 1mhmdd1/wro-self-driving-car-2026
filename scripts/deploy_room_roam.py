"""Deploy room-roam v7 — FORWARD ONLY steering avoidance (no reverse loop)."""
from __future__ import annotations

import argparse
import base64
import sys
import time

import paramiko

HOST = "10.194.109.234"
USER = "pi"
PASSWORD = "pi123"
KEY = r"C:\Users\user\.ssh\id_ed25519"

ROAM_SCRIPT = r'''#!/usr/bin/env python3
"""Room-roam v7 — keep moving forward; STEER around objects. Almost never reverse."""
from __future__ import annotations

from time import sleep, time

import cv2
import numpy as np
from gpiozero import (
    AngularServo,
    DigitalInputDevice,
    DigitalOutputDevice,
    PWMOutputDevice,
)
from picamera2 import Picamera2

PWMA = PWMOutputDevice(12, frequency=1000)
AIN1 = DigitalOutputDevice(5)
AIN2 = DigitalOutputDevice(6)
STBY = DigitalOutputDevice(13)
servo = AngularServo(
    18, min_angle=-40, max_angle=40, min_pulse_width=0.001, max_pulse_width=0.002
)

TRIG = DigitalOutputDevice(23, initial_value=False)
ECHO = DigitalInputDevice(24, pull_up=False)
ENC_A = DigitalInputDevice(16, pull_up=False)

SPEED = 0.50
CREEP = 0.34
MAX_SECONDS = 55
MAX_STEER = 40.0
TRIM = 4.0
US_NEAR = 55.0      # start hard steer-around
US_DANGER = 30.0    # creep + max steer (still FORWARD)
STALL_S = 0.90      # only then allow ONE short reverse
SMOOTH = 0.35

_last_pulse = time()


def _on_pulse() -> None:
    global _last_pulse
    _last_pulse = time()


ENC_A.when_activated = _on_pulse


def stop() -> None:
    PWMA.value = 0
    AIN1.off()
    AIN2.off()


def forward(speed: float) -> None:
    AIN1.on()
    AIN2.off()
    PWMA.value = float(max(0.0, min(1.0, speed)))


def reverse(speed: float = 0.70) -> None:
    AIN1.off()
    AIN2.on()
    PWMA.value = float(max(0.0, min(1.0, speed)))


def steer(angle: float) -> None:
    a = max(-MAX_STEER, min(MAX_STEER, float(angle)))
    servo.angle = a
    return a


def ultrasonic_cm():
    TRIG.off()
    sleep(0.000002)
    TRIG.on()
    sleep(0.00001)
    TRIG.off()
    t0 = time()
    while ECHO.value == 0:
        if time() - t0 > 0.02:
            return None
    start = time()
    while ECHO.value == 1:
        if time() - start > 0.02:
            return None
    return (time() - start) * 17150.0


def vision(frame):
    """Return left/right/center obstacle scores + recommended steer (deg).
    Higher score = more blocked. Steer toward freer (lower) side.
    """
    h, w = frame.shape[:2]
    band = frame[int(h * 0.28) : int(h * 0.92), :]
    gray = cv2.cvtColor(band, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 30, 90)
    a, b = int(w * 0.34), int(w * 0.66)

    def score(e, m):
        dens = 100.0 * float(np.count_nonzero(e)) / float(e.size)
        return dens + max(0.0, (100.0 - float(np.mean(m))) * 0.22)

    L = score(edges[:, :a], blur[:, :a])
    C = score(edges[:, a:b], blur[:, a:b])
    R = score(edges[:, b:], blur[:, b:])
    # busy right => negative steer (left). pull = L - R
    pull = L - R
    cmd = TRIM + float(np.clip(pull * 3.0, -MAX_STEER, MAX_STEER))
    # center blocked => commit hard to freer side
    if C >= 9.0 or float(np.mean(blur[:, a:b])) < 58:
        cmd = TRIM - MAX_STEER if L <= R else TRIM + MAX_STEER
    return cmd, L, R, C


def servo_prove() -> None:
    """Must visibly move wheels so we know steering hardware works."""
    print("STEERING PROVE: watch front wheels", flush=True)
    for ang in (0, -40, 0, 40, 0, -35, 35, TRIM):
        print(f"  servo -> {ang:+.0f}", flush=True)
        steer(ang)
        sleep(0.55)
    print("STEERING PROVE done", flush=True)


def cleanup() -> None:
    stop()
    STBY.off()
    try:
        steer(TRIM)
        sleep(0.2)
        servo.close()
    except Exception:
        pass
    for d in (PWMA, AIN1, AIN2, STBY, TRIG, ECHO, ENC_A):
        try:
            d.close()
        except Exception:
            pass


print("Camera + forward steering roam v7")
cam = Picamera2()
cam.configure(
    cam.create_preview_configuration(main={"size": (320, 240), "format": "RGB888"})
)
cam.start()
sleep(0.8)

STBY.on()
servo_prove()

print(f"Roam v7 {MAX_SECONDS}s — FORWARD + STEER around. Reverse only if jammed.")
t0 = time()
steer_state = TRIM
moving_since = time()
prefer = -1.0  # remember last avoid side
try:
    while time() - t0 < MAX_SECONDS:
        frame = cam.capture_array()
        cmd, L, R, C = vision(frame)
        dist = ultrasonic_cm()
        dist_txt = "--" if dist is None else f"{dist:.0f}"

        driving = PWMA.value > 0.05
        stalled = driving and (time() - _last_pulse) > STALL_S and (time() - moving_since) > 1.0

        # Default: always want to go forward with camera steer
        steer_state = SMOOTH * steer_state + (1.0 - SMOOTH) * cmd
        angle = float(np.clip(steer_state, -MAX_STEER, MAX_STEER))
        speed = SPEED
        mode = "DRIVE"

        # Near object: KEEP MOVING FORWARD but max-steer around it
        if dist is not None and dist < US_NEAR:
            mode = "AVOID"
            speed = CREEP if dist < US_DANGER else 0.40
            # pick freer side from camera; stick to it briefly
            side = -1.0 if L <= R else 1.0
            if abs(L - R) < 1.5:
                side = prefer
            prefer = side
            angle = TRIM + side * MAX_STEER
            steer_state = angle

        # Truly jammed only: one short reverse, then immediately steer-forward again
        if stalled:
            mode = "UNJAM"
            print("JAMMED -> short reverse then steer away FORWARD", flush=True)
            stop()
            side = prefer
            steer(TRIM + side * MAX_STEER)
            sleep(0.35)
            reverse(0.70)
            sleep(0.55)
            stop()
            steer(TRIM + side * MAX_STEER)
            sleep(0.30)
            forward(CREEP)
            sleep(1.0)
            moving_since = time()
            continue

        print(
            f"{mode} steer={angle:+.0f} L={L:.1f} R={R:.1f} C={C:.1f} us={dist_txt} v={speed:.2f}",
            flush=True,
        )

        if not driving:
            moving_since = time()
        steer(angle)
        forward(speed)
        sleep(0.06)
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


def run(client: paramiko.SSHClient, cmd: str, timeout: float = 180) -> int:
    print(f"$ {cmd[:120]}...")
    _stdin, stdout, stderr = client.exec_command(cmd, get_pty=True)
    deadline = time.time() + timeout
    while time.time() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
            sys.stdout.flush()
        time.sleep(0.1)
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
    client.exec_command("pkill -f room_roam_test.py || true")
    time.sleep(0.5)

    b64 = base64.b64encode(ROAM_SCRIPT.encode()).decode()
    rc = run(client, f"echo {b64} | base64 -d > ~/room_roam_test.py && echo SCRIPT_READY", 60)
    if rc != 0:
        client.close()
        sys.exit(rc)

    if args.run:
        print("v7: steering prove sweep, then FORWARD avoid (no reverse loop)")
        rc = run(client, "python3 ~/room_roam_test.py", timeout=130)

    client.close()
    sys.exit(rc)


if __name__ == "__main__":
    main()
