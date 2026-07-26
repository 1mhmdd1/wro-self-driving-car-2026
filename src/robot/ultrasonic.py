"""HC-SR04 ultrasonics — single sensor + 6-sensor array for the car."""
from __future__ import annotations

import time
from dataclasses import dataclass

from robot import pins

ECHO_TIMEOUT_S = 0.03
# Beyond this, treat as "open / no useful wall" for control (not a hard ceiling).
US_OPEN_CM = 120.0
US_MAX_TRUST_CM = 300.0


@dataclass
class UsReading:
    front: float | None = None
    front_left: float | None = None
    front_right: float | None = None
    left: float | None = None
    right: float | None = None
    back: float | None = None

    def get(self, name: str) -> float | None:
        return getattr(self, name, None)

    @property
    def front_min(self) -> float | None:
        vals = [v for v in (self.front, self.front_left, self.front_right) if v is not None]
        return min(vals) if vals else None

    @property
    def front_clear_side_right(self) -> bool | None:
        """True if front-right is more open than front-left (steer right to avoid)."""
        if self.front_left is None and self.front_right is None:
            return None
        if self.front_left is None:
            return True
        if self.front_right is None:
            return False
        return self.front_right > self.front_left + 5.0


class Ultrasonic:
    """One HC-SR04. Default = front center."""

    def __init__(
        self,
        trig_gpio: int | None = None,
        echo_gpio: int | None = None,
        name: str = "front",
    ) -> None:
        from gpiozero import DigitalInputDevice, DigitalOutputDevice

        if trig_gpio is None or echo_gpio is None:
            trig_gpio, echo_gpio = pins.US_SENSORS.get(name, (pins.US_TRIG, pins.US_ECHO))
        self.name = name
        self.trig_gpio = int(trig_gpio)
        self.echo_gpio = int(echo_gpio)
        self.trig = DigitalOutputDevice(self.trig_gpio, initial_value=False)
        self.echo = DigitalInputDevice(self.echo_gpio, pull_up=False)

    def read_cm(self) -> float | None:
        self.trig.off()
        time.sleep(0.000002)
        self.trig.on()
        time.sleep(0.00001)
        self.trig.off()

        start_wait = time.perf_counter()
        while self.echo.value == 0:
            if time.perf_counter() - start_wait > ECHO_TIMEOUT_S:
                return None
        pulse_start = time.perf_counter()
        while self.echo.value == 1:
            if time.perf_counter() - pulse_start > ECHO_TIMEOUT_S:
                return None
        pulse_end = time.perf_counter()
        raw = (pulse_end - pulse_start) * 17150.0
        corrected = raw - float(pins.US_OFFSET_CM)
        if corrected < 0.0:
            return 0.0
        if corrected > US_MAX_TRUST_CM:
            return None
        return corrected

    def close(self) -> None:
        self.trig.close()
        self.echo.close()


class UltrasonicArray:
    """Fire sensors one-at-a-time (avoids crosstalk). Optional EMA filter."""

    def __init__(
        self,
        names: tuple[str, ...] | None = None,
        gap_s: float = 0.035,
        ema: float = 0.35,
    ) -> None:
        order = names or (
            "front",
            "front_left",
            "front_right",
            "left",
            "right",
            "back",
        )
        self.order = order
        self.gap_s = float(gap_s)
        self.ema = float(ema)
        self.sensors = {n: Ultrasonic(name=n) for n in order}
        self._filt: dict[str, float | None] = {n: None for n in order}

    def read(self) -> UsReading:
        """Return distances; use min(raw, ema) so filtering never hides a closer wall."""
        out: dict[str, float | None] = {}
        for name in self.order:
            v = self.sensors[name].read_cm()
            if v is None:
                self._filt[name] = None
                out[name] = None
            else:
                if self._filt[name] is None:
                    self._filt[name] = v
                else:
                    a = self.ema
                    self._filt[name] = a * v + (1.0 - a) * self._filt[name]
                # Prefer the closer of raw vs filtered (safer for obstacles).
                out[name] = min(v, self._filt[name])
            time.sleep(self.gap_s)
        return UsReading(
            front=out.get("front"),
            front_left=out.get("front_left"),
            front_right=out.get("front_right"),
            left=out.get("left"),
            right=out.get("right"),
            back=out.get("back"),
        )

    def read_all(self, gap_s: float | None = None) -> dict[str, float | None]:
        # Back-compat for tests
        old = self.gap_s
        if gap_s is not None:
            self.gap_s = gap_s
        try:
            r = self.read()
            return {
                "front": r.front,
                "front_left": r.front_left,
                "front_right": r.front_right,
                "left": r.left,
                "right": r.right,
                "back": r.back,
            }
        finally:
            self.gap_s = old

    def read_one(self, name: str) -> float | None:
        sensor = self.sensors.get(name)
        if sensor is None:
            return None
        return sensor.read_cm()

    def close(self) -> None:
        for sensor in self.sensors.values():
            sensor.close()
