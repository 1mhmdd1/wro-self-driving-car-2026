"""Wheel encoder: distance, speed, stall detection."""
from __future__ import annotations

import math
import threading
import time

from robot import pins


class Encoder:
    def __init__(
        self,
        pulses_per_rev: float = pins.PULSES_PER_REV,
        wheel_diameter_mm: float = pins.WHEEL_DIAMETER_MM,
        invert_sign: bool = False,
    ) -> None:
        from gpiozero import DigitalInputDevice

        self.pulses_per_rev = float(pulses_per_rev)
        self.circumference_mm = math.pi * float(wheel_diameter_mm)
        self._sign = -1 if invert_sign else 1
        self.enc_a = DigitalInputDevice(pins.ENC_A, pull_up=False)
        self.enc_b = DigitalInputDevice(pins.ENC_B, pull_up=False)
        self._count = 0
        self._last_pulse_at = time.monotonic()
        self._lock = threading.Lock()
        self.enc_a.when_activated = self._on_a_rise

    def _on_a_rise(self) -> None:
        with self._lock:
            step = 1 if self.enc_b.value == 0 else -1
            self._count += self._sign * step
            self._last_pulse_at = time.monotonic()

    def reset(self) -> None:
        with self._lock:
            self._count = 0
            self._last_pulse_at = time.monotonic()

    def pulses(self) -> int:
        with self._lock:
            return self._count

    def distance_mm(self) -> float:
        return (self.pulses() / self.pulses_per_rev) * self.circumference_mm

    def stalled(self, timeout_s: float = 0.45) -> bool:
        with self._lock:
            return (time.monotonic() - self._last_pulse_at) > timeout_s

    def close(self) -> None:
        self.enc_a.close()
        self.enc_b.close()
