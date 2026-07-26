"""TCS3200 Floor Color Sensor — Official WRO 2026 Section Tape Classifier.

Official WRO 2026 Future Engineers General Rules (§13.9 Track Markings):
  • Track Surface: White
  • Walls: Black (inner, outer, top of interior)
  • ORANGE Section Lines: CMYK (0, 60, 100, 0) | approx RGB (255, 102, 0) | #FF6600 | 20 mm width
  • BLUE Section Lines: CMYK (100, 80, 0, 0) | approx RGB (0, 51, 255) | #0033FF | 20 mm width
  • Start-Zone Dashes: CMYK (0, 0, 0, 30) | Light Gray ~RGB (179, 179, 179) (Ignored for section counting)

Note: Practice pastel yellow / cream (#FDFD96) has been removed.
Section counting uses official ORANGE and BLUE section tape lines (4 sections = 1 lap).
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from robot import pins


@dataclass
class TapeColor:
    label: str  # "orange" | "blue" | "black" | "white" | "none"
    n_red: float = 0.0
    n_blue: float = 0.0
    clear_hz: float = 0.0


class ColorTape:
    """TCS3200 Color Sensor Driver tuned for Official WRO Orange and Blue section lines."""

    def __init__(
        self,
        sample_s: float = 0.05,
        black_clear_max: float = 400.0,
        white_clear_min: float = 700.0,
    ) -> None:
        from gpiozero import DigitalInputDevice, DigitalOutputDevice

        self.sample_s = sample_s
        self.black_clear_max = black_clear_max
        self.white_clear_min = white_clear_min
        self.s2 = DigitalOutputDevice(pins.TCS_S2, initial_value=False)
        self.s3 = DigitalOutputDevice(pins.TCS_S3, initial_value=False)
        self.out = DigitalInputDevice(pins.TCS_OUT, pull_up=False)
        self._last = TapeColor("none")
        self._armed = True  # Must exit tape before next edge counts
        self._white_baseline = white_clear_min

    def _set_filter(self, name: str) -> None:
        table = {"red": (0, 0), "blue": (0, 1), "clear": (1, 0), "green": (1, 1)}
        a, b = table[name]
        self.s2.value = bool(a)
        self.s3.value = bool(b)
        time.sleep(0.010)

    def _hz(self) -> float:
        end = time.perf_counter() + self.sample_s
        last = self.out.value
        count = 0
        while time.perf_counter() < end:
            v = self.out.value
            if v and not last:
                count += 1
            last = v
        return count / self.sample_s

    def read(self) -> TapeColor:
        """Read TCS3200 clear, red, and blue channels and classify tape color."""
        self._set_filter("clear")
        c = self._hz()
        self._set_filter("red")
        r = self._hz()
        self._set_filter("blue")
        b = self._hz()
        total = r + b + 1e-6
        nr, nb = r / total, b / total

        label = "none"
        if c < 30:
            label = "none"  # Dark / unpowered / disconnected
        elif c <= self.black_clear_max and c < 0.65 * self._white_baseline:
            label = "black"  # Black floor / dirt
        elif nr >= 0.58 and nr > nb + 0.16 and c >= 350.0:
            # Official WRO ORANGE Section Line (CMYK 0,60,100,0 | #FF6600)
            label = "orange"
        elif nb >= 0.52 and nb > nr + 0.10 and c >= 350.0:
            # Official WRO BLUE Section Line (CMYK 100,80,0,0 | #0033FF)
            label = "blue"
        elif c >= self.white_clear_min:
            label = "white"
            self._white_baseline = 0.9 * self._white_baseline + 0.1 * c
        else:
            label = "white" if c > self.black_clear_max else "black"

        self._last = TapeColor(label, round(nr, 3), round(nb, 3), round(c, 1))
        return self._last

    def consume_corner(self) -> str | None:
        """Return label ('orange', 'blue') once per section tape crossing."""
        color = self.read()
        if color.label in ("orange", "blue"):
            if self._armed:
                self._armed = False
                return color.label
            return None
        if color.label in ("white", "none", "black"):
            self._armed = True
        return None

    def close(self) -> None:
        self.s2.close()
        self.s3.close()
        self.out.close()


class CornerTapeTracker:
    """Threaded TCS3200 section tape detector for Official WRO Orange and Blue section lines."""

    def __init__(
        self,
        cooldown_s: float = 2.5,
        min_dist_mm: float = 600.0,
        sample_s: float = 0.035,
    ) -> None:
        self.cooldown_s = cooldown_s
        self.min_dist_mm = min_dist_mm
        self.sample_s = sample_s
        self.sensor: ColorTape | None = None
        
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        
        self._armed = True
        self._last_corner_at = 0.0
        self._last_corner_dist = -1000.0
        self._current_dist_mm = 0.0
        self._corner_pending: str | None = None
        self._corners_detected = 0

    def start(self) -> None:
        if self._running:
            return
        try:
            self.sensor = ColorTape(sample_s=self.sample_s)
        except Exception as err:
            print(f"WARNING: ColorTape sensor initialization failed ({err}). Running without section tape.", flush=True)
            self.sensor = None
            return

        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def update_dist(self, current_dist_mm: float) -> None:
        with self._lock:
            self._current_dist_mm = current_dist_mm

    def _loop(self) -> None:
        if self.sensor is None:
            return

        while self._running:
            try:
                color = self.sensor.read()
                now = time.monotonic()

                # Official WRO Section Lines (ORANGE or BLUE only)
                is_corner = color.label in ("orange", "blue")

                with self._lock:
                    if is_corner:
                        elapsed_s = now - self._last_corner_at
                        dist_moved = abs(self._current_dist_mm - self._last_corner_dist)
                        if self._armed and elapsed_s >= self.cooldown_s and dist_moved >= self.min_dist_mm:
                            self._armed = False
                            self._last_corner_at = now
                            self._last_corner_dist = self._current_dist_mm
                            self._corners_detected += 1
                            self._corner_pending = color.label
                            print(
                                f"TCS3200 OFFICIAL WRO SECTION TAPE DETECTED: {color.label.upper()} "
                                f"(clear={color.clear_hz:.0f}Hz, nr={color.n_red:.2f}, nb={color.n_blue:.2f}) "
                                f"dist_since_last={dist_moved:.0f}mm",
                                flush=True,
                            )
                    else:
                        if color.label in ("white", "none", "black"):
                            self._armed = True
            except Exception:
                pass
            time.sleep(0.01)

    def pop_corner_event(self) -> str | None:
        with self._lock:
            if self._corner_pending is not None:
                evt = self._corner_pending
                self._corner_pending = None
                return evt
            return None

    @property
    def total_corners(self) -> int:
        with self._lock:
            return self._corners_detected

    def stop(self) -> None:
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=0.5)
        if self.sensor is not None:
            try:
                self.sensor.close()
            except Exception:
                pass


class BlackTapeTracker:
    """Threaded TCS3200 detector for fast, non-blocking black lap tape counting."""

    def __init__(
        self,
        cooldown_s: float = 2.0,
        sample_s: float = 0.025,
        black_max_hz: float = 400.0,
    ) -> None:
        self.cooldown_s = cooldown_s
        self.sample_s = sample_s
        self.black_max_hz = black_max_hz
        self.sensor: ColorTape | None = None
        
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        
        self._armed = True
        self._last_lap_at = 0.0
        self._lap_pending = False
        self._laps_detected = 0

    def start(self) -> None:
        if self._running:
            return
        try:
            self.sensor = ColorTape(sample_s=self.sample_s, black_clear_max=self.black_max_hz)
        except Exception as err:
            print(f"WARNING: ColorTape sensor initialization failed ({err}). Running without tape counting.", flush=True)
            self.sensor = None
            return

        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        if self.sensor is None:
            return

        while self._running:
            try:
                color = self.sensor.read()
                now = time.monotonic()
                is_black = color.label == "black"

                with self._lock:
                    if is_black:
                        elapsed_s = now - self._last_lap_at
                        if self._armed and elapsed_s >= self.cooldown_s:
                            self._armed = False
                            self._last_lap_at = now
                            self._laps_detected += 1
                            self._lap_pending = True
                            print(f"TCS3200 BLACK TAPE DETECTED (clear={color.clear_hz:.0f}Hz)", flush=True)
                    else:
                        if color.label in ("white", "none", "orange", "blue"):
                            self._armed = True
            except Exception:
                pass
            time.sleep(0.01)

    def pop_lap_event(self) -> bool:
        with self._lock:
            if self._lap_pending:
                self._lap_pending = False
                return True
            return False

    def stop(self) -> None:
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=0.5)
        if self.sensor is not None:
            try:
                self.sensor.close()
            except Exception:
                pass
