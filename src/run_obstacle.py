#!/usr/bin/env python3
"""WRO Future Engineers — Obstacle Challenge (Pi).

Open FSM baseline + Red/Green Pillar Vision Overlay + Cream Corner Lap Counting.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot.mission import config_obstacle, run_obstacle


def main() -> None:
    parser = argparse.ArgumentParser(description="WRO Obstacle Challenge (Open FSM + Vision Overlay + Corner Laps)")
    parser.add_argument("--no-button", action="store_true")
    parser.add_argument("--laps", type=int, default=3, help="Target laps to complete (default 3)")
    parser.add_argument("--timeout", type=float, default=180.0, help="Timeout safety limit in seconds")
    parser.add_argument("--speed", type=float, default=None, help="Override base cruise speed (v_cruise / v_max)")
    parser.add_argument(
        "--corners",
        "--cream-tape",
        dest="corners",
        action="store_true",
        help="Enable cream/beige corner tape lap counting (4 corners = 1 lap)",
    )
    parser.add_argument(
        "--test-black",
        action="store_true",
        help="Enable black tape lap counting (debug only)",
    )
    parser.add_argument(
        "--no-tape",
        action="store_true",
        help="Disable floor tape lap counting (default)",
    )
    parser.add_argument("--cw", action="store_true", help="CW bias (+1.0)")
    parser.add_argument("--ccw", action="store_true", help="CCW bias (-1.0)")
    args = parser.parse_args()

    tape_mode = "none"
    if not args.no_tape:
        if args.corners:
            tape_mode = "corners"
        elif args.test_black:
            tape_mode = "black"

    overrides = {
        "laps_required": args.laps,
        "timeout_s": args.timeout,
        "lap_tape_mode": tape_mode,
        "sections_per_lap": 4 if tape_mode == "corners" else 1,
        "steer_bias_sign": 1.0 if args.cw else (-1.0 if args.ccw else 0.0),
        "default_turn_sign": 1.0 if args.cw else (-1.0 if args.ccw else 1.0),
    }
    if args.speed is not None:
        overrides["v_max"] = args.speed
        overrides["v_cruise"] = min(args.speed, max(0.68, args.speed * 0.88))

    cfg = config_obstacle(**overrides)
    bias = (
        "CW"
        if cfg.steer_bias_sign > 0
        else "CCW"
        if cfg.steer_bias_sign < 0
        else "NONE"
    )
    print(
        f"Obstacle Challenge | Open FSM + Vision | Pillars=ON | "
        f"TapeMode={cfg.lap_tape_mode} ({cfg.sections_per_lap} corners/lap) | Laps={cfg.laps_required} | "
        f"timeout={cfg.timeout_s:.0f}s | bias={bias} vmax={cfg.v_max:.2f}",
        flush=True,
    )
    try:
        run_obstacle(cfg, use_button=not args.no_button)
    except KeyboardInterrupt:
        print("Interrupted", flush=True)
    print("Done", flush=True)


if __name__ == "__main__":
    main()
