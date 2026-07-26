"""WRO Physical Button Mode Selector (BCM GPIO 17).

UX Flow:
  1. Centering steering to neutral 0.0°.
  2. Wait indefinitely for FIRST press on GPIO 17 (START button).
  3. Start a 2.0s listening window from the first press (0.08s debounce).
  4. If 1 press in 2.0s -> OPEN CHALLENGE
  5. If 2 presses within 2.0s -> OBSTACLE CHALLENGE (skips remaining window)
  6. Announce mode and auto-start mission standalone without laptop/SSH!
"""
from __future__ import annotations

import time
from typing import Literal

from robot import pins
from robot.drive import Drive

ModeType = Literal["open", "obstacle"]


def _center_wheels_briefly() -> None:
    """Center steering then release motor/servo pins so the mission can claim them."""
    drive = Drive(trim_deg=0.0)
    try:
        drive.enable()
        drive.stop()
        drive.center_steering(0.4)
        drive.detach_steering()
    finally:
        drive.close()
        time.sleep(0.15)


def select_mode_from_button(drive: Drive | None = None) -> ModeType:
    """Wait for GPIO 17 button press and select mode based on multi-press count.

    Motor/servo pins are released before waiting so the mission Drive() can open cleanly.
    """
    from gpiozero import Button

    print("\n============================================================", flush=True)
    print("  WRO BOOT MODE SELECTOR (PHYSICAL BUTTON GPIO 17)", flush=True)
    print("============================================================", flush=True)
    print("  PRESS 1x = OPEN CHALLENGE", flush=True)
    print("  PRESS 2x = OBSTACLE CHALLENGE", flush=True)
    print("  Listening window = 2.0s from first press", flush=True)
    print("============================================================\n", flush=True)

    # Optional external drive: center then close so pins are free for the mission.
    if drive is not None:
        try:
            drive.enable()
            drive.stop()
            drive.center_steering(0.4)
            drive.detach_steering()
        finally:
            drive.close()
            time.sleep(0.15)
    else:
        try:
            _center_wheels_briefly()
        except Exception as err:
            print(f"Steer center skipped ({err}) — still listening for START", flush=True)

    button = Button(pins.START_BUTTON, pull_up=True, bounce_time=0.08)
    try:
        if button.is_pressed:
            print("Release START button first...", flush=True)
            button.wait_for_release()

        print("READY — Waiting for first button press...", flush=True)
        button.wait_for_press()
        t_first = time.monotonic()
        press_count = 1
        print(f"  --> Press {press_count} detected! Starting 2.0s multi-press window...", flush=True)
        button.wait_for_release()

        window_end = t_first + 2.0
        while time.monotonic() < window_end:
            if button.is_pressed:
                press_count += 1
                print(f"  --> Press {press_count} detected! OBSTACLE challenge chosen.", flush=True)
                button.wait_for_release()
                break
            time.sleep(0.02)

        selected_mode: ModeType = "open" if press_count == 1 else "obstacle"

        print("\n============================================================", flush=True)
        print(f"  SELECTED MODE: {selected_mode.upper()} CHALLENGE ({press_count}x press)", flush=True)
        print("============================================================", flush=True)
        print(f"Auto-starting {selected_mode.upper()} in 1.0s... Stand clear!\n", flush=True)
        time.sleep(1.0)
        return selected_mode
    finally:
        button.close()
        time.sleep(0.1)
