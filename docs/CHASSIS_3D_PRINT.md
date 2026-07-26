# 3D Chassis Design — Print Dimensions

Designed for **Pi 3B+ only** (TB6612 + MG996 on GPIO), **65 mm wheels**, **220×220 mm** print beds (Ender 3 class).  
Fits WRO: **≤300×200×300 mm**, target **~210×148×165 mm** assembled.

OpenSCAD sources: `cad/*.scad` → export STL from OpenSCAD (F6), slice in Cura/PrusaSlicer.

---

## Overall geometry

```
Top view — length along X (forward), width along Y

              FRONT (+X)
                 [camera]
    ┌────────────●────────────┐
    ○                           ○   ← wheels OUTSIDE deck
    │    Pi   TB6612 / sensors  │
    │         battery           │
    └────────────●────────────┘
              REAR (driven axle)
         ←── 210 mm ──→
```

| Parameter | Value | Notes |
|-----------|-------|-------|
| Wheel diameter | **65 mm** | Rubber tires; common RC/robot wheel |
| Wheel width | **26 mm** | |
| Wheelbase | **175 mm** | Front ↔ rear axle centerline |
| Track width | **135 mm** | Left ↔ right wheel centerline |
| Ground clearance | **18 mm** | Deck bottom → floor (adjust with wheel radius) |
| Max steering angle | **±25°** | Limit in software + mechanical stops |
| Camera height (lens) | **~110 mm** | Above deck; 12° down-tilt |
| Assembled L×W×H | **~210×148×165** | Well inside WRO limits |

---

## Printed parts list

| # | Part | File | Qty | Fits bed | Est. mass |
|---|------|------|-----|----------|-----------|
| 1 | Main deck | `chassis_deck.scad` | 1 | 210×148 | ~45 g |
| 2 | Rear motor mount (L) | `rear_motor_mount.scad` | 1 | 45×35 | ~18 g |
| 3 | Rear motor mount (R) | mirror #2 | 1 | 45×35 | ~18 g |
| 4 | Rear axle bearing block | `rear_axle_block.scad` | 2 | 24×24 | ~8 g |
| 5 | Servo mount | `servo_mount.scad` | 1 | 50×24 | ~12 g |
| 6 | Steering link / horn ext | `steering_link.scad` | 1 | 70×12 | ~6 g |
| 7 | Front knuckle | `front_knuckle.scad` | 2 | 32×28 | ~10 g |
| 8 | Camera mast | `camera_mast.scad` | 1 | 40×120 | ~28 g |
| 9 | Battery tray | `battery_tray.scad` | 1 | 78×42 | ~15 g |
| 10 | Pi stack base + vent cover | `pi_stack_cover.scad` | 2 | 93×64 | ~12 g |
| 11 | Electronics shelf (optional) | `electronics_shelf.scad` | 1 | 90×56 | ~20 g |
| 12 | Practice pillar | `practice_pillar.scad` | 2+ | 50×50×100 | ~80 g each |

**Total printed (car only):** ~160–200 g PLA + ~300 g hardware/electronics → stay under **1.5 kg**.

---

## Deck layout (top view, mm from rear-left corner)

Origin: **rear-left** of deck upper surface.

| Component | X | Y | Size (L×W) |
|-----------|---|---|------------|
| Pi 3B+ (USB toward rear) | 55 | 46 | 85×56 |
| TB6612 driver | 140 | 68 | 25×20 |
| 3S LiPo (in tray) | 66 | 4 | ~70×38 (verify pack) |
| Servo (MG996 class) | 168 | 62 | ~40×20 body |
| Power switch (panel) | 8 | 120 | 20×13 cutout |
| Start button | 28 | 120 | 12 mm hole |
| Rear axle line | 40 | 74 | — |
| Front axle line | 40 | 74+175=249 → use **40, 74** rear / **215, 74** front from **rear** — see below |

**Clearer deck coordinates** (origin = center of rear axle):

| Item | X (fwd+) | Y (left+) |
|------|----------|-----------|
| Rear axle | 0 | 0 |
| Front axle | 175 | 0 |
| Pi center | 85 | −10 |
| Battery center | 70 | 0 |
| Camera mast base | 155 | 0 |

---

## Non-printed mechanical

| Part | Spec |
|------|------|
| Rear axle | **6 mm** steel rod, length **150 mm** (135 track + 15 end margins) |
| Front kingpin | **3 mm** shoulder screw or M3 bolt + bushing per knuckle |
| Steering tie rod | **2 mm** steel wire or M2 rod, length **~95 mm** |
| Motor coupling | Printed **motor_to_axle_coupler** or GT2 belt both motors → one 6 mm hub |
| Fasteners | M3×8 socket cap (deck), M3×12 (motors), M2×10 (servo horn) |
| Bearings (optional) | 6×15×5 mm flanged (608ZZ) on rear axle ends |

### Coupling both motors (WRO rule)

Both rear motors **must drive one axle**. Options:

1. **Single motor** on axle + second motor removed (waste of BOM), or  
2. **Two motors**, outputs joined by **toothed belt** to one 6 mm shaft hub (recommended), or  
3. **Rigid bar** clamping both motor shafts (only if shafts are perfectly aligned).

---

## Slicer settings (PLA or PETG)

| Setting | Deck / mounts | Camera mast | Pillars |
|---------|---------------|-------------|---------|
| Layer height | 0.2 mm | 0.2 mm | 0.24 mm |
| Walls | 4 | 3 | 3 |
| Infill | 20% gyroid | 15% | 15% |
| Top/bottom | 4 layers | 4 | 4 |
| Brim | 8 mm on deck | 4 mm | none |
| Material | PETG if hot car; else PLA+ | PLA+ | PLA |

Orient parts **flat** on bed. Camera mast: print **upright** (base on bed).

---

## Assembly order

1. Print deck + motor mounts + axle blocks → bolt motors, insert 6 mm axle through blocks.  
2. Mount servo + steering link + front knuckles; set neutral wheels straight.  
3. Print electronics shelf → standoffs M3 → Pi + Nano + TB6612.  
4. Battery tray under/forward of Pi; strap LiPo.  
5. Camera mast → Pi CSI ribbon route (no sharp bend).  
6. Wire switches on **left side** (easy judge access).  
7. Weigh → adjust if >1.3 kg.

---

## Fit check before printing all parts

Print **only** `chassis_deck.scad` first. Verify:

- [ ] Pi 3B+ holes align (M2.5 standoffs 58×49 mm pattern)  
- [ ] Wheels clear deck at full steer  
- [ ] 65 mm tire does not exceed **200 mm** total width (148 + tire overhang ≈ 174 mm ✓)  
- [ ] Length ≤ **300 mm** with bumper margin  

---

## Tuning parameters

Edit variables at top of each `.scad` file, re-export STL. Main globals in `cad/chassis_params.scad` (included by other files).

---

## Export STL (OpenSCAD)

```bash
# Install OpenSCAD, then:
openscad -o cad/stl/chassis_deck.stl cad/chassis_deck.scad
```

Or: Open file → **Render (F6)** → **File → Export → STL**.
