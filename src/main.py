"""WRO Future Engineers 2026 — main control loop."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from control.pid import PID
from control.state_machine import MissionController, MissionState, RunMode
from vision.lane_detector import detect_lane
from vision.parking import parking_step
from vision.sign_detector import SignSide, detect_sign

if config.ENABLE_RANGING:
  from sensors.ranging import RangingSensor, fused_lateral_error


def make_drive_interface(mock: bool):
  """Arduino serial or Pi GPIO — same send_drive / stop / close API."""
  if config.DRIVE_BACKEND == "pi_gpio":
    from comms.pi_gpio_driver import PiGpioDriver

    return PiGpioDriver(
      config.PI_GPIO_MOTOR_A,
      config.PI_GPIO_MOTOR_B,
      config.PI_GPIO_SERVO,
      mock=mock,
    )
  from comms.serial_bridge import SerialBridge

  return SerialBridge(config.SERIAL_PORT, config.SERIAL_BAUD, mock=mock)


def wait_for_start_button(use_gpio: bool) -> None:
  """Block until physical start button (WRO: one press after power on)."""
  if not use_gpio or config.START_BUTTON_GPIO < 0:
    input("Press ENTER to simulate START button...")
    return
  try:
    import RPi.GPIO as GPIO

    GPIO.setmode(GPIO.BCM)
    GPIO.setup(config.START_BUTTON_GPIO, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    print("Waiting for START button...")
    while GPIO.input(config.START_BUTTON_GPIO) == GPIO.HIGH:
      time.sleep(0.05)
    time.sleep(0.3)  # debounce
  except ImportError:
    input("RPi.GPIO not available — press ENTER to start...")


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--mode", choices=["open", "obstacle"], default="open")
  parser.add_argument("--mock-serial", action="store_true")
  parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX)
  parser.add_argument("--no-gui", action="store_true")
  args = parser.parse_args()

  run_mode = RunMode.OPEN if args.mode == "open" else RunMode.OBSTACLE
  laps = config.OPEN_LAPS if run_mode == RunMode.OPEN else config.OBSTACLE_LAPS
  mission = MissionController(run_mode, laps)
  pid = PID(config.STEER_KP, config.STEER_KI, config.STEER_KD)
  bridge = make_drive_interface(mock=args.mock_serial)
  ranging = None
  if config.ENABLE_RANGING:
    ranging = RangingSensor(config.RANGING_TYPE)

  cap = cv2.VideoCapture(args.camera)
  cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
  cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

  print(f"Mode={args.mode}. Power on OK. Waiting for START...")
  wait_for_start_button(use_gpio=not args.mock_serial)
  mission.on_start_pressed()
  print("GO!")

  t0 = time.time()
  prev_t = t0
  lap_timer_start = t0
  sections_seen = 0  # TODO: replace with corner/line crossing detection

  try:
    while mission.state != MissionState.DONE:
      if time.time() - t0 > config.ROUND_TIMEOUT_SEC:
        print("Timeout")
        break

      ok, frame = cap.read()
      if not ok:
        continue

      now = time.time()
      dt = now - prev_t
      prev_t = now

      throttle = config.BASE_THROTTLE
      steer_cmd = 0.0

      if mission.state == MissionState.DRIVING:
        lane = detect_lane(frame, config.LANE_WHITE_LOW, config.LANE_WHITE_HIGH)
        range_read = ranging.read() if ranging is not None else None
        lateral_error = (
          fused_lateral_error(lane, range_read)
          if range_read is not None
          else lane.lateral_error
        )
        use_ranging = range_read is not None and range_read.confidence > 0
        if lane.confidence > 0.2 or use_ranging:
          steer_cmd = pid.update(lateral_error, dt)

        if run_mode == RunMode.OBSTACLE:
          sign = detect_sign(
            frame,
            config.SIGN_RED_LOW,
            config.SIGN_RED_HIGH,
            config.SIGN_GREEN_LOW,
            config.SIGN_GREEN_HIGH,
          )
          if sign.side == SignSide.KEEP_RIGHT:
            steer_cmd += 0.25 + 0.35 * sign.offset
          elif sign.side == SignSide.KEEP_LEFT:
            steer_cmd -= 0.25 + 0.35 * sign.offset

        # Naive lap proxy: reset every N seconds until corner detection exists
        if now - lap_timer_start > 25:
          sections_seen += 1
          lap_timer_start = now
          if sections_seen % 8 == 0:
            mission.on_lap_complete()
            print(f"Lap {mission.laps_completed}/{mission.laps_required}")

      elif mission.state == MissionState.PARKING:
        park = parking_step(frame)
        throttle = park.throttle
        steer_cmd = park.steer
        if park.throttle == 0 and park.steer == 0:
          mission.on_parked()

      steer = int(max(-config.MAX_STEER, min(config.MAX_STEER, steer_cmd * config.MAX_STEER)))
      bridge.send_drive(throttle, steer)

      if not args.no_gui:
        cv2.imshow("wro-fe", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
          break

  finally:
    bridge.stop()
    bridge.close()
    if ranging is not None:
      ranging.close()
    cap.release()
    cv2.destroyAllWindows()
    print("Stopped.")


if __name__ == "__main__":
  main()
