# car_assembly.scad — how to view it

This file is **only** for checking that parts fit in 300×200 mm.  
It will **not** look like the poster (that is a Blender-style render).

## Steps (do in order)

1. Open `car_assembly.scad`
2. Press **F6** (full render — wait until done)
3. Menu **View → Perspective** (not Orthographic)
4. **Ctrl+Shift+C** (center)
5. **Left-drag** until you see a 3/4 angle (~45°)

## What “correct” looks like

| Angle | You should see |
|-------|----------------|
| **Top** | 4 wheels **outside** a narrow rectangle deck |
| **Side** | Two plates with **gap** between; parts in the gap |
| **3/4** | Camera mast **on** front deck edge (not floating) |

Layout matches poster:

```
TOP (front = +X →):
  ○  ┌─────────────┐  ○
  ○  │ cam  servo  │  ○   wheels OUTSIDE
  ○  │  Pi+Ard stack│  ○
  ○  │   battery   │  ○
  ○  └─────────────┘  ○

SIDE:
  wheels — bottom plate — [motor] — top plate — [Pi stack] — camera
```

## If wheels look like flat boxes

- You are in **F5** only → use **F6**
- You are in **Orthographic** top/side view → switch to **Perspective** and rotate
- File not reloaded → **File → Reload**

## For printing

Do **not** export `car_assembly.scad`.

| Print first | File |
|-------------|------|
| Main plate | `chassis_deck.scad` → F6 → Export STL |
| Pi stack | `pi_stack_cover.scad` — export twice (`PART = "cover"` then `"base"`) |
| Camera | `camera_mast.scad` |
| Motors | `rear_motor_mount.scad` |

Real **65 mm RC wheels** + PETG parts = what the poster shows.
