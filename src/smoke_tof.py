"""Quick ToF smoke test — run on the Pi."""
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
    print("--- sampling 10s ---", flush=True)
    t0 = time.monotonic()
    n = 0
    while time.monotonic() - t0 < 10:
        r = t.read()
        n += 1
        print(
            f"#{n} L={r.left_mm} B={r.back_mm} R={r.right_mm} err={r.lateral_error}",
            flush=True,
        )
        time.sleep(0.25)
    t.close()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
