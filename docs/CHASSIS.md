# Chassis Design Guide

## WRO Constraints

- Footprint: **≤300 mm long × 200 mm wide** (plan view)
- Height: **≤300 mm**
- Mass: **≤1.5 kg**
- **4 wheels**, **1 steering actuator**, **1 driven axle** (2 motors max on that axle)

---

## Recommended Layout (Top View)

```
        [Camera mast]
           |
    +------+------+  ← front (Ackermann steered)
    |   ultrasonics   |
    |  Pi  TB6612     |
    |  [====battery====] |
    |             |
    +------+------+  ← rear (single driven axle)
```

- Keep **center of mass low** and centered for stable parking.
- Camera: mast ~110 mm height, slight downward pitch (~10–12°).
- Leave front clearance for steering sweep. No Arduino on the competition layout.

---

## Ackermann Steering

WRO requires real steering, not skid-steer.

1. Servo mounted mid-chassis or on front axle carrier.
2. Linkage pushes **both front wheels** (or single central pivot with two wheels).
3. Limit servo travel in software (e.g. ±25°) to avoid binding.
4. Calibrate: `steering_pwm` ↔ actual turn radius on your mat.

Rear axle: **one motor → one axle** (coupler / bracket in `cad/`). Two motors on the same axle are allowed only if mechanically locked together — we use a single motor.

**Illegal:** skid-steer / independent left-right wheel speeds for turning.

---

## 3D print package

Full dimensions, slicer settings, and OpenSCAD files: **[CHASSIS_3D_PRINT.md](CHASSIS_3D_PRINT.md)**  
Parametric CAD: `cad/*.scad` → export STL to `cad/stl/`.

## 3D Print Checklist

- [ ] Base plate with motor mounts
- [ ] Steering knuckles / servo horn extension
- [ ] Pi mount with ventilation / standoffs
- [ ] Battery tray with strap slot
- [ ] External mount for power switch + start button (judges must access)
- [ ] Optional: quick-release camera bracket for transport

Export STL to `cad/` and document print settings in engineering journal.

---

## Weight Saving Tips

- Hexagonal infill 15–20%, 3–4 walls
- Nylon screws where strength allows
- Short wiring runs
- Weigh after each subsystem; target **<1.3 kg** with margin
