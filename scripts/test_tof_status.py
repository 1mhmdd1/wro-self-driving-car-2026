#!/usr/bin/env python3
"""ToF status: probe XSHUT, then 15s solo test per sensor (no hang).

XSHUT: left=19, back=4, right=8
"""
from __future__ import annotations

import subprocess
import threading
import time

from gpiozero import DigitalOutputDevice

XSHUT = {"left": 19, "back": 4, "right": 8}
ADDR = {"left": 0x29, "back": 0x31, "right": 0x30}
DURATION_S = 15.0
OFFSET_MM = 35
ORDER = ("left", "back", "right")
VL53_I2C_SLAVE = 0x8A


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


def probe(pins: dict[str, DigitalOutputDevice]) -> dict[str, bool]:
    print("\n=== PROBE: one XSHUT at a time ===", flush=True)
    bus = smbus()
    out: dict[str, bool] = {}
    try:
        for p in pins.values():
            p.off()
        time.sleep(0.25)
        print("All XSHUT LOW (0x29 here = one sensor ignores XSHUT):", flush=True)
        print(i2c_scan(), flush=True)
        stuck = present(bus, 0x29)

        for name in ORDER:
            for p in pins.values():
                p.off()
            time.sleep(0.2)
            pins[name].on()
            time.sleep(0.25)
            ok = present(bus, 0x29)
            out[name] = ok
            print(
                f"  {name:5s} GPIO{XSHUT[name]:2d} -> "
                f"{'OK 0x29' if ok else 'FAIL no device'}",
                flush=True,
            )
        if stuck:
            print(
                "\nWARNING: 0x29 still visible with ALL XSHUT LOW.\n"
                "  One ToF XSHUT is floating/tied HIGH or not wired to Pi.\n"
                "  That causes address clashes in multi-sensor mode.",
                flush=True,
            )
    finally:
        for p in pins.values():
            p.off()
        bus.close()
    return out


def run_solo(name: str, pins: dict[str, DigitalOutputDevice]) -> dict[str, object]:
    """Only this sensor powered; always talk at default 0x29."""
    print("\n" + "=" * 56, flush=True)
    print(
        f"  {name.upper()} SOLO — {DURATION_S:.0f}s  "
        f"XSHUT=GPIO{XSHUT[name]} @0x29",
        flush=True,
    )
    print(f"  Wave hand at the {name.upper()} sensor", flush=True)
    print("=" * 56, flush=True)

    for p in pins.values():
        p.off()
    time.sleep(0.2)
    pins[name].on()
    time.sleep(0.35)

    bus = smbus()
    try:
        if not present(bus, 0x29):
            print(f"FAIL: {name} not on bus at 0x29", flush=True)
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
        print(f"FAIL: open driver: {exc}", flush=True)
        pins[name].off()
        return {"ok": False, "reason": f"open_fail:{exc}"}

    def one_read() -> int | None:
        box: dict[str, object] = {}

        def worker() -> None:
            try:
                box["v"] = int(sensor.range)
            except Exception as exc:
                box["e"] = exc

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        t.join(0.8)
        if t.is_alive():
            return None
        if "e" in box:
            raise box["e"]  # type: ignore[misc]
        return int(box["v"])  # type: ignore[arg-type]

    t0 = time.time()
    n = 0
    good: list[int] = []
    errors = 0
    timeouts = 0
    oor = 0
    while time.time() - t0 < DURATION_S:
        n += 1
        try:
            raw = one_read()
        except Exception as exc:
            errors += 1
            print(f"[{name:5s}] {n:02d}  ERROR: {exc}", flush=True)
            time.sleep(0.15)
            continue
        if raw is None:
            timeouts += 1
            print(f"[{name:5s}] {n:02d}  TIMEOUT (bus hang)", flush=True)
            time.sleep(0.1)
            continue
        if raw >= 8000:
            oor += 1
            print(f"[{name:5s}] {n:02d}  raw={raw:4d}  OUT_OF_RANGE", flush=True)
        else:
            corr = max(0, raw - OFFSET_MM)
            good.append(corr)
            tag = "TOUCH?" if corr <= 5 else ""
            print(
                f"[{name:5s}] {n:02d}  raw={raw:4d}  corr={corr:4d} mm  {tag}",
                flush=True,
            )
        time.sleep(0.2)

    pins[name].off()
    if good:
        print(
            f"\n{name.upper()} SUMMARY: good={len(good)}/{n}  "
            f"err={errors}  timeout={timeouts}  oor={oor}  "
            f"min={min(good)} max={max(good)} avg={sum(good)/len(good):.0f} mm",
            flush=True,
        )
        return {
            "ok": True,
            "n": n,
            "good": len(good),
            "errors": errors,
            "timeouts": timeouts,
            "oor": oor,
            "min": min(good),
            "max": max(good),
            "avg": sum(good) / len(good),
        }
    print(
        f"\n{name.upper()} SUMMARY: NO good samples  "
        f"err={errors} timeout={timeouts} oor={oor}",
        flush=True,
    )
    return {
        "ok": False,
        "reason": "no_good_reads",
        "n": n,
        "errors": errors,
        "timeouts": timeouts,
        "oor": oor,
    }


def main() -> None:
    print("ToF STATUS — solo 15s each (left → back → right)", flush=True)
    print(f"XSHUT {XSHUT}", flush=True)

    pins = {
        n: DigitalOutputDevice(g, initial_value=False) for n, g in XSHUT.items()
    }
    results: dict[str, dict] = {}
    try:
        subprocess.run(
            ["pkill", "-9", "-f", "run_obstacle"], check=False, capture_output=True
        )
        time.sleep(0.2)
        probe_ok = probe(pins)
        print("\nPROBE:", flush=True)
        for n in ORDER:
            print(
                f"  {n}: {'PRESENT' if probe_ok.get(n) else 'MISSING'}",
                flush=True,
            )

        for n in ORDER:
            if not probe_ok.get(n):
                print(f"\nSKIP {n} — not detected on XSHUT GPIO{XSHUT[n]}", flush=True)
                results[n] = {"ok": False, "reason": "probe_fail"}
                continue
            results[n] = run_solo(n, pins)
            time.sleep(0.5)

        print("\n=== FINAL VERDICT ===", flush=True)
        for n in ORDER:
            r = results.get(n, {})
            if r.get("ok"):
                print(
                    f"  {n:5s}: WORKING  "
                    f"(avg={r.get('avg', 0):.0f} mm, good={r.get('good')}/{r.get('n')})",
                    flush=True,
                )
            else:
                print(
                    f"  {n:5s}: NOT WORKING — {r.get('reason', 'no good reads')} "
                    f"(check 3V3/GND/SDA/SCL/XSHUT GPIO{XSHUT[n]})",
                    flush=True,
                )
        print("\nDONE", flush=True)
    finally:
        for p in pins.values():
            try:
                p.off()
                p.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
