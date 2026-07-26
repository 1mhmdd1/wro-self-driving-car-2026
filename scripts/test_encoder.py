"""Test the 25GA-370 encoder, speed, distance, direction, and stall detection.

Run on the Raspberry Pi with the driven wheels lifted:
    python3 scripts/test_encoder.py

BCM pins match the current car wiring:
    TB6612: PWMA=12, AIN1=5, AIN2=6, STBY=13
    Encoder: A=16, B=20
"""
from __future__ import annotations

import argparse
import math
import threading
import time
from dataclasses import dataclass

from gpiozero import DigitalInputDevice, DigitalOutputDevice, PWMOutputDevice

# Calibrate these for accurate RPM and distance.
# 220 is an initial estimate for A-channel rising edges per wheel revolution.
DEFAULT_PULSES_PER_WHEEL_REV = 220.0
DEFAULT_WHEEL_DIAMETER_MM = 65.0


@dataclass
class RunResult:
    direction: str
    pulses: int
    elapsed_s: float
    rpm: float
    distance_mm: float
    stalled: bool


class EncoderDiagnostics:
    def __init__(self, pulses_per_rev: float, wheel_diameter_mm: float) -> None:
        self.pulses_per_rev = pulses_per_rev
        self.wheel_circumference_mm = math.pi * wheel_diameter_mm

        self.pwm = PWMOutputDevice(12, frequency=1000)
        self.in1 = DigitalOutputDevice(5)
        self.in2 = DigitalOutputDevice(6)
        self.stby = DigitalOutputDevice(13)
        self.enc_a = DigitalInputDevice(16, pull_up=False)
        self.enc_b = DigitalInputDevice(20, pull_up=False)

        self._count = 0
        self._last_pulse_at = time.monotonic()
        self._lock = threading.Lock()
        self.enc_a.when_activated = self._on_a_rise

    def _on_a_rise(self) -> None:
        with self._lock:
            self._count += 1 if self.enc_b.value == 0 else -1
            self._last_pulse_at = time.monotonic()

    def _snapshot(self) -> tuple[int, float]:
        with self._lock:
            return self._count, self._last_pulse_at

    def stop(self) -> None:
        self.pwm.value = 0
        self.in1.off()
        self.in2.off()

    def run(
        self,
        direction: str,
        speed: float,
        duration_s: float,
        stall_timeout_s: float,
    ) -> RunResult:
        self.stop()
        time.sleep(0.2)

        start_count, _ = self._snapshot()
        started_at = time.monotonic()
        with self._lock:
            self._last_pulse_at = started_at

        if direction == "forward":
            self.in1.on()
            self.in2.off()
        elif direction == "reverse":
            self.in1.off()
            self.in2.on()
        else:
            raise ValueError(f"Unknown direction: {direction}")

        self.pwm.value = speed
        stalled = False

        while time.monotonic() - started_at < duration_s:
            count, last_pulse_at = self._snapshot()
            running_for = time.monotonic() - started_at
            # Ignore the initial motor startup interval.
            if running_for > stall_timeout_s and time.monotonic() - last_pulse_at > stall_timeout_s:
                print(f"STALL detected during {direction}; stopping motor")
                stalled = True
                break
            time.sleep(0.02)

        self.stop()
        elapsed = time.monotonic() - started_at
        time.sleep(0.2)
        end_count, _ = self._snapshot()
        pulses = end_count - start_count
        revolutions = abs(pulses) / self.pulses_per_rev

        return RunResult(
            direction=direction,
            pulses=pulses,
            elapsed_s=elapsed,
            rpm=(revolutions / elapsed * 60.0) if elapsed else 0.0,
            distance_mm=revolutions * self.wheel_circumference_mm,
            stalled=stalled,
        )

    def close(self) -> None:
        self.stop()
        self.stby.off()
        self.enc_a.close()
        self.enc_b.close()
        self.pwm.close()
        self.in1.close()
        self.in2.close()
        self.stby.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--speed", type=float, default=0.70, help="PWM from 0.0 to 1.0")
    parser.add_argument("--seconds", type=float, default=2.0)
    parser.add_argument("--pulses-per-rev", type=float, default=DEFAULT_PULSES_PER_WHEEL_REV)
    parser.add_argument("--wheel-diameter-mm", type=float, default=DEFAULT_WHEEL_DIAMETER_MM)
    parser.add_argument("--stall-timeout", type=float, default=0.40)
    parser.add_argument(
        "--forward-only",
        action="store_true",
        help="Run only forward; useful for a controlled floor stall test",
    )
    args = parser.parse_args()

    diagnostics = EncoderDiagnostics(args.pulses_per_rev, args.wheel_diameter_mm)
    try:
        diagnostics.stby.on()
        print(f"Initial encoder state: A={diagnostics.enc_a.value} B={diagnostics.enc_b.value}")
        results = [diagnostics.run("forward", args.speed, args.seconds, args.stall_timeout)]
        if not args.forward_only:
            results.append(
                diagnostics.run("reverse", args.speed, args.seconds, args.stall_timeout)
            )

        for result in results:
            print(
                f"{result.direction:7}: pulses={result.pulses:+d}, "
                f"rpm≈{result.rpm:.1f}, distance≈{result.distance_mm:.0f} mm, "
                f"stalled={result.stalled}"
            )

        if args.forward_only:
            result = results[0]
            if result.stalled:
                print("PASS: encoder detected a stopped motor/wheel and cut power")
            elif result.pulses:
                print("NO STALL: wheel kept rotating for the test duration")
                print("If the chassis was blocked, the wheel probably slipped")
            else:
                print("FAIL: no pulses; check encoder wiring or motor")
            return

        forward, reverse = results
        if forward.pulses == 0 or reverse.pulses == 0:
            print("FAIL: one or both directions produced no encoder pulses")
        elif forward.pulses * reverse.pulses >= 0:
            print("FAIL: encoder direction did not invert")
        elif forward.stalled or reverse.stalled:
            print("FAIL: motor/encoder stalled")
        else:
            print("PASS: direction, speed, distance estimate, and stall monitor")
            print("NOTE: calibrate --pulses-per-rev for accurate RPM/distance")
    finally:
        diagnostics.close()


if __name__ == "__main__":
    main()
