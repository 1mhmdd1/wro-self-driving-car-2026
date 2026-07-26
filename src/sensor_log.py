"""Sensors-only log — front US + left/right/back ToF (with raw). No motors."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot.tof import ToFArray
from robot.ultrasonic import Ultrasonic


def _fmt_tof(mm: float | None, raw: int | None) -> str:
    if mm is not None:
        return f"{mm:4.0f}mm"
    if raw is not None and raw >= 8000:
        return " OOR "
    if raw is not None:
        return f"rej/{raw}"
    return " ----"


def main() -> None:
    parser = argparse.ArgumentParser(description="Log front/L/R/B sensors only")
    parser.add_argument("--seconds", type=float, default=120.0)
    parser.add_argument("--hz", type=float, default=5.0, help="print rate")
    args = parser.parse_args()

    dt = 1.0 / max(0.5, args.hz)
    us = Ultrasonic()
    tof = ToFArray()
    print(
        f"SENSOR LOG only — {args.seconds:.0f}s @ {args.hz:.1f}Hz "
        f"(no drive). Move the car by hand.",
        flush=True,
    )
    print(
        "  mm=valid  OOR=out-of-range(~8190)  rej=filtered  ----=no sensor/error",
        flush=True,
    )
    t0 = time.monotonic()
    n = 0
    try:
        while time.monotonic() - t0 < args.seconds:
            front = us.read_cm()
            r = tof.read()
            n += 1
            elapsed = time.monotonic() - t0
            f_txt = f"{front:6.1f}cm" if front is not None else "  ----cm"
            print(
                f"t={elapsed:6.1f}s  F={f_txt}  "
                f"L={_fmt_tof(r.left_mm, r.left_raw)}  "
                f"R={_fmt_tof(r.right_mm, r.right_raw)}  "
                f"B={_fmt_tof(r.back_mm, r.back_raw)}",
                flush=True,
            )
            time.sleep(dt)
    except KeyboardInterrupt:
        print("Interrupted", flush=True)
    finally:
        us.close()
        tof.close()
        print(f"DONE samples={n}", flush=True)


if __name__ == "__main__":
    main()
