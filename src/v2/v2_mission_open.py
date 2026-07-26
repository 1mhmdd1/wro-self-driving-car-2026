"""WRO Future Engineers V2 — Open Challenge Navigator.

Extracted directly from 12,129 rows of human driving telemetry:
  • STEER_TRIM_DEG: 0.0° Neutral (No forced trim lean)
  • Official WRO Section Tape: Orange (CMYK 0,60,100,0) & Blue (CMYK 100,80,0,0) section lines (4 sections = 1 lap)
  • Distance Gates: Front gate 115.0 cm, Side wall avoidance 45.0 cm (FR <= 45cm -> turn LEFT; FL <= 45cm -> turn RIGHT)
  • Reverse: v_reverse = 0.40, stop_cm = 18.0 cm, 3-tick delayed trigger, 1.5s cooldown
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace
from enum import Enum, auto
from typing import Literal

from robot import pins
from robot.color_tape import CornerTapeTracker
from robot.drive import Drive
from robot.encoder import Encoder
from robot.ultrasonic import UltrasonicArray

TapeMode = Literal["corners", "black", "none"]


class NavState(Enum):
    CRUISE = auto()
    CORNER = auto()
    REVERSE = auto()
    HOLD = auto()


@dataclass
class V2OpenConfig:
    target_laps: int = 3
    sections_per_lap: int = 4
    lap_tape_mode: TapeMode = "corners"

    v_max: float = 0.88
    v_cruise: float = 0.85
    v_turn: float = 0.65
    v_approach: float = 0.50
    v_creep: float = 0.38
    v_reverse: float = 0.40
    accel_per_s: float = 2.50
    decel_per_s: float = 5.00

    front_gate_cm: float = 115.0
    side_gate_cm: float = 45.0
    corner_threat_cm: float = 75.0
    near_cm: float = 50.0
    danger_cm: float = 25.0
    stop_cm: float = 18.0
    peel_cm: float = 28.0
    peel_steer_deg: float = 16.0

    max_turn_deg: float = 38.0
    steer_bias_sign: float = 1.0  # +1.0 CW
    steer_bias_deg: float = 0.0
    steer_alpha: float = 0.50
    steer_alpha_turn: float = 0.85

    reverse_burst_s: float = 0.50
    reverse_max_s: float = 0.90
    back_clear_cm: float = 10.0
    reverse_cooldown_s: float = 1.50
    stall_timeout_s: float = 0.40
    stall_grace_s: float = 1.5

    timeout_s: float = 180.0
    loop_dt: float = 0.02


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
        button.wait_for_release()
    button.wait_for_press()
    print("START — starting run in 1.5s...", flush=True)
    drive.center_steering(0.3)
    time.sleep(1.5)
    return button


class V2OpenNavigator:
    def __init__(self, cfg: V2OpenConfig) -> None:
        self.cfg = cfg
        self.drive = Drive(trim_deg=0.0)
        self.encoder = Encoder(invert_sign=False)
        self.us_arr = UltrasonicArray(
            names=("front", "front_left", "front_right", "back"),
            gap_s=0.02,
            ema=0.45,
        )
        self.corner_tracker: CornerTapeTracker | None = None
        if self.cfg.lap_tape_mode == "corners":
            self.corner_tracker = CornerTapeTracker(cooldown_s=2.5, min_dist_mm=600.0)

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
        left_close = fl is not None and fl <= self.cfg.side_gate_cm
        right_close = fr is not None and fr <= self.cfg.side_gate_cm

        if right_close and not left_close:
            return -self.cfg.max_turn_deg, "TURN_L"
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
        back = _valid_cm(self.us_arr.read_one("back"))
        if back is not None and back < self.cfg.back_clear_cm:
            print(f"REVERSE ABORTED (Rear blocked back={back:.1f}cm)", flush=True)
            return False

        turn_dir = 1.0 if (fl is not None and fr is not None and fl < fr) else -1.0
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
                break
            dist = abs(self.encoder.distance_mm())
            if time.monotonic() - t0 >= self.cfg.reverse_burst_s and abs(dist - last_dist) > 5.0:
                break
            time.sleep(0.04)

        self.drive.stop()
        time.sleep(0.05)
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

            self.encoder.reset()
            self.drive.enable()
            start_time = time.monotonic()
            self.stall_grace_until = start_time + self.cfg.stall_grace_s
            self.reverse_ready_at = start_time
            self.stop_threat_count = 0
            last_log = 0.0

            def _f(v: float | None) -> str:
                return f"{v:5.1f}" if v is not None else "  ---"

            print(
                f"V2 OPEN NAVIGATOR STARTED (Trim=0.0° Neutral | v_rev=0.40) | "
                f"Target Laps={self.cfg.target_laps} | Front Gate={self.cfg.front_gate_cm:.0f}cm | Side Gate={self.cfg.side_gate_cm:.0f}cm",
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
                            f"(Total Sec={self.sections_completed}) at t={elapsed:.1f}s <<<\n",
                            flush=True,
                        )
                        if self.sections_completed % self.cfg.sections_per_lap == 0:
                            self.laps_completed += 1
                            print(
                                f"\n============================================================\n"
                                f">>> LAP {self.laps_completed}/{self.cfg.target_laps} COMPLETED at t={elapsed:.1f}s <<<\n"
                                f"============================================================\n",
                                flush=True,
                            )
                            if self.cfg.target_laps > 0 and self.laps_completed >= self.cfg.target_laps:
                                self.drive.stop()
                                print(
                                    f"============================================================\n"
                                    f"V2 OPEN MISSION COMPLETED ({self.laps_completed} laps) | Dist: {dist_now:.0f}mm | Time: {elapsed:.1f}s\n"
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

                # Emergency Reverse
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

                # Control Logic
                if fc is not None and fc <= self.cfg.danger_cm:
                    self.state = NavState.HOLD
                    target_speed = self.cfg.v_creep
                    target_steer, tag = self._determine_turn_steer(fc, fl, fr)
                elif fc is None or (fc > self.cfg.front_gate_cm and (threat is None or threat > self.cfg.corner_threat_cm)):
                    self.state = NavState.CRUISE
                    target_speed = self.cfg.v_max if (fc is None or fc > 140.0) else self.cfg.v_cruise
                    if fl is not None and fl <= self.cfg.peel_cm and (fr is None or fl < fr):
                        target_steer = self.cfg.peel_steer_deg
                        tag = "PEEL_R"
                    elif fr is not None and fr <= self.cfg.peel_cm:
                        target_steer = -self.cfg.peel_steer_deg
                        tag = "PEEL_L"
                    else:
                        target_steer = 0.0
                        tag = "CRUISE"
                else:
                    self.state = NavState.CORNER
                    target_speed = self.cfg.v_approach if fc <= self.cfg.near_cm else self.cfg.v_turn
                    target_steer, tag = self._determine_turn_steer(fc, fl, fr)

                self.speed = self._rate_limit_speed(target_speed, dt)
                alpha = self.cfg.steer_alpha_turn if self.state == NavState.CORNER else self.cfg.steer_alpha
                self.steer_deg = alpha * target_steer + (1.0 - alpha) * self.steer_deg
                steer_out = _clamp_steer(self.steer_deg)

                self.drive.steer(steer_out)
                self.drive.forward(self.speed)

                if now - last_log >= 0.12:
                    print(
                        f"[V2 OPEN] {tag:7s} st={steer_out:+5.1f}° v={self.speed:.2f} | "
                        f"C={_f(fc)} FL={_f(fl)} FR={_f(fr)} | LAPS={self.laps_completed}/{self.cfg.target_laps} "
                        f"t={now - start_time:.1f}s",
                        flush=True,
                    )
                    last_log = now

                time.sleep(dt)

        finally:
            print("Cleaning up V2 Open hardware...", flush=True)
            if self.corner_tracker is not None:
                try:
                    self.corner_tracker.stop()
                except Exception:
                    pass
            self.drive.close()
            self.encoder.close()
            self.us_arr.close()
            if button is not None:
                button.close()


def run_v2_open(cfg: V2OpenConfig | None = None, use_button: bool = True) -> None:
    nav = V2OpenNavigator(cfg or V2OpenConfig())
    nav.run(use_button=use_button)
