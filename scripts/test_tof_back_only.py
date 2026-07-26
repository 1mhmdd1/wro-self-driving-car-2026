#!/usr/bin/env python3
"""Back ToF only — 10s live distance test."""
from __future__ import annotations

import subprocess
import time

from gpiozero import DigitalOutputDevice

XSHUT_LEFT = 19
XSHUT_BACK = 22
XSHUT_RIGHT = 27
ADDR_BACK = 0x31
VL53_I2C_SLAVE = 0x8A
DURATION_S = 10.0


def smbus():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus
    return SMBus(1)


def present(bus, addr: int) -> bool:
    try:
        bus.write_quick(addr)
        return True
    except OSError:
        return False


def set_addr(bus, old: int, new: int) -> None:
    bus.write_byte_data(old, VL53_I2C_SLAVE, new & 0x7F)
    time.sleep(0.08)


def init_back(xleft, xback, xright) -> int:
    bus = smbus()
    try:
        xleft.off()
        xback.off()
        xright.off()
        time.sleep(0.15)

        # Bring up right first and move off 0x29, then back -> 0x31, left stays unused off
        # or: only enable back after parking others away from 0x29
        xright.on()
        time.sleep(0.1)
        if present(bus, 0x29):
            set_addr(bus, 0x29, 0x30)

        xback.on()
        time.sleep(0.1)
        if present(bus, 0x29):
            set_addr(bus, 0x29, ADDR_BACK)

        if not present(bus, ADDR_BACK):
            raise RuntimeError("back ToF not at 0x31")
        print(f"back ToF ready @ 0x{ADDR_BACK:02X}", flush=True)
        return ADDR_BACK
    finally:
        bus.close()


def main() -> None:
    print("=" * 52, flush=True)
    print("  BACK ToF ONLY — 10 seconds", flush=True)
    print("  Wave hand / put object at known distance", flush=True)
    print("=" * 52, flush=True)

    xleft = DigitalOutputDevice(XSHUT_LEFT, initial_value=False)
    xback = DigitalOutputDevice(XSHUT_BACK, initial_value=False)
    xright = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)

    try:
        addr = init_back(xleft, xback, xright)
        print(subprocess.check_output(["/usr/sbin/i2cdetect", "-y", "1"], text=True), flush=True)

        import board
        import adafruit_vl53l0x

        sensor = adafruit_vl53l0x.VL53L0X(board.I2C(), address=addr)
        # Longer timing budget = usually more accurate (default ~33ms)
        try:
            sensor.measurement_timing_budget = 100000  # 100 ms
            print("timing budget = 100 ms (more accurate)", flush=True)
        except Exception as exc:
            print(f"timing budget set skipped: {exc}", flush=True)

        t0 = time.time()
        n = 0
        vals: list[int] = []
        while time.time() - t0 < DURATION_S:
            n += 1
            mm = int(sensor.range)
            if 0 < mm < 8000:
                vals.append(mm)
            bar = "#" * max(0, min(40, max(0, mm) // 20)) if mm < 8000 else ""
            note = "OUT_OF_RANGE" if mm >= 8000 else ""
            print(f"[back] {n:02d}  {mm:4d} mm  {bar} {note}", flush=True)
            time.sleep(0.25)

        good = [v for v in vals if v < 8000]
        if good:
            avg = sum(good) / len(good)
            print(
                f"\nBACK summary: n={len(good)}  "
                f"min={min(good)}  max={max(good)}  avg={avg:.0f} mm",
                flush=True,
            )
        else:
            print("\nBACK summary: no in-range samples", flush=True)
    finally:
        xleft.close()
        xback.close()
        xright.close()


if __name__ == "__main__":
    main()
