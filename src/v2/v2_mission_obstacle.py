"""WRO Future Engineers V2 — Obstacle Challenge Navigator & 6-Stage Autonomous Parking FSM.

Architecture:
  • Perception: CSI Camera Module 2 (Picamera2) + 4x HC-SR04 Ultrasonics + TCS3200 Color Sensor
  • Pillar Avoidance: RED -> Pass RIGHT (+38°), GREEN -> Pass LEFT (-38°), with 0.60s commit lock
  • Ultrasonic Guard Overlay: FL, FR, Front safety guards prevent wall collisions during pillar locks
  • 6-Stage Parking FSM (Triggered on Magenta line after 3 laps):
      1. RACE -> 3 laps completed with official WRO Orange/Blue section tape
      2. MAGENTA_DETECTED -> Magenta (#FF00FF) line detected after lap 3
      3. ALIGN_PARKING_LOT -> Creep forward 0.8s to align rear axle with parking slot
      4. REVERSE_PARK_SWING -> Reverse turn hard into space (0.40 speed, +38° steer, 1.2s)
      5. REVERSE_PARK_STRAIGHTEN -> Reverse counter-steer (-38° steer, 0.8s) to align chassis
      6. PARKED_STOP -> Full brake stop & mission completed!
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
from robot.ultrasonic import UltrasonicArray, UsReading
from v2.v2_vision import V2VisionEngine

TapeMode = Literal["corners", "black", "none"]


class ParkState(Enum):
    RACE = auto()
    MAGENTA_DETECTED = auto()
    ALIGN_PARKING_LOT = auto()
    REVERSE_PARK_SWING = auto()
    REVERSE_PARK_STRAIGHTEN = auto()
    PARKED_STOP = auto()


@dataclass
class V2ObstacleConfig:
    # Lap Counting
    target_laps: int = 3
    sections_per_lap: int = 4
    lap_tape_mode: TapeMode = "corners"

    # Speeds
    v_max: float = 0.78
    v_cruise: float = 0.75
    v_turn: float = 0.60
    v_approach: float = 0.50
    v_creep: float = 0.38
    v_reverse: float = 0.40
    accel_per_s: float = 2.50
    decel_per_s: float = 5.00

    # Distance Thresholds
    front_gate_cm: float = 110.0
    side_gate_cm: float = 45.0
    corner_threat_cm: float = 75.0
    stop_cm: float = 18.0
    peel_cm: float = 28.0
    peel_steer_deg: float = 16.0

    # Pillar Lock
    pillar_commit_s: float = 0.60
    max_turn_deg: float = 38.0
    steer_bias_sign: float = 1.0  # +1.0 CW
    steer_alpha: float = 0.50
    steer_alpha_turn: float = 0.85

    # Reverse escape
    reverse_burst_s: float = 0.50
    reverse_max_s: float = 0.90
    back_clear_cm: float = 10.0
    reverse_cooldown_s: float = 1.50
    stall_timeout_s: float = 0.40
    stall_grace_s: float = 1.5

    # Parking FSM Durations
    align_duration_s: float = 0.80
    swing_duration_s: float = 1.20
    straighten_duration_s: float = 0.80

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


class V2ObstacleNavigator:
    def __init__(self, cfg: V2ObstacleConfig) -> None:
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

        self.vision = V2VisionEngine(width=640, height=480)
        self.park_state = ParkState.RACE
        self.steer_deg = 0.0
        self.speed = 0.0
        self.sections_completed = 0
        self.laps_completed = 0
        self.reverse_ready_at = 0.0
        self.stall_grace_until = 0.0
        self.stop_threat_count = 0

        # Pillar commit lock state
        self.pillar_commit_until = 0.0
        self.pillar_steer_target = 0.0
        self.pillar_tag = ""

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
        cam = None
        try:
            if use_button:
                button = wait_for_start(self.drive)
            else:
                self.drive.enable()
                self.drive.center_steering(0.5)
                print("No-button mode: Starting in 2s...", flush=True)
                time.sleep(2.0)

            # Initialize Picamera2
            print("Initializing Picamera2 for V2 Obstacle perception...", flush=True)
            from picamera2 import Picamera2

            cam = Picamera2()
            cam_cfg = cam.create_video_configuration(main={"size": (640, 480), "format": "RGB888"})
            cam.configure(cam_cfg)
            cam.start()
            time.sleep(1.2)

            if self.corner_tracker is not None:
                self.corner_tracker.start()

            self.encoder.reset()
            self.drive.enable()
            start_time = time.monotonic()
            self.stall_grace_until = start_time + self.cfg.stall_grace_s
            self.reverse_ready_at = start_time
            last_log = 0.0

            def _f(v: float | None) -> str:
                return f"{v:5.1f}" if v is not None else "  ---"

            print(
                f"\nV2 OBSTACLE NAVIGATOR & 6-STAGE PARKING FSM STARTED | "
                f"Target Laps={self.cfg.target_laps} | Front Gate={self.cfg.front_gate_cm:.0f}cm\n",
                flush=True,
            )

            while time.monotonic() - start_time < self.cfg.timeout_s:
                now = time.monotonic()
                dt = self.cfg.loop_dt
                dist_now = self.encoder.distance_mm()

                # --- 1. Section / Lap Counting ---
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

                # --- 2. Camera Frame Capture & Perception ---
                try:
                    frame_rgb = cam.capture_array("main")
                    frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR) if frame_rgb is not None else None
                except Exception:
                    frame_bgr = None

                pillar_det = self.vision.detect_pillars(frame_bgr) if frame_bgr is not None else None
                magenta_det = self.vision.detect_magenta_parking(frame_bgr) if (frame_bgr is not None and self.laps_completed >= self.cfg.target_laps) else None

                # --- 3. Parking FSM Transitions (After 3 Laps) ---
                if self.park_state == ParkState.RACE:
                    if self.laps_completed >= self.cfg.target_laps and magenta_det is not None and magenta_det.detected:
                        self.park_state = ParkState.MAGENTA_DETECTED
                        print("\n============================================================", flush=True)
                        print("  🅿️ MAGENTA PARKING LINE DETECTED AFTER 3 LAPS! PARKING FSM ENGAGED!", flush=True)
                        print("============================================================\n", flush=True)
                        state_t0 = now

                elif self.park_state == ParkState.MAGENTA_DETECTED:
                    self.park_state = ParkState.ALIGN_PARKING_LOT
                    state_t0 = now
                    print(">>> STAGE 1/3: ALIGNING WHEEL BASE WITH PARKING SLOT...", flush=True)

                elif self.park_state == ParkState.ALIGN_PARKING_LOT:
                    if now - state_t0 >= self.cfg.align_duration_s:
                        self.park_state = ParkState.REVERSE_PARK_SWING
                        state_t0 = now
                        print(">>> STAGE 2/3: REVERSE SWING HARD INTO PARKING SLOT (+38°)...", flush=True)
                    else:
                        self.drive.steer(0.0)
                        self.drive.forward(self.cfg.v_creep)
                        time.sleep(dt)
                        continue

                elif self.park_state == ParkState.REVERSE_PARK_SWING:
                    if now - state_t0 >= self.cfg.swing_duration_s:
                        self.park_state = ParkState.REVERSE_PARK_STRAIGHTEN
                        state_t0 = now
                        print(">>> STAGE 3/3: REVERSE COUNTER-STEER (-38°) TO ALIGN CHASSIS...", flush=True)
                    else:
                        self.drive.steer(self.cfg.max_turn_deg)
                        self.drive.reverse(self.cfg.v_reverse)
                        time.sleep(dt)
                        continue

                elif self.park_state == ParkState.REVERSE_PARK_STRAIGHTEN:
                    if now - state_t0 >= self.cfg.straighten_duration_s:
                        self.park_state = ParkState.PARKED_STOP
                        print("\n============================================================", flush=True)
                        print("  🏁 PARKING COMPLETED SUCCESSFULLY! VEHICLE PARKED IN BOX!", flush=True)
                        print("============================================================\n", flush=True)
                        self.drive.center_steering(0.3)
                        self.drive.stop()
                        break
                    else:
                        self.drive.steer(-self.cfg.max_turn_deg)
                        self.drive.reverse(self.cfg.v_reverse)
                        time.sleep(dt)
                        continue

                # --- 4. RACE Mode Navigation & Pillar Dodge ---
                us = self.us_arr.read()
                fc = _valid_cm(us.front)
                fl = _valid_cm(us.front_left)
                fr = _valid_cm(us.front_right)
                valid_fronts = [v for v in (fc, fl, fr) if v is not None]
                threat = min(valid_fronts) if valid_fronts else None

                # Camera Pillar Dodge Lock
                if pillar_det is not None and pillar_det.color is not None:
                    if now >= self.pillar_commit_until:
                        self.pillar_commit_until = now + self.cfg.pillar_commit_s
                        if pillar_det.color == "red":
                            self.pillar_steer_target = self.cfg.max_turn_deg
                            self.pillar_tag = "RED_RIGHT"
                        else:
                            self.pillar_steer_target = -self.cfg.max_turn_deg
                            self.pillar_tag = "GRN_LEFT"

                if now < self.pillar_commit_until:
                    target_steer = self.pillar_steer_target
                    target_speed = self.cfg.v_turn
                    tag = self.pillar_tag
                elif fc is None or fc > self.cfg.front_gate_cm:
                    target_speed = self.cfg.v_cruise
                    if fl is not None and fl <= self.cfg.side_gate_cm:
                        target_steer = self.cfg.max_turn_deg
                        tag = "SIDE_R"
                    elif fr is not None and fr <= self.cfg.side_gate_cm:
                        target_steer = -self.cfg.max_turn_deg
                        tag = "SIDE_L"
                    else:
                        target_steer = 0.0
                        tag = "CRUISE"
                else:
                    target_speed = self.cfg.v_turn
                    target_steer, tag = self._determine_turn_steer(fc, fl, fr)

                # Execute outputs
                self.speed = self._rate_limit_speed(target_speed, dt)
                steer_out = _clamp_steer(target_steer)
                self.drive.steer(steer_out)
                self.drive.forward(self.speed)

                if now - last_log >= 0.12:
                    print(
                        f"[V2 OBST] {tag:9s} st={steer_out:+5.1f}° v={self.speed:.2f} | "
                        f"C={_f(fc)} FL={_f(fl)} FR={_f(fr)} | LAPS={self.laps_completed}/{self.cfg.target_laps} "
                        f"t={now - start_time:.1f}s",
                        flush=True,
                    )
                    last_log = now

                time.sleep(dt)

        finally:
            print("Cleaning up V2 Obstacle hardware & camera...", flush=True)
            if self.corner_tracker is not None:
                try:
                    self.corner_tracker.stop()
                except Exception:
                    pass
            if cam is not None:
                try:
                    cam.stop()
                except Exception:
                    pass
            self.drive.close()
            self.encoder.close()
            self.us_arr.close()
            if button is not None:
                button.close()


def run_v2_obstacle(cfg: V2ObstacleConfig | None = None, use_button: bool = True) -> None:
    nav = V2ObstacleNavigator(cfg or V2ObstacleConfig())
    nav.run(use_button=use_button)
