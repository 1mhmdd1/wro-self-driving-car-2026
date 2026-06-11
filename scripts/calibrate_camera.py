"""Interactive HSV calibration for lane white and sign colors."""

import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import config  # noqa: E402


def nothing(_):
    pass


def main():
    cap = cv2.VideoCapture(0)
    cv2.namedWindow("calibrate")
    for name, default in [
        ("L-H", config.LANE_WHITE_LOW[0]),
        ("L-S", config.LANE_WHITE_LOW[1]),
        ("L-V", config.LANE_WHITE_LOW[2]),
        ("H-H", config.LANE_WHITE_HIGH[0]),
        ("H-S", config.LANE_WHITE_HIGH[1]),
        ("H-V", config.LANE_WHITE_HIGH[2]),
    ]:
        cv2.createTrackbar(name, "calibrate", default, 255, nothing)

    print("Adjust sliders; press q to quit. Copy values into config.py")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        lh = cv2.getTrackbarPos("L-H", "calibrate")
        ls = cv2.getTrackbarPos("L-S", "calibrate")
        lv = cv2.getTrackbarPos("L-V", "calibrate")
        hh = cv2.getTrackbarPos("H-H", "calibrate")
        hs = cv2.getTrackbarPos("H-S", "calibrate")
        hv = cv2.getTrackbarPos("H-V", "calibrate")
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array([lh, ls, lv]), np.array([hh, hs, hv]))
        cv2.imshow("calibrate", np.hstack([frame, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)]))
        if cv2.waitKey(1) & 0xFF == ord("q"):
            print(f"LANE_WHITE_LOW = ({lh}, {ls}, {lv})")
            print(f"LANE_WHITE_HIGH = ({hh}, {hs}, {hv})")
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
