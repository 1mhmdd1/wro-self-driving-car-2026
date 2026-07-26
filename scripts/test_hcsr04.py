#!/usr/bin/env python3
"""Raw HC-SR04 distance test with hard timeouts (no hang on missing echo)."""

from __future__ import annotations

import argparse
import time

from gpiozero import DigitalInputDevice, DigitalOutputDevice

TRIGGER_GPIO = 23
ECHO_GPIO = 24
ECHO_TIMEOUT_S = 0.03  # 30 ms ~ 5 m max


def measure_cm(trig: DigitalOutputDevice, echo: DigitalInputDevice) -> float | None:
    trig.off()
    time.sleep(0.000002)
    trig.on()
    time.sleep(0.00001)
    trig.off()

    start_wait = time.perf_counter()
    while echo.value == 0:
        if time.perf_counter() - start_wait > ECHO_TIMEOUT_S:
            return None
    pulse_start = time.perf_counter()
    while echo.value == 1:
        if time.perf_counter() - pulse_start > ECHO_TIMEOUT_S:
            return None
    pulse_end = time.perf_counter()
    return (pulse_end - pulse_start) * 17150.0  # cm


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=8.0)
    args = parser.parse_args()

    trig = DigitalOutputDevice(TRIGGER_GPIO, initial_value=False)
    echo = DigitalInputDevice(ECHO_GPIO, pull_up=False)
    print(
        f"HC-SR04 raw test TRIG=GPIO{TRIGGER_GPIO} ECHO=GPIO{ECHO_GPIO} "
        f"for {args.seconds:.0f}s",
        flush=True,
    )
    print("Hold a flat object 20-50 cm ahead", flush=True)
    ok = 0
    total = 0
    deadline = time.monotonic() + args.seconds
    try:
        while time.monotonic() < deadline:
            total += 1
            dist = measure_cm(trig, echo)
            if dist is None:
                print(f"{total:02d}: NO ECHO", flush=True)
            else:
                ok += 1
                print(f"{total:02d}: {dist:6.1f} cm", flush=True)
            time.sleep(0.25)
    finally:
        trig.close()
        echo.close()
    print(f"Done — {ok}/{total} good readings", flush=True)


if __name__ == "__main__":
    main()
