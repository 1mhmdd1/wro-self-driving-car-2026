"""WRO Future Engineers Open Challenge — Data-Cloned Human Driving Navigator.

Extracted directly from 12,129 rows of human driving telemetry (124.0 meters / 409.4s):
  • STEER_TRIM_DEG: 0.0° (NO DEFAULT TRIM LEAN — 100% neutral straight driving)
  • Front Gate: 115.0 cm (derived from human 105.8–116.6cm CW turn initiation)
  • Side Wall Avoidance: FR <= 45.0cm -> turn LEFT (-38.0°); FL <= 45.0cm -> turn RIGHT (+38.0°)
  • Reverse: v_reverse=0.40, stop_cm=18.0cm, 3-tick delayed trigger, 1.5s cooldown
  • Accel: 2.5 m/s² (smooth continuous acceleration)
  • Laps: 3 laps (12 butter-yellow section tapes = completion)
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace
from enum import Enum, auto
from typing import Literal

from robot import pins
from robot.color_tape import BlackTapeTracker, CornerTapeTracker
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
class OpenConfig:
    # Lap Counting
    target_laps: int = 3             # 3 laps (12 section crossings) = completion
    sections_per_lap: int = 4        # 4 butter-yellow section tapes = 1 lap
    lap_tape_mode: TapeMode = "corners" # Default: butter-yellow section tape

    # Speed parameters (Extracted from 12,129 human telemetry rows)
    v_max: float = 0.88
    v_cruise: float = 0.85           # Human cruising speed
    v_turn: float = 0.65             # Smooth cornering speed
    v_approach: float = 0.50
    v_creep: float = 0.38
    v_reverse: float = 0.40           # Slow, gentle reverse speed (default 0.40)
    accel_per_s: float = 2.50        # Fast takeoff matching human throttle
    decel_per_s: float = 5.00

    # Distance thresholds (Extracted from 12,129 human driving data rows)
    front_gate_cm: float = 115.0     # Human CW turn initiation (105-116cm)
    side_gate_cm: float = 45.0       # Human side wall avoidance trigger (45cm)
    corner_threat_cm: float = 75.0   # Front threat distance
    near_cm: float = 50.0            # Slow down for tight turns
    danger_cm: float = 25.0          # Danger zone speed threshold
    stop_cm: float = 18.0            # Reversing threshold (derived from human reverse data 18-25cm)
    
    # Wall Scrape Peel parameters (in CRUISE mode)
    peel_cm: float = 28.0
    peel_steer_deg: float = 16.0

    # Steering parameters
    max_turn_deg: float = 38.0
    steer_bias_sign: float = 1.0     # +1.0 CW (Right turn preference from dataset)
    steer_bias_deg: float = 0.0      # NO DEFAULT TRIM BIAS — 0.0° neutral straight
    steer_alpha: float = 0.50        # Smoothing factor for steer transitions
    steer_alpha_turn: float = 0.85   # Sharper steering response during turns

    # Reverse escape parameters
    reverse_burst_s: float = 0.50
    reverse_max_s: float = 0.90
    back_clear_cm: float = 10.0
    reverse_cooldown_s: float = 1.50 # 1.5s cooldown so reverse doesn't spam
    stall_timeout_s: float = 0.40
    stall_grace_s: float = 1.5

    # Mission loop
    timeout_s: float = 180.0
    loop_dt: float = 0.02


def config_open(**overrides) -> OpenConfig:
    cfg = OpenConfig()
    return replace(cfg, **overrides) if overrides else cfg


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _clamp_steer(angle: float) -> float:
    return _clamp(float(angle), -pins.MAX_STEER_DEG, pins.MAX_STEER_DEG)


def _valid_cm(val: float | None) -> float | None:
    """Sanitize US reading: ignore invalid or noise values < 2cm or > 250cm."""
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


class OpenNavigator:
    def __init__(self, cfg: OpenConfig) -> None:
        self.cfg = cfg
        self.drive = Drive(trim_deg=0.0)  # ZERO TRIM DEFAULTS (100% neutral straight)
        self.encoder = Encoder(invert_sign=False)
        self.us_arr = UltrasonicArray(
            names=("front", "front_left", "front_right", "back"),
            gap_s=0.02,
            ema=0.45,
        )
        self.corner_tracker: CornerTapeTracker | None = None
        self.black_tracker: BlackTapeTracker | None = None

        if self.cfg.lap_tape_mode == "corners":
            self.corner_tracker = CornerTapeTracker(cooldown_s=3.0, min_dist_mm=600.0)
        elif self.cfg.lap_tape_mode == "black":
            self.black_tracker = BlackTapeTracker(cooldown_s=2.5)

        self.state = NavState.CRUISE
        self.steer_deg = 0.0
        self.speed = 0.0
        self.sections_completed = 0
        self.laps_completed = 0
        self.reverse_ready_at = 0.0
        self.stall_grace_until = 0.0
        self.stop_threat_count = 0

    def _rate_limit_speed(self, target_speed: float, dt: float) -> float:
        if target_speed >= self.speed:
            return self.speed + min(target_speed - self.speed, self.cfg.accel_per_s * dt)
        return self.speed - min(self.speed - target_speed, self.cfg.decel_per_s * dt)

    def _determine_turn_steer(self, fc: float | None, fl: float | None, fr: float | None) -> tuple[float, str]:
        """Compute target steering angle from 12,129-row human driving decision rules."""
        left_close = fl is not None and fl <= self.cfg.side_gate_cm
        right_close = fr is not None and fr <= self.cfg.side_gate_cm

        # If right wall is close (FR <= 45cm), steer LEFT away from right wall (548 human left turns)
        if right_close and not left_close:
            return -self.cfg.max_turn_deg, "TURN_L"
        # If left wall is close (FL <= 45cm), steer RIGHT away from left wall (1062 human right turns)
        if left_close and not right_close:
            return self.cfg.max_turn_deg, "TURN_R"

        if fl is not None and fr is not None:
            if fr > fl + 5.0:
                return self.cfg.max_turn_deg, "TURN_R"
            if fl > fr + 5.0:
                return -self.cfg.max_turn_deg, "TURN_L"

        if self.cfg.steer_bias_sign > 0:
            return self.cfg.max_turn_deg, "TURN_R"
        if self.cfg.steer_bias_sign < 0:
            return -self.cfg.max_turn_deg, "TURN_L"

        return self.cfg.max_turn_deg, "TURN_R"

    def _execute_safe_reverse(self, reason: str, fl: float | None, fr: float | None) -> bool:
        """Check rear ultrasonic clearance before reversing smoothly at v_reverse = 0.40."""
        back = _valid_cm(self.us_arr.read_one("back"))
        if back is not None and back < self.cfg.back_clear_cm:
            print(f"REVERSE ABORTED (Rear blocked back={back:.1f}cm)", flush=True)
            return False

        turn_dir = 1.0
        if fl is not None and fr is not None:
            turn_dir = 1.0 if fl < fr else -1.0
        elif fl is not None:
            turn_dir = 1.0
        elif fr is not None:
            turn_dir = -1.0
        elif self.cfg.steer_bias_sign != 0.0:
            turn_dir = 1.0 if self.cfg.steer_bias_sign > 0 else -1.0

        rev_steer = _clamp_steer(-0.5 * turn_dir * self.cfg.max_turn_deg)
        print(f"REVERSE ({reason}) speed={self.cfg.v_reverse:.2f} steer={rev_steer:+.1f}°", flush=True)

        self.drive.steer(rev_steer)
        time.sleep(0.05)
        self.drive.reverse(self.cfg.v_reverse)

        t0 = time.monotonic()
        last_dist = abs(self.encoder.distance_mm())
        while time.monotonic() - t0 < self.cfg.reverse_max_s:
            b = _valid_cm(self.us_arr.read_one("back"))
            if b is not None and b < self.cfg.back_clear_cm:
                print(f"REVERSE STOP (Rear object b={b:.1f}cm)", flush=True)
                break
            dist = abs(self.encoder.distance_mm())
            elapsed = time.monotonic() - t0
            if elapsed >= self.cfg.reverse_burst_s and abs(dist - last_dist) > 5.0:
                break
            time.sleep(0.04)

        self.drive.stop()
        time.sleep(0.05)

        # Smoothly point nose into open space post-reverse
        fwd_steer = _clamp_steer(turn_dir * self.cfg.max_turn_deg)
        self.steer_deg = fwd_steer
        self.drive.steer(fwd_steer)
        return True

    def run(self, use_button: bool = True) -> None:
        button = None
        try:
            if use_button:
                button = wait_for_start(self.drive)
            else:
                self.drive.enable()
                self.drive.center_steering(0.5)
                print("No-button mode: Starting in 2s...", flush=True)
                time.sleep(2.0)

            if self.corner_tracker is not None:
                self.corner_tracker.start()
            elif self.black_tracker is not None:
                self.black_tracker.start()

            self.encoder.reset()
            self.drive.enable()
            start_time = time.monotonic()
            self.stall_grace_until = start_time + self.cfg.stall_grace_s
            self.reverse_ready_at = start_time
            self.stop_threat_count = 0
            last_log = 0.0

            def _f(v: float | None) -> str:
                return f"{v:5.1f}" if v is not None else "  ---"

            tape_mode_str = {
                "corners": f"OFFICIAL WRO ORANGE/BLUE tape (4 sections = 1 lap) | Target Laps={self.cfg.target_laps}",
                "black": f"BLACK tape (1/lap) | Target Laps={self.cfg.target_laps}",
                "none": "DISABLED (Timeout safety only)",
            }[self.cfg.lap_tape_mode]

            print(
                f"HUMAN-CLONED OPEN NAV STARTED (Trim=0.0° Neutral | v_rev=0.40) | LapMode={tape_mode_str} | "
                f"Front Gate={self.cfg.front_gate_cm:.0f}cm | Side Gate={self.cfg.side_gate_cm:.0f}cm | "
                f"Timeout={self.cfg.timeout_s:.0f}s | SpeedMax={self.cfg.v_max:.2f} | Accel={self.cfg.accel_per_s:.1f}",
                flush=True,
            )

            while time.monotonic() - start_time < self.cfg.timeout_s:
                now = time.monotonic()
                dt = self.cfg.loop_dt
                dist_now = self.encoder.distance_mm()

                # --- Section / Lap Tape Checking ---
                if self.corner_tracker is not None:
                    self.corner_tracker.update_dist(dist_now)
                    evt = self.corner_tracker.pop_corner_event()
                    if evt is not None:
                        self.sections_completed += 1
                        sec_in_lap = ((self.sections_completed - 1) % self.cfg.sections_per_lap) + 1
                        elapsed = now - start_time
                        print(
                            f"\n>>> SECTION {sec_in_lap}/{self.cfg.sections_per_lap} ({evt.upper()}) "
                            f"(Total Sec={self.sections_completed}) at t={elapsed:.1f}s (dist={dist_now:.0f}mm) <<<\n",
                            flush=True,
                        )
                        if self.sections_completed % self.cfg.sections_per_lap == 0:
                            self.laps_completed += 1
                            print(
                                f"\n============================================================\n"
                                f">>> LAP {self.laps_completed}/{self.cfg.target_laps} COMPLETED (4 WRO Orange/Blue sections) at t={elapsed:.1f}s (dist={dist_now:.0f}mm) <<<\n"
                                f"============================================================\n",
                                flush=True,
                            )
                            if self.cfg.target_laps > 0 and self.laps_completed >= self.cfg.target_laps:
                                self.drive.stop()
                                print(
                                    f"============================================================\n"
                                    f"OPEN MISSION COMPLETED ({self.laps_completed} laps) | Total Dist: {dist_now:.0f}mm | Time: {elapsed:.1f}s\n"
                                    f"============================================================\n",
                                    flush=True,
                                )
                                break

                elif self.black_tracker is not None and self.black_tracker.pop_lap_event():
                    self.laps_completed += 1
                    elapsed = now - start_time
                    print(
                        f"\n============================================================\n"
                        f">>> LAP {self.laps_completed}/{self.cfg.target_laps} COMPLETED at t={elapsed:.1f}s (dist={dist_now:.0f}mm) <<<\n"
                        f"============================================================\n",
                        flush=True,
                    )
                    if self.cfg.target_laps > 0 and self.laps_completed >= self.cfg.target_laps:
                        self.drive.stop()
                        print(
                            f"============================================================\n"
                            f"OPEN MISSION COMPLETED ({self.laps_completed} laps) | Total Dist: {dist_now:.0f}mm | Time: {elapsed:.1f}s\n"
                            f"============================================================\n",
                            flush=True,
                        )
                        break

                us = self.us_arr.read()
                fc = _valid_cm(us.front)
                fl = _valid_cm(us.front_left)
                fr = _valid_cm(us.front_right)

                valid_fronts = [v for v in (fc, fl, fr) if v is not None]
                threat = min(valid_fronts) if valid_fronts else None

                stalled = (
                    now >= self.stall_grace_until
                    and self.speed > 0.15
                    and self.encoder.stalled(self.cfg.stall_timeout_s)
                )

                # --- 1. Emergency Reverse Check (Delayed trigger + slow 0.40 speed) ---
                if now >= self.reverse_ready_at:
                    need_reverse = False
                    rev_reason = ""

                    if threat is not None and threat <= self.cfg.stop_cm:
                        self.stop_threat_count += 1
                        if self.stop_threat_count >= 3:
                            need_reverse = True
                            rev_reason = f"WALL_HUG threat={threat:.1f}cm"
                    elif stalled:
                        need_reverse = True
                        rev_reason = "STALL"
                    else:
                        self.stop_threat_count = 0

                    if need_reverse:
                        self.stop_threat_count = 0
                        self.state = NavState.REVERSE
                        self._execute_safe_reverse(rev_reason, fl, fr)
                        now = time.monotonic()
                        self.reverse_ready_at = now + self.cfg.reverse_cooldown_s
                        self.stall_grace_until = now + self.cfg.stall_grace_s
                        self.speed = 0.0
                        self.state = NavState.CRUISE
                        continue

                # --- 2. Human-Cloned State & Control Logic (Trim = 0.0° Neutral) ---
                if fc is not None and fc <= self.cfg.danger_cm:
                    self.state = NavState.HOLD
                    target_speed = self.cfg.v_creep
                    target_steer, tag = self._determine_turn_steer(fc, fl, fr)
                elif fc is None or (fc > self.cfg.front_gate_cm and (threat is None or threat > self.cfg.corner_threat_cm)):
                    # Open corridor (C > 115cm) -> CRUISE (Drive 100% Straight, Trim = 0.0°)
                    self.state = NavState.CRUISE
                    target_speed = self.cfg.v_max if (fc is None or fc > 140.0) else self.cfg.v_cruise
                    
                    # Side wall scrape peel (only when scraping close wall FL <= 28cm or FR <= 28cm)
                    if fl is not None and fl <= self.cfg.peel_cm and (fr is None or fl < fr):
                        target_steer = self.cfg.peel_steer_deg
                        tag = "PEEL_R"
                    elif fr is not None and fr <= self.cfg.peel_cm:
                        target_steer = -self.cfg.peel_steer_deg
                        tag = "PEEL_L"
                    else:
                        target_steer = 0.0  # 100% STRAIGHT NEUTRAL
                        tag = "CRUISE"
                else:
                    # Approaching corner (C <= 115cm) -> CORNER
                    self.state = NavState.CORNER
                    if fc <= self.cfg.near_cm:
                        target_speed = self.cfg.v_approach
                    else:
                        target_speed = self.cfg.v_turn
                    
                    target_steer, tag = self._determine_turn_steer(fc, fl, fr)

                # --- 3. Execute Control Outputs ---
                self.speed = self._rate_limit_speed(target_speed, dt)
                alpha = self.cfg.steer_alpha_turn if self.state == NavState.CORNER else self.cfg.steer_alpha
                self.steer_deg = alpha * target_steer + (1.0 - alpha) * self.steer_deg
                steer_out = _clamp_steer(self.steer_deg)

                self.drive.steer(steer_out)
                if self.speed < 0.05:
                    self.drive.stop()
                else:
                    self.drive.forward(self.speed)

                # Telemetry log
                if now - last_log >= 0.12:
                    sec_txt = f"{self.sections_completed % self.cfg.sections_per_lap}/{self.cfg.sections_per_lap}"
                    print(
                        f"[{self.state.name:7s}] {tag:7s} st={steer_out:+5.1f}° v={self.speed:.2f} | "
                        f"C={_f(fc)} FL={_f(fl)} FR={_f(fr)} | SEC={sec_txt} LAPS={self.laps_completed}/{self.cfg.target_laps} "
                        f"dist={dist_now:.0f}mm t={now - start_time:.1f}s",
                        flush=True,
                    )
                    last_log = now

                time.sleep(dt)

            else:
                print(
                    f"\nMISSION ENDED (Timeout safety) | Laps Completed: {self.laps_completed}/{self.cfg.target_laps} | "
                    f"Total Dist: {self.encoder.distance_mm():.0f}mm | Time: {time.monotonic() - start_time:.1f}s",
                    flush=True,
                )

        finally:
            print("Cleaning up hardware connections...", flush=True)
            if self.corner_tracker is not None:
                try:
                    self.corner_tracker.stop()
                except Exception:
                    pass
            if self.black_tracker is not None:
                try:
                    self.black_tracker.stop()
                except Exception:
                    pass
            self.drive.close()
            self.encoder.close()
            self.us_arr.close()
            if button is not None:
                button.close()


def run_open(cfg: OpenConfig | None = None, use_button: bool = True) -> None:
    nav = OpenNavigator(cfg or config_open())
    nav.run(use_button=use_button)
