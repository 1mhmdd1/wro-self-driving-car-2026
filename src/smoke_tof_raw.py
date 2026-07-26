"""Print raw VL53 ranges to distinguish OOR vs I2C fail."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from robot.tof import ToFArray


def main() -> None:
    t = ToFArray()
    print("--- raw 8 samples ---", flush=True)
    for i in range(8):
        parts = []
        for name in ("left", "back", "right"):
            sensor = t._sensors.get(name)
            if sensor is None:
                parts.append(f"{name}=MISSING")
                continue
            try:
                raw = int(sensor.range)
                parts.append(f"{name}={raw}")
            except Exception as exc:  # noqa: BLE001
                parts.append(f"{name}=ERR:{exc}")
        print(f"#{i+1} " + " ".join(parts), flush=True)
        time.sleep(0.3)
    t.close()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
