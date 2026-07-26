#!/usr/bin/env python3
"""ToF offset verify on all sides: LEFT → BACK → RIGHT, 30s each, OFFSET=35mm."""
from __future__ import annotations

import subprocess
import time

from gpiozero import DigitalOutputDevice

XSHUT_LEFT = 19
XSHUT_BACK = 22
XSHUT_RIGHT = 27

ADDR_LEFT = 0x29
ADDR_BACK = 0x31
ADDR_RIGHT = 0x30

VL53_I2C_SLAVE = 0x8A
DURATION_S = 30.0
OFFSET_MM = 35
PAUSE_BETWEEN_S = 2.0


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


def init_all(xleft, xback, xright) -> dict[str, int]:
    mapping: dict[str, int] = {}
    bus = smbus()
    try:
        for pin in (xleft, xback, xright):
            pin.off()
        time.sleep(0.15)

        plan = (
            ("right", xright, ADDR_RIGHT),
            ("back", xback, ADDR_BACK),
            ("left", xleft, ADDR_LEFT),
        )
        for name, pin, final_addr in plan:
            pin.on()
            time.sleep(0.12)
            if not present(bus, 0x29):
                print(f"FAIL: {name} missing at 0x29", flush=True)
                continue
            if final_addr != 0x29:
                set_addr(bus, 0x29, final_addr)
                time.sleep(0.1)
                if present(bus, final_addr):
                    mapping[name] = final_addr
                    print(f"init {name} -> 0x{final_addr:02X}", flush=True)
                else:
                    print(f"FAIL: {name} address change", flush=True)
            else:
                mapping[name] = 0x29
                print(f"init {name} -> 0x29", flush=True)
    finally:
        bus.close()
    return mapping


def run_side(name: str, addr: int) -> None:
    print("\n" + "=" * 60, flush=True)
    print(f"  {name.upper()} ToF VERIFY — {DURATION_S:.0f}s  @ 0x{addr:02X}", flush=True)
    print(f"  OFFSET = {OFFSET_MM} mm", flush=True)
    print(f"  Cover the {name.upper()} sensor with your palm (corr~0),", flush=True)
    print("  then hold ~100 mm if you want.", flush=True)
    print("=" * 60, flush=True)

    import board
    import adafruit_vl53l0x

    sensor = adafruit_vl53l0x.VL53L0X(board.I2C(), address=addr)
    try:
        sensor.measurement_timing_budget = 100000
    except Exception:
        pass

    t0 = time.time()
    n = 0
    corrected: list[int] = []
    while time.time() - t0 < DURATION_S:
        n += 1
        raw = int(sensor.range)
        if raw >= 8000:
            print(f"[{name:5s}] {n:02d}  raw={raw:4d}  corr=----  OUT_OF_RANGE", flush=True)
        else:
            corr = max(0, raw - OFFSET_MM)
            corrected.append(corr)
            tag = "TOUCH?" if corr <= 5 else ""
            print(
                f"[{name:5s}] {n:02d}  raw={raw:4d} mm  corr={corr:4d} mm  {tag}",
                flush=True,
            )
        time.sleep(0.25)

    if corrected:
        touch = sum(1 for v in corrected if v <= 5)
        print(
            f"\n{name.upper()} SUMMARY: n={len(corrected)}  "
            f"min={min(corrected)}  max={max(corrected)}  "
            f"avg={sum(corrected)/len(corrected):.0f} mm  "
            f"touch(corr<=5)={touch}",
            flush=True,
        )
    else:
        print(f"\n{name.upper()} SUMMARY: no in-range samples", flush=True)


def main() -> None:
    print("ALL-SIDES ToF VERIFY: LEFT -> BACK -> RIGHT", flush=True)
    print(f"OFFSET={OFFSET_MM} mm, {DURATION_S:.0f}s each", flush=True)

    xleft = DigitalOutputDevice(XSHUT_LEFT, initial_value=False)
    xback = DigitalOutputDevice(XSHUT_BACK, initial_value=False)
    xright = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)

    try:
        mapping = init_all(xleft, xback, xright)
        print("\nI2C after init:", flush=True)
        print(subprocess.check_output(["/usr/sbin/i2cdetect", "-y", "1"], text=True), flush=True)

        for name in ("left", "back", "right"):
            if name not in mapping:
                print(f"SKIP {name}", flush=True)
                continue
            run_side(name, mapping[name])
            time.sleep(PAUSE_BETWEEN_S)

        print("\nALL SIDES DONE", flush=True)
    finally:
        xleft.close()
        xback.close()
        xright.close()


if __name__ == "__main__":
    main()
