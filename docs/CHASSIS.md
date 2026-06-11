# Chassis Design Guide

## WRO Constraints

- Footprint: **≤300 mm long × 200 mm wide** (plan view)
- Height: **≤300 mm**
- Mass: **≤1.5 kg**
- **4 wheels**, **1 steering actuator**, **1 driven axle** (2 motors max on that axle)

---

## Recommended Layout (Top View)

```
        [Camera]
           |
    +------+------+  ← front (steered wheels)
    |             |
    |  Pi   Arduino|
    |  [====battery====] |
    |             |
    +------+------+  ← rear (driven wheels, both motors → this axle)
```

- Keep **center of mass low** and centered for stable parking.
- Camera: forward, 15–25 cm height, slight downward pitch (~10–15°).
- Leave front clearance for steering sweep.

---

## Ackermann Steering

WRO requires real steering, not skid-steer.

1. Servo mounted mid-chassis or on front axle carrier.
2. Linkage pushes **both front wheels** (or single central pivot with two wheels).
3. Limit servo travel in software (e.g. ±25°) to avoid binding.
4. Calibrate: `steering_pwm` ↔ actual turn radius on your mat.

Rear axle: **both motors mechanically coupled** — dual shafts into one gearbox, or single motor + differential removed, or belt linking two motor outputs to one axle.

**Illegal:** left motor speed ≠ right motor speed for normal turning (that's differential).

---

## 3D print package

Full dimensions, slicer settings, and OpenSCAD files: **[CHASSIS_3D_PRINT.md](CHASSIS_3D_PRINT.md)**  
Parametric CAD: `cad/*.scad` → export STL to `cad/stl/`.

## 3D Print Checklist

- [ ] Base plate with motor mounts
- [ ] Steering knuckles / servo horn extension
- [ ] Pi + Arduino stack with ventilation slots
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
