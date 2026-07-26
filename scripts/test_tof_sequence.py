#!/usr/bin/env python3
"""Separate ToF tests: left → back → right, 10 seconds each with live mm."""
from __future__ import annotations

import subprocess
import sys
import time

from gpiozero import DigitalOutputDevice

I2C_BUS = 1
DURATION_S = 10.0

XSHUT_LEFT = 19
XSHUT_BACK = 22
XSHUT_RIGHT = 27

ADDR_LEFT = 0x29
ADDR_BACK = 0x31
ADDR_RIGHT = 0x30

VL53_I2C_SLAVE = 0x8A


def smbus():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus
    return SMBus(I2C_BUS)


def present(bus, addr: int) -> bool:
    try:
        bus.write_quick(addr)
        return True
    except OSError:
        return False


def set_tof_address(bus, old: int, new: int) -> None:
    bus.write_byte_data(old, VL53_I2C_SLAVE, new & 0x7F)
    time.sleep(0.08)


def open_sensor(addr: int):
    import board
    import adafruit_vl53l0x

    i2c = board.I2C()
    return adafruit_vl53l0x.VL53L0X(i2c, address=addr)


def init_all(xleft, xback, xright) -> dict[str, int]:
    mapping: dict[str, int] = {}
    bus = smbus()
    try:
        for pin in (xleft, xback, xright):
            pin.off()
        time.sleep(0.15)

        # Sensors that keep 0x29 must be last.
        plan = (
            ("right", xright, ADDR_RIGHT),
            ("back", xback, ADDR_BACK),
            ("left", xleft, ADDR_LEFT),
        )
        for name, pin, final_addr in plan:
            pin.on()
            time.sleep(0.12)
            if not present(bus, 0x29):
                print(f"FAIL: {name} did not appear at 0x29", flush=True)
                continue
            if final_addr != 0x29:
                set_tof_address(bus, 0x29, final_addr)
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


def run_one(name: str, addr: int, seconds: float) -> None:
    print("\n" + "=" * 52, flush=True)
    print(f"  TEST {name.upper()} ToF  @ 0x{addr:02X}  for {seconds:.0f}s", flush=True)
    print("  Wave your hand in front of THIS sensor now", flush=True)
    print("=" * 52, flush=True)
    try:
        sensor = open_sensor(addr)
    except Exception as exc:
        print(f"FAIL open {name}: {exc}", flush=True)
        return

    t0 = time.time()
    n = 0
    ok = 0
    while time.time() - t0 < seconds:
        n += 1
        try:
            mm = int(sensor.range)
            ok += 1
            bar = "#" * max(0, min(40, mm // 20))
            print(f"[{name:5s}] {n:02d}  {mm:4d} mm  {bar}", flush=True)
        except Exception as exc:
            print(f"[{name:5s}] {n:02d}  READ ERR: {exc}", flush=True)
        time.sleep(0.35)
    print(f"--- {name.upper()} done: {ok}/{n} good samples ---", flush=True)


def main() -> None:
    duration = float(sys.argv[1]) if len(sys.argv) > 1 else DURATION_S
    print("ToF sequential test: LEFT -> BACK -> RIGHT", flush=True)
    print(f"XSHUT L={XSHUT_LEFT} B={XSHUT_BACK} R={XSHUT_RIGHT}", flush=True)
    print(subprocess.check_output(["/usr/sbin/i2cdetect", "-y", "1"], text=True), flush=True)

    xleft = DigitalOutputDevice(XSHUT_LEFT, initial_value=False)
    xback = DigitalOutputDevice(XSHUT_BACK, initial_value=False)
    xright = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)

    try:
        mapping = init_all(xleft, xback, xright)
        print("\nI2C after init:", flush=True)
        print(subprocess.check_output(["/usr/sbin/i2cdetect", "-y", "1"], text=True), flush=True)

        for name, _addr in (
            ("left", ADDR_LEFT),
            ("back", ADDR_BACK),
            ("right", ADDR_RIGHT),
        ):
            if name not in mapping:
                print(f"\nSKIP {name}", flush=True)
                continue
            run_one(name, mapping[name], duration)
            time.sleep(0.5)

        print("\nALL ToF TESTS FINISHED", flush=True)
    finally:
        xleft.close()
        xback.close()
        xright.close()


if __name__ == "__main__":
    main()
