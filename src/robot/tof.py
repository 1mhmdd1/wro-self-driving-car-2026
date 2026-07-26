"""VL53L0X ToF array — left / back / right via XSHUT + unique I2C addresses.

Reliable multi-sensor pattern:
  all XSHUT low → enable one → open @0x29 → set_address → next.
Left keeps 0x29 (brought up last). Failed sensors are powered down.
Reads are sequential (avoids optical crosstalk) with OOR retry.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from robot import pins

# Side corridor on the WRO mat is rarely > ~900mm; farther is usually noise/crosstalk.
SIDE_MAX_MM = 900.0
BACK_MAX_MM = 900.0


@dataclass
class ToFReading:
    left_mm: float | None = None
    back_mm: float | None = None
    right_mm: float | None = None
    # Raw (pre-offset) for diagnostics; 8190/8191 = out of range.
    left_raw: int | None = None
    back_raw: int | None = None
    right_raw: int | None = None

    @property
    def lateral_error(self) -> float | None:
        """Positive when LEFT wall is closer → caller should steer RIGHT."""
        if self.left_mm is not None and self.right_mm is not None:
            total = self.left_mm + self.right_mm
            if total < 40:
                return None
            return (self.right_mm - self.left_mm) / total
        return None


class ToFArray:
    def __init__(self, offset_mm: float = pins.TOF_OFFSET_MM) -> None:
        from gpiozero import DigitalOutputDevice

        self.offset_mm = float(offset_mm)
        self.xleft = DigitalOutputDevice(pins.XSHUT_LEFT, initial_value=False)
        self.xback = DigitalOutputDevice(pins.XSHUT_BACK, initial_value=False)
        self.xright = DigitalOutputDevice(pins.XSHUT_RIGHT, initial_value=False)
        self._xshuts = {
            "left": self.xleft,
            "back": self.xback,
            "right": self.xright,
        }
        self._sensors: dict[str, object] = {}
        self._addrs: dict[str, int] = {}
        self._i2c = None
        self._ok = False
        try:
            self._init()
        except Exception as exc:  # noqa: BLE001
            print(f"ToF init error: {exc}", flush=True)
        self._ok = bool(self._sensors)
        print(
            f"ToF ready: {', '.join(f'{n}@0x{a:02X}' for n, a in self._addrs.items()) or 'NONE'}",
            flush=True,
        )

    def _all_off(self) -> None:
        for pin in self._xshuts.values():
            pin.off()
        time.sleep(0.20)

    def _init_one(self, name: str, pin, final_addr: int, i2c, attempts: int = 3) -> bool:
        import adafruit_vl53l0x

        for attempt in range(1, attempts + 1):
            try:
                pin.off()
                time.sleep(0.08)
                pin.on()
                time.sleep(0.35)  # boot + boot I2C ready

                sensor = adafruit_vl53l0x.VL53L0X(i2c, address=0x29)
                if final_addr != 0x29:
                    if hasattr(sensor, "set_address"):
                        sensor.set_address(final_addr)
                    else:
                        from adafruit_bus_device.i2c_device import I2CDevice

                        with I2CDevice(i2c, 0x29) as dev:
                            dev.write(bytes([0x8A, final_addr & 0x7F]))
                        time.sleep(0.08)
                        sensor = adafruit_vl53l0x.VL53L0X(i2c, address=final_addr)
                    time.sleep(0.08)

                # Longer budget = fewer false OOR / crosstalk misses.
                try:
                    sensor.measurement_timing_budget = 50000
                except Exception:
                    pass

                # Smoke-read once so a dead bus fails here, not mid-run.
                _ = int(sensor.range)
                time.sleep(0.02)

                self._sensors[name] = sensor
                self._addrs[name] = final_addr
                print(f"ToF {name} OK @0x{final_addr:02X} (try {attempt})", flush=True)
                return True
            except Exception as exc:  # noqa: BLE001
                print(f"ToF {name} FAIL try {attempt}/{attempts}: {exc}", flush=True)
                try:
                    pin.off()
                except Exception:
                    pass
                time.sleep(0.20)

        return False

    def _init(self) -> None:
        import board
        import busio

        self._all_off()
        i2c = busio.I2C(board.SCL, board.SDA, frequency=50_000)  # slower = stabler
        self._i2c = i2c
        self._sensors = {}
        self._addrs = {}

        # Right/back first (leave 0x29 free); left LAST keeps default 0x29.
        # Back gets extra retries — it was the flaky one.
        order = (
            ("right", self.xright, pins.TOF_ADDR_RIGHT, 3),
            ("back", self.xback, pins.TOF_ADDR_BACK, 4),
            ("left", self.xleft, pins.TOF_ADDR_LEFT, 3),
        )
        for name, pin, addr, tries in order:
            self._init_one(name, pin, addr, i2c, attempts=tries)

        # If back still missing, power-cycle it once more after left is up
        # (left already owns 0x29; back must already be at 0x31 from a partial
        # success — only retry if pin is off / not in map).
        if "back" not in self._sensors:
            print("ToF back re-try after left...", flush=True)
            # Cannot re-open at 0x29 while left is on. Pulse back XSHUT and
            # try opening directly at 0x31 in case address stuck from before.
            try:
                import adafruit_vl53l0x

                self.xback.off()
                time.sleep(0.15)
                self.xback.on()
                time.sleep(0.40)
                sensor = adafruit_vl53l0x.VL53L0X(i2c, address=pins.TOF_ADDR_BACK)
                _ = int(sensor.range)
                self._sensors["back"] = sensor
                self._addrs["back"] = pins.TOF_ADDR_BACK
                print(f"ToF back OK @0x{pins.TOF_ADDR_BACK:02X} (late)", flush=True)
            except Exception as exc:  # noqa: BLE001
                print(f"ToF back still FAIL: {exc}", flush=True)
                try:
                    self.xback.off()
                except Exception:
                    pass

        if not self._sensors:
            raise RuntimeError("no ToF sensors responded")

    def _corrected(self, name: str, raw: int) -> float | None:
        if raw >= 8000 or raw <= 0:
            return None
        value = max(0.0, float(raw) - self.offset_mm)
        # Drop absurd far hits (crosstalk / ceiling) for side/back wall use.
        limit = BACK_MAX_MM if name == "back" else SIDE_MAX_MM
        if value > limit:
            return None
        # Sub-offset scrapes often mean the sensor sees its own mount.
        if value < 15.0:
            return None
        return value

    def _read_one(self, name: str) -> tuple[float | None, int | None]:
        sensor = self._sensors.get(name)
        if sensor is None:
            return None, None
        last_raw: int | None = None
        for _ in range(3):
            try:
                raw = int(sensor.range)
                last_raw = raw
                value = self._corrected(name, raw)
                if value is not None:
                    return value, raw
            except Exception:
                time.sleep(0.015)
                continue
            # OOR / rejected — brief pause and retry (surface / crosstalk).
            time.sleep(0.012)
        return None, last_raw

    def read(self) -> ToFReading:
        out = ToFReading()
        if not self._ok:
            return out
        # Sequential ranging — simultaneous fire causes optical crosstalk
        # (e.g. right reports a distance when only the left wall is near).
        for name in ("left", "right", "back"):
            value, raw = self._read_one(name)
            setattr(out, f"{name}_mm", value)
            setattr(out, f"{name}_raw", raw)
            time.sleep(0.008)
        return out

    def close(self) -> None:
        self._sensors.clear()
        self._addrs.clear()
        for pin in self._xshuts.values():
            try:
                pin.off()
                pin.close()
            except Exception:
                pass
