"""Test each HC-SR04 one by one (default 15s each). No motors."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot import pins
from robot.ultrasonic import Ultrasonic

ORDER = (
    "front",
    "front_left",
    "front_right",
    "left",
    "right",
    "back",
)


def test_one(name: str, seconds: float, hz: float) -> tuple[int, int]:
    trig, echo = pins.US_SENSORS[name]
    us = Ultrasonic(name=name)
    dt = 1.0 / max(1.0, hz)
    print(
        f"\n=== {name.upper()}  TRIG=GPIO{trig} ECHO=GPIO{echo}  "
        f"{seconds:.0f}s ===",
        flush=True,
    )
    print("Aim this sensor at a wall / hand 15–60 cm away", flush=True)
    ok = 0
    total = 0
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < seconds:
            total += 1
            elapsed = time.monotonic() - t0
            dist = us.read_cm()
            if dist is None:
                print(f"  t={elapsed:5.1f}s  NO ECHO", flush=True)
            else:
                ok += 1
                print(f"  t={elapsed:5.1f}s  {dist:6.1f} cm", flush=True)
            time.sleep(dt)
    finally:
        us.close()
        time.sleep(0.15)
    print(f"--- {name}: {ok}/{total} good ---", flush=True)
    return ok, total


def main() -> None:
    parser = argparse.ArgumentParser(description="Sequential US test")
    parser.add_argument("--seconds", type=float, default=15.0)
    parser.add_argument("--hz", type=float, default=4.0)
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Optional subset, e.g. --only front left",
    )
    args = parser.parse_args()

    names = tuple(args.only) if args.only else ORDER
    for n in names:
        if n not in pins.US_SENSORS:
            print(f"Unknown sensor '{n}'. Choose from: {list(pins.US_SENSORS)}", flush=True)
            raise SystemExit(2)

    print(
        f"US sequential test — {len(names)} sensors × {args.seconds:.0f}s "
        f"(no drive)",
        flush=True,
    )
    results: list[tuple[str, int, int]] = []
    for name in names:
        ok, total = test_one(name, args.seconds, args.hz)
        results.append((name, ok, total))

    print("\n======== SUMMARY ========", flush=True)
    for name, ok, total in results:
        pct = 100.0 * ok / total if total else 0.0
        status = "OK" if pct >= 50 else "WEAK" if pct >= 15 else "FAIL"
        trig, echo = pins.US_SENSORS[name]
        print(
            f"  {status:4s}  {name:12s}  {ok:3d}/{total:<3d} ({pct:5.1f}%)  "
            f"TRIG={trig} ECHO={echo}",
            flush=True,
        )
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
