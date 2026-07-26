"""WRO Future Engineers — Obstacle Challenge Mission Control.

Hardware Truth:
  • 4× HC-SR04 Ultrasonics: front (center), front_left, front_right, back (reverse safety).
  • CSI Camera (Picamera2): RED -> PASS RIGHT (+), GREEN -> PASS LEFT (-).
  • TCS3200 floor tape: Cream/beige corner tape (4 corners = 1 lap).
  • Ackermann Steering (MG996) + TB6612 motor + Encoder.
  • No side L/R US, no MPU, no ToFs.

Pillar Dodging Architecture:
  1. Camera-First Dodge: Pillar steering bias overrides steer commands across both CRUISE
     and CORNER modes once strength >= pillar_min_strength (0.10).
  2. PILLAR_COMMIT: When pillar strength >= 0.35, locks dodge heading for 0.60s so the car
     commits to passing without wiggling or cancelling mid-pass.
  3. Blind Protection: If front US is None or dropouts occur while a pillar is seen/remembered,
     speed is capped to v_creep (0.35) instead of accelerating to v_max.
  4. Wall Safety Guard: Side scrape peel (FL/FR <= 22cm) caps evasion steer near walls to prevent
     crashing into outer bounds while dodging pillars.
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass, replace
from enum import Enum, auto
from typing import Literal

from robot import pins
from robot.color_tape import BlackTapeTracker, ColorTape, CornerTapeTracker
from robot.drive import Drive
from robot.encoder import Encoder
from robot.ultrasonic import UltrasonicArray, UsReading

TapeMode = Literal["corners", "black", "none"]


class NavState(Enum):
    CRUISE = auto()
    CORNER = auto()
    REVERSE = auto()
    HOLD = auto()


@dataclass
class MissionConfig:
    challenge: str = "obstacle"
    use_pillars: bool = True
    laps_required: int = 3
    sections_per_lap: int = 4        # 4 cream/beige corners = 1 lap
    lap_tape_mode: TapeMode = "none" # Default: none (timeout-driven run unless --corners)

    # Speed parameters
    v_max: float = 0.88
    v_cruise: float = 0.78
    v_turn: float = 0.55
    v_approach: float = 0.45
    v_creep: float = 0.35
    v_reverse: float = 0.45
    accel_per_s: float = 2.00        # Fast takeoff matching Open
    decel_per_s: float = 5.00

    # Ultrasonics thresholds (in cm — matches proven Open 90/70 thresholds)
    front_gate_cm: float = 90.0      # Center gate (C > 90 => straight)
    side_gate_cm: float = 70.0       # FL / FR turn gate (70cm)
    corner_threat_cm: float = 65.0   # Front threat distance
    near_cm: float = 45.0            # Approach speed threshold (slow down earlier)
    danger_cm: float = 25.0          # Danger zone speed threshold
    stop_cm: float = 15.0            # Obstacle stop/reverse threshold (15cm)
    peel_cm: float = 22.0            # Wall scrape peel threshold
    peel_steer_deg: float = 14.0     # Wall scrape peel steer

    # Vision / Pillar settings (Retuned for taller camera mast)
    pillar_memory_s: float = 0.45    # Memory duration for taller mast perspective
    pillar_commit_s: float = 0.60    # Commit dodge lock duration when pillar is near
    pillar_min_strength: float = 0.10 # Sensitive threshold for early detection trigger
    pillar_steer_max: float = 38.0   # Full lock available for pillar dodge

    # Escape & Reverse
    reverse_burst_s: float = 0.50
    reverse_max_s: float = 0.90
    back_clear_cm: float = 10.0
    reverse_cooldown_s: float = 0.75
    stall_timeout_s: float = 0.40
    stall_grace_s: float = 1.5

    # Steering parameters
    max_turn_deg: float = 38.0
    default_turn_sign: float = 1.0  # +1 CW, -1 CCW
    steer_bias_sign: float = 0.0    # +1 CW, -1 CCW
    steer_bias_deg: float = 2.0
    steer_alpha: float = 0.50
    steer_alpha_turn: float = 0.80

    timeout_s: float = 60.0
    loop_dt: float = 0.02


def config_obstacle(**overrides) -> MissionConfig:
    cfg = MissionConfig(
        challenge="obstacle",
        use_pillars=True,
        lap_tape_mode="none",
        v_max=0.88,
        v_cruise=0.78,
    )
    return replace(cfg, **overrides) if overrides else cfg


def config_open(**overrides) -> MissionConfig:
    cfg = MissionConfig(
        challenge="open",
        use_pillars=False,
        lap_tape_mode="none",
        v_max=0.88,
        v_cruise=0.78,
    )
    return replace(cfg, **overrides) if overrides else cfg


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _clamp_steer(angle: float) -> float:
    return _clamp(float(angle), -pins.MAX_STEER_DEG, pins.MAX_STEER_DEG)


def _valid_cm(val: float | None) -> float | None:
    if val is None or val < 2.0 or val > 250.0:
        return None
    return val


def wait_for_start(drive: Drive) -> object:
    from gpiozero import Button

    button = Button(pins.START_BUTTON, pull_up=True, bounce_time=0.08)
    print("Centering steering...", flush=True)
    drive.enable()
    drive.stop()
    drive.center_steering(0.5)
    drive.detach_steering()
    print("READY — place car on track, press START button", flush=True)
    if button.is_pressed:
        print("Release START button first", flush=True)
        button.wait_for_release()
    button.wait_for_press()
    print("START — starting run in 1.5s...", flush=True)
    drive.center_steering(0.3)
    time.sleep(1.5)
    return button


def run_obstacle(cfg: MissionConfig | None = None, use_button: bool = True) -> None:
    cfg = cfg or config_obstacle()

    camera = None
    detect_pillar = None
    pillar_steer_bias = None
    save_debug = None
    Pillar = None

    if cfg.use_pillars:
        from robot.vision import (
            Pillar as _Pillar,
            detect_pillar as _detect,
            pillar_steer_bias as _bias,
            save_debug as _save,
            start_camera,
        )

        Pillar = _Pillar
        detect_pillar = _detect
        pillar_steer_bias = _bias
        save_debug = _save
        print("Initializing Pi CSI camera for pillar detection...", flush=True)
        try:
            camera = start_camera()
        except Exception as err:
            print(
                "\n======================================================================\n"
                "CRITICAL ERROR: CSI Camera failed to initialize!\n"
                f"Details: {err}\n"
                "REASON: The CSI camera resource is likely locked by rpicam-vid / preview.\n"
                "FIX: Run 'pkill -9 -f rpicam-vid' or free the camera before running.\n"
                "======================================================================\n",
                flush=True,
            )
            raise RuntimeError(f"CSI Camera locked or unavailable: {err}") from err

    drive = Drive()
    encoder = Encoder(invert_sign=False)
    us_arr = UltrasonicArray(
        names=("front", "front_left", "front_right", "back"),
        gap_s=0.02,
        ema=0.45,
    )

    black_tracker: BlackTapeTracker | None = None
    corner_tracker: CornerTapeTracker | None = None

    if cfg.lap_tape_mode == "black":
        black_tracker = BlackTapeTracker(cooldown_s=2.5)
    elif cfg.lap_tape_mode == "corners":
        corner_tracker = CornerTapeTracker(cooldown_s=2.0)

    button = None
    last_pillar = Pillar() if Pillar else None
    pillar_seen_at = -10.0
    commit_until = 0.0
    commit_color = "none"
    commit_steer_dir = 0.0

    nav_state = NavState.CRUISE
    steer_state = pins.STEER_TRIM_DEG
    speed_state = 0.0
    front_none_count = 0

    laps_completed = 0
    sections_completed = 0
    reverse_ready_at = 0.0
    stall_grace_until = 0.0
    last_log = 0.0

    def rate_limit_speed(cur: float, target: float, dt: float) -> float:
        if target >= cur:
            return cur + min(target - cur, cfg.accel_per_s * dt)
        return cur - min(cur - target, cfg.decel_per_s * dt)

    def determine_turn_steer(fc: float | None, fl: float | None, fr: float | None) -> tuple[float, str]:
        left_close = fl is not None and fl <= cfg.side_gate_cm
        right_close = fr is not None and fr <= cfg.side_gate_cm

        if left_close and not right_close:
            return pins.STEER_TRIM_DEG + cfg.max_turn_deg, "TURN_R"
        if right_close and not left_close:
            return pins.STEER_TRIM_DEG - cfg.max_turn_deg, "TURN_L"

        if fl is not None and fr is not None:
            if fr > fl + 5.0:
                return pins.STEER_TRIM_DEG + cfg.max_turn_deg, "TURN_R"
            if fl > fr + 5.0:
                return pins.STEER_TRIM_DEG - cfg.max_turn_deg, "TURN_L"

        sign = cfg.steer_bias_sign if cfg.steer_bias_sign != 0.0 else cfg.default_turn_sign
        if sign > 0:
            return pins.STEER_TRIM_DEG + cfg.max_turn_deg, "TURN_R"
        if sign < 0:
            return pins.STEER_TRIM_DEG - cfg.max_turn_deg, "TURN_L"

        return pins.STEER_TRIM_DEG + cfg.max_turn_deg, "TURN_R"

    def execute_reverse(reason: str, fl: float | None, fr: float | None) -> bool:
        back = _valid_cm(us_arr.read_one("back"))
        if back is not None and back < cfg.back_clear_cm:
            print(f"REVERSE ABORTED (Rear blocked back={back:.1f}cm)", flush=True)
            return False

        turn_dir = 1.0
        if fl is not None and fr is not None:
            turn_dir = 1.0 if fl < fr else -1.0
        elif fl is not None:
            turn_dir = 1.0
        elif fr is not None:
            turn_dir = -1.0
        elif cfg.steer_bias_sign != 0.0:
            turn_dir = 1.0 if cfg.steer_bias_sign > 0 else -1.0
        elif cfg.default_turn_sign != 0.0:
            turn_dir = 1.0 if cfg.default_turn_sign > 0 else -1.0

        rev_steer = _clamp_steer(pins.STEER_TRIM_DEG - 0.5 * turn_dir * cfg.max_turn_deg)
        print(f"REVERSE ({reason}) steer={rev_steer:+.1f}°", flush=True)

        drive.steer(rev_steer)
        time.sleep(0.05)
        drive.reverse(cfg.v_reverse)

        t0 = time.monotonic()
        last_dist = abs(encoder.distance_mm())
        while time.monotonic() - t0 < cfg.reverse_max_s:
            b = _valid_cm(us_arr.read_one("back"))
            if b is not None and b < cfg.back_clear_cm:
                print(f"REVERSE STOP (Rear object b={b:.1f}cm)", flush=True)
                break
            dist = abs(encoder.distance_mm())
            elapsed = time.monotonic() - t0
            if elapsed >= cfg.reverse_burst_s and abs(dist - last_dist) > 5.0:
                break
            time.sleep(0.04)

        drive.stop()
        time.sleep(0.05)
        # Point nose into open space post-reverse
        fwd_heading = _clamp_steer(pins.STEER_TRIM_DEG + turn_dir * cfg.max_turn_deg)
        drive.steer(fwd_heading)
        return True

    try:
        if use_button:
            button = wait_for_start(drive)
        else:
            drive.enable()
            drive.center_steering(0.5)
            print("No-button mode: Starting in 2s...", flush=True)
            time.sleep(2.0)

        if black_tracker is not None:
            black_tracker.start()
        elif corner_tracker is not None:
            corner_tracker.start()

        encoder.reset()
        drive.enable()
        start_time = time.monotonic()
        stall_grace_until = start_time + cfg.stall_grace_s
        reverse_ready_at = start_time

        tape_label = {
            "corners": f"CREAM/BEIGE CORNERS (4 corners = 1 lap) | Target Laps={cfg.laps_required}",
            "black": f"BLACK TAPE (1/lap) | Target Laps={cfg.laps_required}",
            "none": "DISABLED (Timeout safety run)",
        }[cfg.lap_tape_mode]

        print(
            f"============================================================\n"
            f"OBSTACLE NAV STARTED | Pillars={'ON (RED->PASS RIGHT, GREEN->PASS LEFT)' if cfg.use_pillars else 'OFF'}\n"
            f"LapMode={tape_label} | Timeout={cfg.timeout_s:.0f}s | SpeedMax={cfg.v_max:.2f} | Accel={cfg.accel_per_s:.1f}\n"
            f"Front Gate={cfg.front_gate_cm:.0f}cm | Side Gate={cfg.side_gate_cm:.0f}cm | Stop Gate={cfg.stop_cm:.0f}cm\n"
            f"============================================================",
            flush=True,
        )

        while time.monotonic() - start_time < cfg.timeout_s:
            now = time.monotonic()
            dt = cfg.loop_dt

            # --- Lap / Tape Checking ---
            if black_tracker is not None and black_tracker.pop_lap_event():
                laps_completed += 1
                elapsed = now - start_time
                dist_now = encoder.distance_mm()
                print(
                    f"\n>>> BLACK TAPE LAP {laps_completed}/{cfg.laps_required} COMPLETED at t={elapsed:.1f}s (dist={dist_now:.0f}mm) <<<\n",
                    flush=True,
                )
                if cfg.laps_required > 0 and laps_completed >= cfg.laps_required:
                    self.drive.stop()
                    print(
                        f"============================================================\n"
                        f"MISSION COMPLETED ({laps_completed} laps) | Total Dist: {dist_now:.0f}mm | Time: {elapsed:.1f}s\n"
                        f"============================================================\n",
                        flush=True,
                    )
                    break

            elif corner_tracker is not None:
                corner = corner_tracker.pop_corner_event()
                if corner is not None:
                    sections_completed += 1
                    sec_in_lap = ((sections_completed - 1) % cfg.sections_per_lap) + 1
                    elapsed = now - start_time
                    dist_now = encoder.distance_mm()
                    print(
                        f"\n>>> CORNER TAPE ({corner.upper()}) {sec_in_lap}/{cfg.sections_per_lap} (Total Sec={sections_completed}) at t={elapsed:.1f}s <<<\n",
                        flush=True,
                    )
                    if sections_completed % cfg.sections_per_lap == 0:
                        laps_completed += 1
                        print(
                            f"\n============================================================\n"
                            f">>> LAP {laps_completed}/{cfg.laps_required} COMPLETED (4 {corner} corners) at t={elapsed:.1f}s (dist={dist_now:.0f}mm) <<<\n"
                            f"============================================================\n",
                            flush=True,
                        )
                        if cfg.laps_required > 0 and laps_completed >= cfg.laps_required:
                            drive.stop()
                            print(
                                f"============================================================\n"
                                f"OBSTACLE MISSION COMPLETED ({laps_completed} laps) | Total Dist: {dist_now:.0f}mm | Time: {elapsed:.1f}s\n"
                                f"============================================================\n",
                                flush=True,
                            )
                            break

            # --- Camera Vision (Pillar Perception & Commit Logic) ---
            pillar = Pillar() if Pillar else None
            bgr = None
            if camera is not None and detect_pillar is not None and Pillar is not None:
                try:
                    bgr = camera.capture_array()
                    pillar = detect_pillar(bgr)
                    if pillar.color != "none":
                        last_pillar = pillar
                        pillar_seen_at = now
                    elif last_pillar is not None and now - pillar_seen_at < cfg.pillar_memory_s:
                        pillar = last_pillar
                except Exception:
                    pillar = Pillar() if Pillar else None

            strong_pillar = (
                pillar is not None
                and pillar.color != "none"
                and pillar.strength >= cfg.pillar_min_strength
            )

            # Trigger short PILLAR_COMMIT state if pillar is close/strong
            if strong_pillar and pillar is not None and pillar.strength >= 0.35:
                commit_until = now + cfg.pillar_commit_s
                commit_color = pillar.color
                commit_steer_dir = pillar.direction

            in_commit = now < commit_until

            # --- Ultrasonics & Blind Dropout Handling ---
            us = us_arr.read()
            fc = _valid_cm(us.front)
            fl = _valid_cm(us.front_left)
            fr = _valid_cm(us.front_right)

            if fc is None:
                front_none_count += 1
            else:
                front_none_count = 0

            valid_fronts = [v for v in (fc, fl, fr) if v is not None]
            threat = min(valid_fronts) if valid_fronts else None

            stalled = (
                now >= stall_grace_until
                and speed_state > 0.15
                and encoder.stalled(cfg.stall_timeout_s)
            )

            # --- 1. Emergency Reverse Check ---
            if now >= reverse_ready_at:
                need_reverse = False
                rev_reason = ""

                if threat is not None and threat <= cfg.stop_cm:
                    need_reverse = True
                    rev_reason = f"WALL_HUG threat={threat:.1f}cm"
                elif stalled:
                    need_reverse = True
                    rev_reason = "STALL"

                if need_reverse:
                    nav_state = NavState.REVERSE
                    execute_reverse(rev_reason, fl, fr)
                    now = time.monotonic()
                    reverse_ready_at = now + cfg.reverse_cooldown_s
                    stall_grace_until = now + cfg.stall_grace_s
                    speed_state = 0.0
                    nav_state = NavState.CRUISE
                    commit_until = 0.0  # Reset commit lock on reverse
                    continue

            # --- 2. State Machine & Pillar Dodge Override ---
            target_steer = pins.STEER_TRIM_DEG
            target_speed = cfg.v_cruise
            tag = "CRUISE"

            # A. Evaluate US Navigation State
            if fc is not None and fc <= cfg.danger_cm:
                nav_state = NavState.HOLD
                target_speed = cfg.v_creep
                target_steer, tag = determine_turn_steer(fc, fl, fr)
            elif fc is not None and fc <= cfg.front_gate_cm:
                nav_state = NavState.CORNER
                target_speed = cfg.v_approach if fc <= cfg.near_cm else cfg.v_turn
                target_steer, tag = determine_turn_steer(fc, fl, fr)
            else:
                nav_state = NavState.CRUISE
                # Handle US blind dropouts: if front US missing repeatedly, do not accelerate to v_max
                if front_none_count >= 3 and not (strong_pillar or in_commit):
                    target_speed = cfg.v_creep
                    tag = "BLIND_HOLD"
                else:
                    target_speed = cfg.v_max if (fc is None or fc > 120.0) else cfg.v_cruise

                bias = 0.0
                if cfg.steer_bias_sign != 0.0:
                    bias = (1.0 if cfg.steer_bias_sign > 0 else -1.0) * cfg.steer_bias_deg

                # Side scrape peel protection (Open baseline)
                if fl is not None and fl <= cfg.peel_cm and (fr is None or fl < fr):
                    target_steer = pins.STEER_TRIM_DEG + cfg.peel_steer_deg
                    tag = "PEEL_R"
                elif fr is not None and fr <= cfg.peel_cm:
                    target_steer = pins.STEER_TRIM_DEG - cfg.peel_steer_deg
                    tag = "PEEL_L"
                else:
                    target_steer = pins.STEER_TRIM_DEG + bias
                    tag = "CRUISE"

            # B. Camera-First Pillar Dodge Overlay (Overrides steer in both CRUISE & CORNER)
            active_pillar = strong_pillar or in_commit
            if active_pillar and pillar_steer_bias is not None:
                p_color = pillar.color if strong_pillar and pillar else commit_color
                p_dir = pillar.direction if strong_pillar and pillar else commit_steer_dir
                p_strength = pillar.strength if strong_pillar and pillar else 0.50

                # Compute dodge angle & speed cap based on proximity/strength
                if in_commit or p_strength >= 0.35:
                    p_steer = p_dir * cfg.max_turn_deg
                    target_speed = min(target_speed, cfg.v_creep)
                    pass_dir = "PASS RIGHT" if p_color == "red" else "PASS LEFT"
                    tag = f"PILLAR_COMMIT {p_color.upper()} → {pass_dir}"
                else:
                    p_steer = p_dir * (18.0 + 20.0 * p_strength)
                    target_speed = min(target_speed, cfg.v_approach)
                    pass_dir = "PASS RIGHT" if p_color == "red" else "PASS LEFT"
                    tag = f"PILLAR_DODGE {p_color.upper()} → {pass_dir}"

                # Calculate proposed steer
                proposed_steer = pins.STEER_TRIM_DEG + p_steer

                # Enforce Side Wall Guard so pillar dodging never crashes into side walls:
                if p_dir > 0 and fr is not None and fr <= cfg.peel_cm:
                    target_steer = min(proposed_steer, pins.STEER_TRIM_DEG + cfg.peel_steer_deg)
                elif p_dir < 0 and fl is not None and fl <= cfg.peel_cm:
                    target_steer = max(proposed_steer, pins.STEER_TRIM_DEG - cfg.peel_steer_deg)
                else:
                    target_steer = proposed_steer

                if save_debug is not None and bgr is not None and pillar is not None:
                    save_debug(bgr, pillar, tag)

            # --- 3. Execute Drive Outputs ---
            speed_state = rate_limit_speed(speed_state, target_speed, dt)
            alpha = cfg.steer_alpha_turn if nav_state == NavState.CORNER else cfg.steer_alpha
            steer_state = alpha * target_steer + (1.0 - alpha) * steer_state
            steer_out = _clamp_steer(steer_state)

            drive.steer(steer_out)
            if speed_state < 0.05:
                drive.stop()
            else:
                drive.forward(speed_state)

            # Telemetry logging
            if now - last_log >= 0.12:
                dist_mm = encoder.distance_mm()
                def _f(v: float | None) -> str:
                    return f"{v:5.1f}" if v is not None else "  ---"

                pil_str = f"{pillar.color.upper()}(s={pillar.strength:.2f})" if (pillar and pillar.color != "none") else ("COMMIT" if in_commit else "NONE")
                print(
                    f"[{nav_state.name:7s}] {tag:30s} st={steer_out:+5.1f}° v={speed_state:.2f} | "
                    f"C={_f(fc)} FL={_f(fl)} FR={_f(fr)} | PIL={pil_str} | LAPS={laps_completed}/{cfg.laps_required} "
                    f"dist={dist_mm:.0f}mm t={now - start_time:.1f}s",
                    flush=True,
                )
                last_log = now

            time.sleep(dt)

        print(
            f"\nOBSTACLE MISSION COMPLETED (Timeout safety) | Total Dist: {encoder.distance_mm():.0f}mm | Time: {time.monotonic() - start_time:.1f}s",
            flush=True,
        )

    finally:
        print("Cleaning up hardware connections...", flush=True)
        if camera is not None:
            try:
                camera.stop()
            except Exception:
                pass
        if black_tracker is not None:
            black_tracker.stop()
        if corner_tracker is not None:
            corner_tracker.stop()
        if color_sensor is not None:
            color_sensor.close()
        drive.close()
        encoder.close()
        us_arr.close()
        if button is not None:
            button.close()


def run_open(cfg: MissionConfig | None = None, use_button: bool = True) -> None:
    run_obstacle(cfg or config_open(), use_button=use_button)
