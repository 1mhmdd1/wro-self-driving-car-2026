#!/usr/bin/env python3
"""Servo test via gpiozero PWMOutputDevice @ 50Hz (explicit pulse widths)."""
from __future__ import annotations

from time import sleep

from gpiozero import PWMOutputDevice

# BCM 18 = physical pin 12
PIN = 18
pwm = PWMOutputDevice(PIN, frequency=50, initial_value=0)


def set_angle(angle: float) -> None:
    # -40..+40 -> 1.0..2.0 ms; period 20 ms
    pulse_ms = 1.5 + (angle / 40.0) * 0.5
    pulse_ms = max(1.0, min(2.0, pulse_ms))
    duty = pulse_ms / 20.0
    pwm.value = duty
    print(f"angle={angle:+.0f} pulse={pulse_ms:.2f}ms duty={duty:.3f}", flush=True)


print(f"PWM SERVO TEST GPIO{PIN} (physical pin 12)", flush=True)
print("Put finger on servo body — feel buzz? Watch wheels.", flush=True)
try:
    for angle in (0, -40, 40, -40, 40, -20, 20, 0):
        set_angle(angle)
        sleep(1.3)
    pwm.value = 0
finally:
    pwm.close()
print("DONE", flush=True)
