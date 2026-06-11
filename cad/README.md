# CAD Files

## Quick start (OpenSCAD)

1. Install [OpenSCAD](https://openscad.org/) — you have 2021.01, that works.
2. Click **Open** (not New) → go to your project folder:
   `C:\Users\user\Projects\wro-self-driving-car-2026\cad\`
3. **See the whole car:** open `car_assembly.scad` → press **F5** (preview) or **F6** (render).
4. **Edit sizes:** open `chassis_params.scad`, change numbers, save, then reload other files (F5).
5. **Print one part:** open e.g. `chassis_deck.scad` → **F6** → **File → Export → Export as STL** → save to `cad/stl/`.

### Keys

| Key | Action |
|-----|--------|
| **F5** | Preview (fast, good for editing) |
| **F6** | Full render (required before STL export) |
| Mouse drag | Rotate view |
| Scroll | Zoom |
| **Ctrl+Shift+C** | Center camera on model |

### Which file to open?

| Goal | File |
|------|------|
| Visualize full robot | `car_assembly.scad` |
| Change wheelbase, deck size, etc. | `chassis_params.scad` |
| Export part for printing | `chassis_deck.scad`, `camera_mast.scad`, … |

## Parts

| File | Purpose |
|------|---------|
| `chassis_params.scad` | All dimensions (wheelbase, deck size, Pi holes) |
| `chassis_deck.scad` | Main plate — **print this first** |
| `rear_motor_mount.scad` | TT motor bracket ×2 (mirror one) |
| `servo_mount.scad` | MG90S steering servo |
| `steering_link.scad` | Servo horn → tie rod |
| `front_knuckle.scad` | Front wheel pivot ×2 |
| `camera_mast.scad` | Pi Camera v2, 12° tilt |
| `battery_tray.scad` | 2S LiPo strap tray |
| `pi_stack_cover.scad` | Pi vent lid + Arduino base (`PART = "cover"` or `"base"`) |
| `electronics_shelf.scad` | Optional Pi cable tray |
| `practice_pillar.scad` | WRO sign 50×50×100 mm |

## Command-line export

```bash
openscad -o stl/chassis_deck.stl chassis_deck.scad
```

Document slicer settings in the engineering journal.
