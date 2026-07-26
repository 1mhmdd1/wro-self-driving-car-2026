#!/usr/bin/env python3
"""Test MPU-6050 + left/back/right VL53L0X (XSHUT: 19/22/27)."""
from __future__ import annotations

import subprocess
import time

from gpiozero import DigitalOutputDevice

I2C_BUS = 1
MPU_ADDR = 0x68

# XSHUT pins (GPIO 4 is taken elsewhere)
XSHUT_LEFT = 19   # physical 35 → keep 0x29
XSHUT_BACK = 22   # physical 15 → set 0x31
XSHUT_RIGHT = 27  # physical 13 → set 0x30

ADDR_LEFT = 0x29
ADDR_BACK = 0x31
ADDR_RIGHT = 0x30

PWR_MGMT_1 = 0x6B
ACCEL_XOUT_H = 0x3B
VL53_SOFT_RESET = 0x00
VL53_I2C_SLAVE = 0x8A


def i2c_scan() -> str:
    return subprocess.check_output(
        ["/usr/sbin/i2cdetect", "-y", str(I2C_BUS)], text=True, errors="ignore"
    )


def smbus():
    try:
        from smbus2 import SMBus
    except ImportError:
        from smbus import SMBus
    return SMBus(I2C_BUS)


def read_i16(bus, addr: int, reg: int) -> int:
    high = bus.read_byte_data(addr, reg)
    low = bus.read_byte_data(addr, reg + 1)
    value = (high << 8) | low
    return value - 65536 if value >= 32768 else value


def present(bus, addr: int) -> bool:
    try:
        bus.write_quick(addr)
        return True
    except OSError:
        return False


def set_tof_address(bus, old: int, new: int) -> None:
    # VL53L0X: write new 7-bit address to register 0x8A
    bus.write_byte_data(old, VL53_I2C_SLAVE, new)
    time.sleep(0.05)


def _init_tofs_safe(xleft, xback, xright) -> dict[str, int]:
    """
    Reliable VL53 multi-sensor init:
      all off → enable sensor → move it off 0x29 if needed → next.
    Sensors that keep 0x29 must be enabled LAST.
    """
    mapping: dict[str, int] = {}
    bus = smbus()
    try:
        for pin in (xleft, xback, xright):
            pin.off()
        time.sleep(0.15)

        # Right and back first (leave default), then left keeps 0x29.
        plan = (
            ("right", xright, ADDR_RIGHT),
            ("back", xback, ADDR_BACK),
            ("left", xleft, ADDR_LEFT),
        )

        for name, pin, final_addr in plan:
            pin.on()
            time.sleep(0.12)
            if not present(bus, 0x29):
                print(f"FAIL: {name} ToF did not appear at 0x29", flush=True)
                continue
            if final_addr != 0x29:
                set_tof_address(bus, 0x29, final_addr)
                time.sleep(0.1)
                if present(bus, final_addr) and not present(bus, 0x29):
                    mapping[name] = final_addr
                    print(f"{name} ToF @ 0x{final_addr:02X}", flush=True)
                elif present(bus, final_addr):
                    mapping[name] = final_addr
                    print(f"{name} ToF @ 0x{final_addr:02X} (0x29 still visible)", flush=True)
                else:
                    print(f"FAIL: {name} ToF address change to 0x{final_addr:02X}", flush=True)
            else:
                mapping[name] = 0x29
                print(f"{name} ToF @ 0x29", flush=True)
    finally:
        bus.close()
    return mapping


def test_mpu() -> bool:
    bus = smbus()
    try:
        if not present(bus, MPU_ADDR):
            print("FAIL: MPU not at 0x68", flush=True)
            return False
        bus.write_byte_data(MPU_ADDR, PWR_MGMT_1, 0)
        time.sleep(0.1)
        print("MPU-6050 OK — sample readings:", flush=True)
        for i in range(5):
            ax = read_i16(bus, MPU_ADDR, ACCEL_XOUT_H) / 16384.0
            ay = read_i16(bus, MPU_ADDR, ACCEL_XOUT_H + 2) / 16384.0
            az = read_i16(bus, MPU_ADDR, ACCEL_XOUT_H + 4) / 16384.0
            gz = read_i16(bus, MPU_ADDR, ACCEL_XOUT_H + 12) / 131.0
            print(f"  {i+1}: ax={ax:+.2f} ay={ay:+.2f} az={az:+.2f} gz={gz:+6.1f}", flush=True)
            time.sleep(0.15)
        return True
    except OSError as exc:
        print(f"FAIL: MPU read error: {exc}", flush=True)
        return False
    finally:
        bus.close()


def read_tof_mm(addr: int) -> int | None:
    """Prefer Adafruit driver; fall back to presence-only."""
    try:
        import board
        import busio
        import adafruit_vl53l0x

        i2c = busio.I2C(board.SCL, board.SDA)
        sensor = adafruit_vl53l0x.VL53L0X(i2c, address=addr)
        return int(sensor.range)
    except Exception as exc:
        print(f"  distance driver issue @0x{addr:02X}: {exc}", flush=True)
        return None


def main() -> None:
    print("=== SENSOR TEST: MPU + Left/Back/Right ToF ===", flush=True)
    print(f"XSHUT left={XSHUT_LEFT} back={XSHUT_BACK} right={XSHUT_RIGHT}", flush=True)

    xleft = DigitalOutputDevice(XSHUT_LEFT, initial_value=False)
    xback = DigitalOutputDevice(XSHUT_BACK, initial_value=False)
    xright = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)

    try:
        print("\n--- I2C scan (all ToF XSHUT LOW) ---", flush=True)
        print(i2c_scan(), flush=True)

        print("--- MPU ---", flush=True)
        mpu_ok = test_mpu()

        print("\n--- Init ToFs ---", flush=True)
        mapping = _init_tofs_safe(xleft, xback, xright)

        print("\n--- I2C scan (after ToF init) ---", flush=True)
        print(i2c_scan(), flush=True)

        print("--- ToF distance samples ---", flush=True)
        if not mapping:
            print("No ToFs initialized", flush=True)
        for name, addr in mapping.items():
            samples = []
            for _ in range(4):
                mm = read_tof_mm(addr)
                if mm is not None:
                    samples.append(mm)
                time.sleep(0.2)
            if samples:
                print(f"  {name}: {samples} mm", flush=True)
            else:
                print(f"  {name}: present @0x{addr:02X} but no distance reading", flush=True)

        print("\n=== SUMMARY ===", flush=True)
        print(f"MPU:  {'PASS' if mpu_ok else 'FAIL'}", flush=True)
        for name in ("left", "back", "right"):
            status = "PASS" if name in mapping else "FAIL"
            print(f"ToF {name}: {status}", flush=True)
    finally:
        xleft.close()
        xback.close()
        xright.close()


if __name__ == "__main__":
    main()
