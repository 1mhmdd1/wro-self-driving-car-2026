#!/usr/bin/env python3
"""TCS3200 color sensor test — S2=21, S3=27, OUT=25 (20% scale hardwired)."""
from __future__ import annotations

import time

from gpiozero import DigitalInputDevice, DigitalOutputDevice

# BCM GPIO numbers (not physical header pin numbers)
S2_PIN = 21
S3_PIN = 27
OUT_PIN = 25
SAMPLE_S = 0.20
ROUNDS = 30


def measure_hz(out: DigitalInputDevice, seconds: float) -> float:
    """Busy-loop rising-edge count (more reliable than callbacks at kHz)."""
    end = time.perf_counter() + seconds
    last = out.value
    count = 0
    while time.perf_counter() < end:
        v = out.value
        if v and not last:
            count += 1
        last = v
    return count / seconds


def set_filter(s2: DigitalOutputDevice, s3: DigitalOutputDevice, name: str) -> None:
    # S2 S3: red 00, blue 01, clear 10, green 11
    table = {
        "red": (0, 0),
        "blue": (0, 1),
        "clear": (1, 0),
        "green": (1, 1),
    }
    a, b = table[name]
    s2.value = bool(a)
    s3.value = bool(b)
    time.sleep(0.03)


def diagnose(out: DigitalInputDevice) -> None:
    """Check whether OUT is toggling at all."""
    print("Diagnose OUT for 1.0s (hold white paper ~1cm under LED)...", flush=True)
    t0 = time.perf_counter()
    highs = lows = flips = 0
    last = out.value
    while time.perf_counter() - t0 < 1.0:
        v = out.value
        if v:
            highs += 1
        else:
            lows += 1
        if v != last:
            flips += 1
            last = v
    total = highs + lows or 1
    print(
        f"  OUT samples: high={highs / total:.0%} low={lows / total:.0%} flips={flips}",
        flush=True,
    )
    if flips < 5:
        print(
            "  NO PULSE — check wiring:\n"
            "    VCC + LED + S0 -> buck 5V\n"
            "    GND + S1      -> GND (S0=1 S1=0 = 20% scale)\n"
            "    OE            -> GND if the module has OE\n"
            "    S2->GPIO21  S3->GPIO26  OUT->GPIO27\n"
            "    common GND between buck and Pi\n"
            "    LED should be lit",
            flush=True,
        )
    else:
        print("  OUT is pulsing — continuing color read", flush=True)
    print(flush=True)


def main() -> None:
    print("TCS3200 test", flush=True)
    print(f"S2=GPIO{S2_PIN}  S3=GPIO{S3_PIN}  OUT=GPIO{OUT_PIN}", flush=True)
    print("Expect: white = high clear; orange ~ high red; blue ~ high blue", flush=True)
    print("Wave orange/blue tape or colored paper under the sensor\n", flush=True)

    s2 = DigitalOutputDevice(S2_PIN, initial_value=False)
    s3 = DigitalOutputDevice(S3_PIN, initial_value=False)
    out = DigitalInputDevice(OUT_PIN, pull_up=False)

    try:
        set_filter(s2, s3, "clear")
        diagnose(out)

        for i in range(1, ROUNDS + 1):
            freqs = {}
            for name in ("red", "green", "blue", "clear"):
                set_filter(s2, s3, name)
                freqs[name] = measure_hz(out, SAMPLE_S)

            r, g, b, c = freqs["red"], freqs["green"], freqs["blue"], freqs["clear"]
            total = r + g + b + 1e-6
            rn, gn, bn = r / total, g / total, b / total

            guess = "white/other"
            if c < 50 and r < 30 and g < 30 and b < 30:
                guess = "dark/no signal?"
            elif rn > 0.40 and rn > bn + 0.08:
                guess = "ORANGE/RED?"
            elif bn > 0.38 and bn > rn + 0.05:
                guess = "BLUE?"
            elif c > max(r, g, b) * 1.1 and abs(rn - gn) < 0.12 and abs(gn - bn) < 0.12:
                guess = "WHITE/CLEAR?"

            print(
                f"{i:02d}  R={r:6.0f} G={g:6.0f} B={b:6.0f} C={c:6.0f} Hz  "
                f"nR={rn:.2f} nG={gn:.2f} nB={bn:.2f}  -> {guess}",
                flush=True,
            )
    finally:
        s2.close()
        s3.close()
        out.close()

    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
