#!/usr/bin/env python3
"""Retest ToFs: LEFT (19) → BACK (22) → RIGHT (4), 15s each solo."""
from __future__ import annotations

import subprocess
import threading
import time

from gpiozero import DigitalOutputDevice

SENSORS = (
    ("left", 19),
    ("back", 22),
    ("right", 4),
)
DURATION_S = 15.0
OFFSET_MM = 35
ALL_XSHUT = (19, 22, 4)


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


def run_solo(name: str, gpio: int, pins: dict[int, DigitalOutputDevice]) -> dict:
    print("\n" + "=" * 56, flush=True)
    print(f"  {name.upper()} — {DURATION_S:.0f}s  XSHUT=GPIO{gpio} @0x29", flush=True)
    print(f"  Wave / cover the {name.upper()} sensor", flush=True)
    print("=" * 56, flush=True)

    for p in pins.values():
        p.off()
    time.sleep(0.25)
    pins[gpio].on()
    time.sleep(0.4)

    print(i2c_scan(), flush=True)
    bus = smbus()
    try:
        if not present(bus, 0x29):
            print(f"FAIL: {name} not at 0x29", flush=True)
            return {"ok": False, "reason": "not_on_bus"}
    finally:
        bus.close()

    import board
    import adafruit_vl53l0x

    try:
        sensor = adafruit_vl53l0x.VL53L0X(board.I2C(), address=0x29)
        try:
            sensor.measurement_timing_budget = 50000
        except Exception:
            pass
    except Exception as exc:
        print(f"FAIL open: {exc}", flush=True)
        return {"ok": False, "reason": str(exc)}

    def one_read():
        box: dict = {}

        def worker():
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
            raise box["e"]
        return int(box["v"])

    t0 = time.time()
    n = oor = err = to = 0
    good: list[int] = []
    while time.time() - t0 < DURATION_S:
        n += 1
        try:
            raw = one_read()
        except Exception as exc:
            err += 1
            print(f"[{name:5s}] {n:02d} ERROR: {exc}", flush=True)
            time.sleep(0.12)
            continue
        if raw is None:
            to += 1
            print(f"[{name:5s}] {n:02d} TIMEOUT", flush=True)
            continue
        if raw >= 8000:
            oor += 1
            print(f"[{name:5s}] {n:02d} raw={raw:4d} OUT_OF_RANGE", flush=True)
        else:
            corr = max(0, raw - OFFSET_MM)
            good.append(corr)
            tag = "TOUCH?" if corr <= 5 else ""
            print(f"[{name:5s}] {n:02d} raw={raw:4d} corr={corr:4d} mm {tag}", flush=True)
        time.sleep(0.2)

    pins[gpio].off()
    if good:
        print(
            f"\n{name.upper()} OK: good={len(good)}/{n} "
            f"avg={sum(good)/len(good):.0f} mm (err={err} oor={oor} to={to})",
            flush=True,
        )
        return {"ok": True, "good": len(good), "n": n, "avg": sum(good) / len(good)}
    print(
        f"\n{name.upper()} FAIL: no good samples (err={err} oor={oor} to={to})",
        flush=True,
    )
    return {"ok": False, "reason": "no_good_reads", "oor": oor, "err": err}


def main() -> None:
    print("ToF RETEST: left=19, back=22, right=4  (15s each)", flush=True)
    pins = {g: DigitalOutputDevice(g, initial_value=False) for g in ALL_XSHUT}
    results = {}
    try:
        for name, gpio in SENSORS:
            results[name] = run_solo(name, gpio, pins)
            time.sleep(0.5)

        print("\n=== FINAL ===", flush=True)
        for name, gpio in SENSORS:
            r = results[name]
            if r.get("ok"):
                print(
                    f"  {name:5s} GPIO{gpio:2d}: WORKING  avg={r['avg']:.0f} mm",
                    flush=True,
                )
            else:
                print(
                    f"  {name:5s} GPIO{gpio:2d}: NOT WORKING — {r.get('reason')}",
                    flush=True,
                )
        print("DONE", flush=True)
    finally:
        for p in pins.values():
            try:
                p.off()
                p.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
