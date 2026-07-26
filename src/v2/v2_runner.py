"""WRO Future Engineers V2 Health-Check & V1 Fallback Runner.

Fault-Tolerant Architecture:
  • Attempts V2 Stack (v2_mission_open / v2_mission_obstacle) with camera pillar dodge & 6-stage parking.
  • If any V2 exception, camera failure, or crash occurs:
      - Catches the exception safely.
      - Logs the diagnostic error.
      - Automatically falls back to stable V1 Stack (mission_open / mission)!
"""
from __future__ import annotations

import sys
import traceback
from typing import Literal

ModeType = Literal["open", "obstacle"]


def run_with_fallback(
    mode: ModeType = "open",
    use_button: bool = True,
    laps: int = 3,
    speed: float | None = None,
    cw: bool = True,
) -> None:
    """Execute V2 stack with automatic V1 fallback safety."""
    print("\n============================================================", flush=True)
    print(f"  🏎️ EXECUTING V2 STACK ({mode.upper()} CHALLENGE) 🏎️", flush=True)
    print("============================================================\n", flush=True)

    try:
        if mode == "open":
            from v2.v2_mission_open import V2OpenConfig, run_v2_open

            cfg_open = V2OpenConfig(
                target_laps=laps,
                v_max=speed or 0.88,
                steer_bias_sign=1.0 if cw else -1.0,
            )
            run_v2_open(cfg_open, use_button=use_button)

        elif mode == "obstacle":
            from v2.v2_mission_obstacle import V2ObstacleConfig, run_v2_obstacle

            cfg_obs = V2ObstacleConfig(
                target_laps=laps,
                v_max=speed or 0.78,
                steer_bias_sign=1.0 if cw else -1.0,
            )
            run_v2_obstacle(cfg_obs, use_button=use_button)

    except Exception as err:
        print("\n============================================================", flush=True)
        print("  ⚠️ V2 STACK FAILURE DETECTED! ACTIVATING V1 FALLBACK ⚠️", flush=True)
        print("============================================================", flush=True)
        print(f"  V2 Diagnostic Error: {err}", flush=True)
        traceback.print_exc(file=sys.stdout)
        print("============================================================\n", flush=True)

        # Seamless V1 Fallback
        if mode == "open":
            from robot.mission_open import config_open, run_open

            cfg_v1_open = config_open(
                target_laps=laps,
                v_max=speed or 0.88,
                steer_bias_sign=1.0 if cw else -1.0,
            )
            run_open(cfg_v1_open, use_button=use_button)

        elif mode == "obstacle":
            from robot.mission import config_obstacle, run_mission

            cfg_v1_obs = config_obstacle(
                laps_required=laps,
                base_speed=speed or 0.78,
                default_turn_sign=1.0 if cw else -1.0,
            )
            run_mission(cfg_v1_obs, use_button=use_button)
