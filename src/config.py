"""Tunable parameters — document changes in engineering journal."""

# Drive backend: "arduino" (team default: Pi 3B+ + Nano) or "pi_gpio" (Pi-only)
DRIVE_BACKEND = "arduino"
SERIAL_PORT = "/dev/ttyACM0"  # Windows: "COM3"
SERIAL_BAUD = 115200

# Pi GPIO motor pins (when DRIVE_BACKEND = "pi_gpio") — BCM numbering
PI_GPIO_MOTOR_A = (12, 13)  # TB6612 AIN1, AIN2
PI_GPIO_MOTOR_B = (5, 6)    # TB6612 BIN1, BIN2
PI_GPIO_SERVO = 18

# Camera
CAMERA_INDEX = 0  # Pi: use picamera2 wrapper later
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Lane detection (HSV) — calibrate on your mat
LANE_WHITE_LOW = (0, 0, 180)
LANE_WHITE_HIGH = (180, 60, 255)

# WRO sign colors (RGB from rules → tune in HSV on device)
SIGN_RED_LOW = (0, 120, 80)
SIGN_RED_HIGH = (10, 255, 255)
SIGN_GREEN_LOW = (40, 80, 80)
SIGN_GREEN_HIGH = (85, 255, 255)

# Control
STEER_KP = 0.9
STEER_KI = 0.0
STEER_KD = 0.15
BASE_THROTTLE = 35  # 0-100 forward command magnitude
MAX_STEER = 30

# GPIO (BCM) — Raspberry Pi start button; -1 to disable
START_BUTTON_GPIO = 17

# Optional ranging (VL53L0X side sensors or 2D LiDAR) — off until hardware added
ENABLE_RANGING = False
RANGING_TYPE = "none"  # "tof" | "lidar" | "none"
# Target corridor half-width (mm) for Open Challenge fusion
CORRIDOR_HALF_WIDTH_MM = 500  # 1000 mm track → 500; 600 mm → 300

# Challenge
OPEN_LAPS = 3
OBSTACLE_LAPS = 3
ROUND_TIMEOUT_SEC = 180
