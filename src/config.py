"""Tunable parameters — document changes in engineering journal.

Pi-only breadboard is the active competition stack (see robot/pins.py).
"""

# Drive backend: "pi_gpio" = competition vehicle. "arduino" = legacy only.
DRIVE_BACKEND = "pi_gpio"
SERIAL_PORT = "/dev/ttyACM0"
SERIAL_BAUD = 115200

# Pi GPIO — TB6612 A + servo (BCM). Full map: src/robot/pins.py
PI_GPIO_PWMA = 12
PI_GPIO_AIN1 = 5
PI_GPIO_AIN2 = 6
PI_GPIO_STBY = 13
PI_GPIO_SERVO = 18
# Legacy tuple names kept for older Serial/PiGpioDriver code paths
PI_GPIO_MOTOR_A = (12, 5)  # PWMA, AIN1 — prefer robot.drive.Drive
PI_GPIO_MOTOR_B = (6, 13)  # AIN2, STBY

# Sensors
START_BUTTON_GPIO = 17
ENC_A = 16
ENC_B = 20
US_TRIG = 23
US_ECHO = 24
XSHUT_LEFT = 19
XSHUT_BACK = 4
XSHUT_RIGHT = 8
TCS_S2 = 21
TCS_S3 = 27
TCS_OUT = 25

# Camera
CAMERA_INDEX = 0
FRAME_WIDTH = 320
FRAME_HEIGHT = 240

# Lane / signs (HSV) — obstacle runner uses adaptive black-tape + HSV pillars
LANE_WHITE_LOW = (0, 0, 180)
LANE_WHITE_HIGH = (180, 60, 255)
SIGN_RED_LOW = (0, 120, 80)
SIGN_RED_HIGH = (10, 255, 255)
SIGN_GREEN_LOW = (40, 80, 80)
SIGN_GREEN_HIGH = (85, 255, 255)

# Control (legacy PID main.py); obstacle mission uses robot/mission.py gains
STEER_KP = 0.9
STEER_KI = 0.0
STEER_KD = 0.15
BASE_THROTTLE = 55
MAX_STEER = 38
STEER_TRIM = 6

ENABLE_RANGING = True
RANGING_TYPE = "tof"
CORRIDOR_HALF_WIDTH_MM = 500
TOF_OFFSET_MM = 35

OPEN_LAPS = 3
OBSTACLE_LAPS = 3
ROUND_TIMEOUT_SEC = 180
