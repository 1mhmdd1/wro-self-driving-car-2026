"""MPU-6050 yaw / accel helper for corner awareness."""
from __future__ import annotations

import time

MPU_ADDR = 0x68
PWR_MGMT_1 = 0x6B
ACCEL_XOUT_H = 0x3B


class MPU6050:
    """Integrates gyro Z into relative yaw (degrees). Yaw 0 = heading at reset()."""

    def __init__(self) -> None:
        try:
            from smbus2 import SMBus
        except ImportError:
            from smbus import SMBus

        self._bus = SMBus(1)
        self._bus.write_byte_data(MPU_ADDR, PWR_MGMT_1, 0)
        time.sleep(0.05)
        self.yaw_deg = 0.0
        self._gz_bias = 0.0
        self._last_t = time.monotonic()
        self._calibrate_bias()

    def _read_i16(self, reg: int) -> int:
        high = self._bus.read_byte_data(MPU_ADDR, reg)
        low = self._bus.read_byte_data(MPU_ADDR, reg + 1)
        value = (high << 8) | low
        return value - 65536 if value >= 32768 else value

    def _calibrate_bias(self, samples: int = 40) -> None:
        total = 0.0
        for _ in range(samples):
            total += self._read_i16(ACCEL_XOUT_H + 12) / 131.0
            time.sleep(0.01)
        self._gz_bias = total / samples
        self._last_t = time.monotonic()

    def reset_yaw(self) -> None:
        self.yaw_deg = 0.0
        self._last_t = time.monotonic()

    def update(self) -> dict[str, float]:
        ax = self._read_i16(ACCEL_XOUT_H) / 16384.0
        ay = self._read_i16(ACCEL_XOUT_H + 2) / 16384.0
        az = self._read_i16(ACCEL_XOUT_H + 4) / 16384.0
        gz = self._read_i16(ACCEL_XOUT_H + 12) / 131.0 - self._gz_bias
        now = time.monotonic()
        dt = max(1e-3, now - self._last_t)
        self._last_t = now
        self.yaw_deg += gz * dt
        return {
            "ax": ax,
            "ay": ay,
            "az": az,
            "gz": gz,
            "yaw": self.yaw_deg,
        }

    def section_index(self) -> int:
        """Map absolute yaw into 0..3 corridor sections (approx 90 deg each)."""
        wrapped = ((self.yaw_deg % 360.0) + 360.0) % 360.0
        return int(wrapped // 90.0) % 4

    def close(self) -> None:
        self._bus.close()
