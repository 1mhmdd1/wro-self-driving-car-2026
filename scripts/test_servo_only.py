#!/usr/bin/env python3
"""Servo-only test — front wheels must visibly sweep."""
from time import sleep

from gpiozero import AngularServo

servo = AngularServo(
    18, min_angle=-40, max_angle=40, min_pulse_width=0.001, max_pulse_width=0.002
)
print("SERVO ONLY — watch FRONT wheels", flush=True)
try:
    for angle in (0, -40, 40, -40, 40, 0):
        print(f"servo -> {angle:+d}", flush=True)
        servo.angle = angle
        sleep(0.9)
finally:
    servo.close()
print("DONE — did the wheels turn?", flush=True)
