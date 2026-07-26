"""Verified BCM GPIO map for the Pi-only breadboard car.

Current hardware ultrasonics: front, front_left, front_right, back only.
Side left/right US and MPU-6050 have been removed from the car.
"""

# Drive (TB6612 channel A + MG996)
PWMA = 12
AIN1 = 5
AIN2 = 6
STBY = 13
SERVO = 18

# Start (active-low, pull-up)
START_BUTTON = 17

# Encoder (25GA-370)
ENC_A = 16
ENC_B = 20

# Ultrasonics HC-SR04 (BCM) — 4 modules in use
# Front center | front left (~10° out) | front right (~10° out) | back
US_FRONT_TRIG = 23
US_FRONT_ECHO = 24
US_FRONT_LEFT_TRIG = 19
US_FRONT_LEFT_ECHO = 26
US_FRONT_RIGHT_TRIG = 15
US_FRONT_RIGHT_ECHO = 8
US_LEFT_TRIG = 22   # freed — side US removed
US_LEFT_ECHO = 7    # freed
US_RIGHT_TRIG = 9   # freed — side US removed
US_RIGHT_ECHO = 10  # freed
US_BACK_TRIG = 11
US_BACK_ECHO = 14

# Back-compat aliases (front center)
US_TRIG = US_FRONT_TRIG
US_ECHO = US_FRONT_ECHO

# Named map — Open Challenge should only open front trio + back
US_SENSORS = {
    "front": (US_FRONT_TRIG, US_FRONT_ECHO),
    "front_left": (US_FRONT_LEFT_TRIG, US_FRONT_LEFT_ECHO),
    "front_right": (US_FRONT_RIGHT_TRIG, US_FRONT_RIGHT_ECHO),
    "left": (US_LEFT_TRIG, US_LEFT_ECHO),  # removed from car
    "right": (US_RIGHT_TRIG, US_RIGHT_ECHO),  # removed from car
    "back": (US_BACK_TRIG, US_BACK_ECHO),
}

US_SENSORS_ACTIVE = {
    "front": US_SENSORS["front"],
    "front_left": US_SENSORS["front_left"],
    "front_right": US_SENSORS["front_right"],
    "back": US_SENSORS["back"],
}

# TCS3200 floor color — 20% scale hardwired
TCS_S2 = 21
TCS_S3 = 27
TCS_OUT = 25

# Mechanical / calibration
WHEEL_DIAMETER_MM = 65.0
PULSES_PER_REV = 220.0
STEER_TRIM_DEG = 0.0           # 0.0° Neutral straight driving (NO DEFAULT TRIM LEAN)
MAX_STEER_DEG = 38.0
STEER_INVERT = False          # Invert servo angle direction if mechanical linkage is reversed
US_OFFSET_CM = 2.5
