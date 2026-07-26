"""Read acceleration, temperature, and rotation from an MPU-6050/GY-521."""
from __future__ import annotations

import time

from smbus import SMBus

BUS_NUMBER = 1
ADDRESS = 0x68

PWR_MGMT_1 = 0x6B
ACCEL_XOUT_H = 0x3B


def read_i16(bus: SMBus, register: int) -> int:
    high = bus.read_byte_data(ADDRESS, register)
    low = bus.read_byte_data(ADDRESS, register + 1)
    value = (high << 8) | low
    return value - 65536 if value >= 32768 else value


def main() -> None:
    bus = SMBus(BUS_NUMBER)
    try:
        # Wake the sensor; it starts in sleep mode.
        bus.write_byte_data(ADDRESS, PWR_MGMT_1, 0)
        time.sleep(0.1)

        print("MPU-6050 readings (move/rotate the car to see values change)")
        for _ in range(50):
            ax = read_i16(bus, ACCEL_XOUT_H) / 16384.0
            ay = read_i16(bus, ACCEL_XOUT_H + 2) / 16384.0
            az = read_i16(bus, ACCEL_XOUT_H + 4) / 16384.0
            raw_temp = read_i16(bus, ACCEL_XOUT_H + 6)
            gx = read_i16(bus, ACCEL_XOUT_H + 8) / 131.0
            gy = read_i16(bus, ACCEL_XOUT_H + 10) / 131.0
            gz = read_i16(bus, ACCEL_XOUT_H + 12) / 131.0
            temp_c = raw_temp / 340.0 + 36.53

            print(
                f"accel[g] x={ax:+.2f} y={ay:+.2f} z={az:+.2f} | "
                f"gyro[deg/s] x={gx:+6.1f} y={gy:+6.1f} z={gz:+6.1f} | "
                f"temp={temp_c:.1f}C",
                flush=True,
            )
            time.sleep(0.1)
    finally:
        bus.close()


if __name__ == "__main__":
    main()
