"""WRO Future Engineers 2026 — Main Competition Entrypoint (V2 Stack + V1 Fallback).

Supports physical button mode selection on boot (GPIO 17):
  • 1 Press  = Open Challenge (V2 Open -> V1 Fallback)
  • 2 Presses = Obstacle Challenge (V2 Obstacle -> V1 Fallback)

CLI Usage:
  python3 -m main                       # Default standalone mode (physical button selection)
  python3 -m main --mode open --no-button # Debug open challenge
  python3 -m main --mode obstacle --no-button # Debug obstacle challenge
  python3 -m main --v1                  # Force V1 stack directly
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description="WRO 2026 Main Competition Launcher")
    parser.add_argument(
        "--mode",
        choices=["select", "open", "obstacle"],
        default="select",
        help="Competition mode: select (button selector), open, or obstacle",
    )
    parser.add_argument("--no-button", action="store_true", help="Skip button wait / selection for direct debug run")
    parser.add_argument("--laps", type=int, default=3, help="Required laps (default 3)")
    parser.add_argument("--timeout", type=float, default=180.0, help="Run timeout in seconds (default 180)")
    parser.add_argument("--speed", type=float, default=None, help="Max speed")
    parser.add_argument("--cw", action="store_true", default=True, help="Clockwise track direction")
    parser.add_argument("--ccw", action="store_true", help="Counter-clockwise track direction")
    parser.add_argument("--v1", action="store_true", help="Force V1 stack directly (bypass V2)")
    args, _unknown = parser.parse_known_args()

    mode = args.mode
    use_button = not args.no_button

    # 1. Physical Button Mode Selection on Boot
    if mode == "select" and use_button:
        from robot.start_select import select_mode_from_button

        mode = select_mode_from_button()
        use_button = False  # Selection already done; auto-start mission immediately!

    elif mode == "select":
        mode = "open"  # Default fallback if no-button specified with select

    cw = True if args.cw else not args.ccw

    # 2. Launch Stack (V2 with V1 Fallback, or Forced V1)
    if args.v1:
        print(f"\n[MAIN] FORCED V1 STACK: Launching {mode.upper()} V1 Mission...", flush=True)
        if mode == "open":
            from robot.mission_open import config_open, run_open
            cfg = config_open(target_laps=args.laps, timeout_s=args.timeout, v_max=args.speed or 0.88, steer_bias_sign=1.0 if cw else -1.0)
            run_open(cfg, use_button=use_button)
        else:
            from robot.mission import config_obstacle, run_mission
            cfg = config_obstacle(laps_required=args.laps, timeout_s=args.timeout, base_speed=args.speed or 0.78, default_turn_sign=1.0 if cw else -1.0)
            run_mission(cfg, use_button=use_button)
    else:
        from v2.v2_runner import run_with_fallback
        run_with_fallback(mode=mode, use_button=use_button, laps=args.laps, speed=args.speed, cw=cw)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted cleanly.", flush=True)
