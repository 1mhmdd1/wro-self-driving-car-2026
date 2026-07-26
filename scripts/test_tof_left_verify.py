#!/usr/bin/env python3
"""Left ToF verify: raw vs offset-corrected (OFFSET=35mm), 30s."""
from __future__ import annotations

import subprocess
import time

from gpiozero import DigitalOutputDevice

XSHUT_LEFT = 19
XSHUT_BACK = 22
XSHUT_RIGHT = 27
ADDR_LEFT = 0x29
VL53_I2C_SLAVE = 0x8A
DURATION_S = 30.0
OFFSET_MM = 35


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


def init_left(xleft, xback, xright) -> int:
    """Enable sensors so left keeps 0x29 (others moved off first)."""
    bus = smbus()
    try:
        xleft.off()
        xback.off()
        xright.off()
        time.sleep(0.15)

        xright.on()
        time.sleep(0.1)
        if present(bus, 0x29):
            set_addr(bus, 0x29, 0x30)

        xback.on()
        time.sleep(0.1)
        if present(bus, 0x29):
            set_addr(bus, 0x29, 0x31)

        xleft.on()
        time.sleep(0.1)
        if not present(bus, ADDR_LEFT):
            raise RuntimeError("left ToF not at 0x29")
        print(f"left ToF ready @ 0x{ADDR_LEFT:02X}", flush=True)
        return ADDR_LEFT
    finally:
        bus.close()


def main() -> None:
    print("=" * 60, flush=True)
    print("  LEFT ToF VERIFY — 30s", flush=True)
    print(f"  OFFSET = {OFFSET_MM} mm  (corrected = raw - offset, min 0)", flush=True)
    print("  1) Cover LEFT sensor with palm (expect corrected ~0)", flush=True)
    print("  2) Then hold at ~100 mm with a ruler if you can", flush=True)
    print("=" * 60, flush=True)

    xleft = DigitalOutputDevice(XSHUT_LEFT, initial_value=False)
    xback = DigitalOutputDevice(XSHUT_BACK, initial_value=False)
    xright = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)

    try:
        addr = init_left(xleft, xback, xright)
        print(subprocess.check_output(["/usr/sbin/i2cdetect", "-y", "1"], text=True), flush=True)

        import board
        import adafruit_vl53l0x

        sensor = adafruit_vl53l0x.VL53L0X(board.I2C(), address=addr)
        try:
            sensor.measurement_timing_budget = 100000
        except Exception:
            pass

        t0 = time.time()
        n = 0
        corrected_vals: list[int] = []
        while time.time() - t0 < DURATION_S:
            n += 1
            raw = int(sensor.range)
            if raw >= 8000:
                print(f"[left] {n:02d}  raw={raw:4d}  corr=----  OUT_OF_RANGE", flush=True)
            else:
                corr = max(0, raw - OFFSET_MM)
                corrected_vals.append(corr)
                tag = "TOUCH?" if corr <= 5 else ""
                print(
                    f"[left] {n:02d}  raw={raw:4d} mm  corr={corr:4d} mm  {tag}",
                    flush=True,
                )
            time.sleep(0.25)

        if corrected_vals:
            print(
                f"\nSUMMARY (corrected): n={len(corrected_vals)}  "
                f"min={min(corrected_vals)}  max={max(corrected_vals)}  "
                f"avg={sum(corrected_vals)/len(corrected_vals):.0f} mm",
                flush=True,
            )
            near = sum(1 for v in corrected_vals if v <= 5)
            print(f"samples with corr<=5 mm (touch): {near}", flush=True)
        else:
            print("\nSUMMARY: no in-range samples", flush=True)
    finally:
        xleft.close()
        xback.close()
        xright.close()


if __name__ == "__main__":
    main()
