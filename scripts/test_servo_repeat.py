#!/usr/bin/env python3
"""Repeat old servo signals many times — reliability test (GPIO18)."""
from __future__ import annotations

from time import sleep

from gpiozero import AngularServo

# Same settings as test_servo_only.py (original narrow pulses)
servo = AngularServo(
    18, min_angle=-40, max_angle=40, min_pulse_width=0.001, max_pulse_width=0.002
)

RUNS = 8
ANGLES = (0, -40, 40, -40, 40, 0)

print(f"OLD SIGNALS x{RUNS} runs — GPIO18, 1.0-2.0 ms, angles {ANGLES}", flush=True)
print("Watch horn every run. Wiggle wires if it skips.", flush=True)

try:
    for run in range(1, RUNS + 1):
        print(f"\n=== RUN {run}/{RUNS} ===", flush=True)
        for angle in ANGLES:
            print(f"  run {run}: servo -> {angle:+d}", flush=True)
            servo.angle = angle
            sleep(0.9)
        sleep(0.4)
finally:
    servo.angle = 0
    sleep(0.2)
    servo.close()

print("\nDONE — note any run where it did NOT move.", flush=True)
