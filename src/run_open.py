#!/usr/bin/env python3
"""WRO Future Engineers — Open Challenge (Pi).

Front-3 reactive navigator with TCS3200 butter-yellow section tape lap counting.
Completes specified target laps (4 sections = 1 lap, default 3 laps) then stops cleanly.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot.mission_open import config_open, run_open


def main() -> None:
    parser = argparse.ArgumentParser(description="WRO Open Challenge (front3 reactive + butter-yellow section laps)")
    parser.add_argument("--no-button", action="store_true")
    parser.add_argument("--timeout", type=float, default=180.0, help="Timeout safety limit in seconds")
    parser.add_argument("--speed", type=float, default=None, help="Max duty (v_max)")
    parser.add_argument("--laps", type=int, default=3, help="Target laps to complete (default 3)")
    parser.add_argument(
        "--test-black",
        action="store_true",
        help="Enable black tape lap counting (1 tape = 1 lap)",
    )
    parser.add_argument(
        "--no-tape",
        action="store_true",
        help="Disable floor tape lap counting (timeout safety only)",
    )
    parser.add_argument(
        "--cw",
        action="store_true",
        help="Small right steer bias (CW preference)",
    )
    parser.add_argument(
        "--ccw",
        action="store_true",
        help="Small left steer bias (CCW preference)",
    )
    args = parser.parse_args()

    tape_mode = "corners"
    if args.no_tape:
        tape_mode = "none"
    elif args.test_black:
        tape_mode = "black"

    overrides: dict = {
        "timeout_s": args.timeout,
        "target_laps": args.laps,
        "lap_tape_mode": tape_mode,
        "sections_per_lap": 4 if tape_mode == "corners" else 1,
        "steer_bias_sign": 1.0 if args.cw else (-1.0 if args.ccw else 0.0),
    }
    if args.speed is not None:
        overrides["v_max"] = args.speed
        overrides["v_cruise"] = min(args.speed, max(0.68, args.speed * 0.88))

    cfg = config_open(**overrides)
    bias = (
        "CW"
        if cfg.steer_bias_sign > 0
        else "CCW"
        if cfg.steer_bias_sign < 0
        else "NONE"
    )
    tape_txt = (
        f"BUTTER-YELLOW section tape (4 sections/lap, target {cfg.target_laps} laps)"
        if cfg.lap_tape_mode == "corners"
        else f"BLACK tape ({cfg.target_laps} laps)"
        if cfg.lap_tape_mode == "black"
        else "DISABLED"
    )
    print(
        f"Open Challenge (reactive front3) | LapMode={tape_txt} | "
        f"timeout={cfg.timeout_s:.0f}s bias={bias} vmax={cfg.v_max:.2f}",
        flush=True,
    )
    try:
        run_open(cfg, use_button=not args.no_button)
    except KeyboardInterrupt:
        print("Interrupted", flush=True)
    print("Done", flush=True)


if __name__ == "__main__":
    main()
