#!/usr/bin/env python3
"""Servo diagnostic — wide pulse sweep on GPIO18 (physical pin 12)."""
from __future__ import annotations

from time import sleep

from gpiozero import AngularServo, PWMOutputDevice

PIN = 18

print(f"=== SERVO DIAG GPIO{PIN} (Pi physical pin 12) ===", flush=True)
print("Watch servo horn AND front wheels. Feel if servo body moves.", flush=True)

# Test 1: raw PWM sweep (500–2500 us) for high-torque servos
print("\n--- TEST 1: raw PWM pulses (ms) ---", flush=True)
pwm = PWMOutputDevice(PIN, frequency=50, initial_value=0)
try:
    for pulse_ms in (1.5, 1.0, 2.0, 0.7, 2.3, 1.5, 1.2, 1.8):
        duty = pulse_ms / 20.0
        pwm.value = duty
        print(f"  pulse={pulse_ms:.2f} ms  duty={duty:.3f}", flush=True)
        sleep(2.0)
    pwm.value = 0
finally:
    pwm.close()
    sleep(0.3)

# Test 2: AngularServo with extended pulse range
print("\n--- TEST 2: AngularServo extended range ---", flush=True)
servo = AngularServo(
    PIN,
    min_angle=-90,
    max_angle=90,
    min_pulse_width=0.0005,
    max_pulse_width=0.0025,
)
try:
    for angle in (0, -60, 60, -60, 60, 0):
        print(f"  angle={angle:+d}", flush=True)
        servo.angle = angle
        sleep(2.0)
finally:
    servo.close()

print("\nDONE — did ANYTHING move?", flush=True)
