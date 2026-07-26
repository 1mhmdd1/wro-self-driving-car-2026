#!/usr/bin/env python3
"""RIGHT ToF — XSHUT GPIO 4 (user-confirmed)."""
from __future__ import annotations

import subprocess
import threading
import time

from gpiozero import DigitalOutputDevice

XSHUT_RIGHT = 4
# Hold other ToFs off so only right is on the bus
HOLD_LOW = (19, 8, 22, 27)
DURATION_S = 20.0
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


def i2c_scan() -> str:
    return subprocess.check_output(
        ["/usr/sbin/i2cdetect", "-y", "1"], text=True, errors="ignore"
    )


def main() -> None:
    print(f"RIGHT ToF test — XSHUT GPIO {XSHUT_RIGHT}", flush=True)
    holders = []
    for g in HOLD_LOW:
        try:
            holders.append(DigitalOutputDevice(g, initial_value=False))
        except Exception as exc:
            print(f"hold GPIO{g} skip: {exc}", flush=True)

    pin = DigitalOutputDevice(XSHUT_RIGHT, initial_value=False)
    try:
        pin.off()
        time.sleep(0.25)
        print("Right OFF (others held low):", flush=True)
        print(i2c_scan(), flush=True)

        pin.off()
        time.sleep(0.3)
        pin.on()
        time.sleep(0.4)
        print(f"GPIO{XSHUT_RIGHT} ON:", flush=True)
        print(i2c_scan(), flush=True)

        bus = smbus()
        try:
            if present(bus, 0x29):
                addr = 0x29
            elif present(bus, 0x30):
                addr = 0x30
            elif present(bus, 0x31):
                addr = 0x31
            else:
                addr = None
        finally:
            bus.close()

        if addr is None:
            print("FAIL: no ToF on bus with GPIO 4 high", flush=True)
            return

        print(f"Found at 0x{addr:02X} — opening driver", flush=True)
        import board
        import adafruit_vl53l0x

        sensor = None
        last_err = None
        for attempt in range(5):
            try:
                sensor = adafruit_vl53l0x.VL53L0X(board.I2C(), address=addr)
                try:
                    sensor.measurement_timing_budget = 50000
                except Exception:
                    pass
                print(f"Driver OK (try {attempt+1})", flush=True)
                break
            except Exception as exc:
                last_err = exc
                print(f"Open try {attempt+1}: {exc}", flush=True)
                pin.off()
                time.sleep(0.3)
                pin.on()
                time.sleep(0.4)
        if sensor is None:
            print(f"FAIL open: {last_err}", flush=True)
            return

        print("\nWave hand at the RIGHT sensor now\n", flush=True)

        def one_read() -> int | None:
            box: dict[str, object] = {}

            def worker() -> None:
                try:
                    box["v"] = int(sensor.range)
                except Exception as exc:
                    box["e"] = exc

            t = threading.Thread(target=worker, daemon=True)
            t.start()
            t.join(0.9)
            if t.is_alive():
                return None
            if "e" in box:
                raise box["e"]  # type: ignore[misc]
            return int(box["v"])  # type: ignore[arg-type]

        t0 = time.time()
        n = good_n = oor = err = to = 0
        good: list[int] = []
        while time.time() - t0 < DURATION_S:
            n += 1
            try:
                raw = one_read()
            except Exception as exc:
                err += 1
                print(f"[right] {n:02d} ERROR: {exc}", flush=True)
                time.sleep(0.15)
                continue
            if raw is None:
                to += 1
                print(f"[right] {n:02d} TIMEOUT", flush=True)
                continue
            if raw >= 8000:
                oor += 1
                print(f"[right] {n:02d} raw={raw:4d} OUT_OF_RANGE", flush=True)
            else:
                corr = max(0, raw - OFFSET_MM)
                good.append(corr)
                good_n += 1
                tag = "TOUCH?" if corr <= 5 else ""
                print(f"[right] {n:02d} raw={raw:4d} corr={corr:4d} mm {tag}", flush=True)
            time.sleep(0.2)

        if good:
            print(
                f"\nVERDICT: RIGHT WORKS on GPIO {XSHUT_RIGHT}  "
                f"good={good_n}/{n} avg={sum(good)/len(good):.0f} mm "
                f"(err={err} oor={oor} to={to})",
                flush=True,
            )
        else:
            print(
                f"\nVERDICT: RIGHT on GPIO {XSHUT_RIGHT} — no good samples "
                f"(err={err} oor={oor} to={to})",
                flush=True,
            )
    finally:
        pin.off()
        pin.close()
        for h in holders:
            try:
                h.off()
                h.close()
            except Exception:
                pass
        print("DONE", flush=True)


if __name__ == "__main__":
    main()
