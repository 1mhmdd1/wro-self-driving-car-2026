# Hardware Bill of Materials (Starting from Scratch)

Budget target: **~$160–250 USD** with **Raspberry Pi 3B+ + Arduino Nano** (team choice).

All items must fit **300×200×300 mm** and **≤1.5 kg** total.

---

## Team architecture (Pi 3B+ + Arduino)

```
[Raspberry Pi 3B+]  --USB serial-->  [Arduino Nano]  --PWM-->  TB6612 driver
        |                                   |
    Pi Camera                           Servo (steer)
                                   2× DC motors (ONE axle)
```

| Board | Role |
|-------|------|
| **Pi 3B+** | Camera, lane/sign detection, mission logic |
| **Arduino Nano** | Motor PWM + steering servo (real-time drive) |

**Not allowed:** differential drive, omni wheels, wireless control during rounds.

Set `DRIVE_BACKEND = "arduino"` in `src/config.py` (default).

---

## Raspberry Pi 3B+ notes

| Topic | Guidance |
|-------|----------|
| Vision | 640×480, HSV lane/sign detection — no heavy ML |
| RAM | 1 GB — don’t run desktop apps during tests |
| Camera | Pi Camera v1/v2 (CSI) or USB webcam |
| Cooling | Small heatsink or fan under load |
| Pi OS | 64-bit Bookworm recommended |

Arduino handles PWM so the Pi can focus on OpenCV without motor timing jitter.

---

## Core Electronics (BOM)

| Qty | Part                                              | Purpose                             | Est. cost |
| --- | ------------------------------------------------- | ----------------------------------- | --------- |
| 1   | **Raspberry Pi 3B+**                              | Vision + planning (SBC)             | owned / ~$35 used |
| 1   | Pi Camera v2 or USB webcam                        | Lane & sign detection               | $10–25    |
| 1   | **Arduino Nano** (or Uno)                         | Motor PWM + servo (SBM)             | $5–12     |
| 1   | TB6612FNG or L298N motor driver                   | Drive motors                        | $5–8      |
| 2   | Geared DC motors (6V–12V, same model)             | Drive **one axle** via coupling/bar | $8–15     |
| 1   | Micro servo (metal gear, e.g. MG90S)              | Steering linkage                    | $5–10     |
| 1   | 2S LiPo 7.4V 1000–2200mAh + XT60                  | Main power                          | $15–25    |
| 1   | 5V buck converter (3A+)                           | Pi power from battery               | $5–8      |
| 1   | Power switch (panel mount)                        | WRO: one ON switch                  | $2        |
| 1   | Momentary push button                             | WRO: one START button               | $2        |
| —   | Jumper wires, solder, heat shrink                 |                                     | $10       |


---

## Mechanical


| Qty | Part                              | Notes                                                  |
| --- | --------------------------------- | ------------------------------------------------------ |
| 4   | Wheels (~60–70 mm diameter)       | Rubber; rear driven, front steered                     |
| 1   | Rear axle + motor mount           | Both motors drive **same axle** (belt or shared shaft) |
| 1   | Steering linkage                  | Servo → tie rod → front wheels (Ackermann)             |
| —   | PLA/PETG filament or 3 mm acrylic | Chassis plates                                         |
| —   | M3 screws, standoffs, bearings    | Keep weight low                                        |


**3D printing:** chassis base, camera mast, motor mounts, optional sign-colored practice pillars (50×50×100 mm).

---

## Tools

- Soldering iron, multimeter
- 3D printer access (university lab or print service)
- Laptop for Pi development
- Optional: small scale for weight check

---

## Practice Field (at home)

- Print **Future Engineers 2026 Mat** PDF from Mind Power (scale or tape key lines)
- White poster board / MDF 3.2×3.2 m is ideal; minimum: 2×2 m lane with black tape walls
- Make 2–4 pillars: red RGB ~(238,39,55), green ~(68,214,44), 50×50×100 mm
- Magenta parking barriers: 200×20×100 mm (or tape outline)

---

## Power Budget (rough)


| Load          | Current         |
| ------------- | --------------- |
| Pi 3B+        | ~0.8–1.2 A @ 5V |
| Arduino Nano  | ~0.05 A @ 5V (USB) |
| Motors (peak) | 2–3 A @ 7.4V    |
| Servo         | 0.5–1 A peak    |


Use thick motor wires; separate Pi ground reference carefully; add 100–470 µF cap near driver.

---

## Purchase Priority

1. Pi 3B+ — microSD 32GB+, flash Pi OS 64-bit
2. Arduino Nano + USB cable (Pi ↔ Nano)
3. TB6612 + 2× geared motors + servo
4. Pi Camera or webcam
5. 2S LiPo + 5V buck + power switch + start button
6. Wheels + 3D-print chassis
7. Spare motor, servo, USB cable
8. *(Later)* optional ranging — see below

Flash Arduino: `firmware/arduino_motor_driver/motor_driver.ino`

See `docs/CHASSIS.md` for layout constraints.

---

## Optional: LiDAR / Ranging (Phase 2+)

**Status:** Not required for first build. Add only after camera-based lane follow works.

WRO allows any sensors. LiDAR helps **wall distance and corridor centering** (Open Challenge) and **parking geometry** — but it does **not** detect red/green signs. Keep the camera as primary.

### When it’s worth adding

- Open Challenge runs are unstable in narrow (600 mm) sections
- You have **≥1 week** left after basic autonomy works
- Vehicle still under **1.5 kg** and **30×20×30 cm** with sensor mounted
- Extra budget available

### Option A — Side ToF (recommended if upgrading)

Cheaper, lighter, easier to integrate than full 2D LiDAR.


| Qty | Part                         | Purpose                  | Est. cost |
| --- | ---------------------------- | ------------------------ | --------- |
| 2   | VL53L0X or VL53L1X ToF (I2C) | Left/right wall distance | $6–14     |
| —   | I2C level shifter if needed  | 3.3 V Pi ↔ sensors       | $2        |


Mount one sensor per side, angled slightly toward walls. Fuse with camera in software (`src/sensors/ranging.py`).

### Option B — 2D LiDAR (only if budget allows)


| Qty | Part                           | Purpose                   | Est. cost |
| --- | ------------------------------ | ------------------------- | --------- |
| 1   | RPLidar A1 / YDLidar X4 / LD06 | 360° scan, wall following | $80–150   |


**Tradeoffs:** heavier, taller, uses USB UART, more code (wall extraction from scan). Mount low and forward; check weight before committing.

### Wiring (optional sensors → Pi only)

```
Pi I2C (GPIO 2/3)  →  VL53L0X left, VL53L0X right
Pi USB             →  2D LiDAR (if used) — separate from Arduino serial
```

All competition comms between drive controller and Pi remain **wired**. Disable Wi-Fi/Bluetooth on Pi during rounds regardless of LiDAR type.

### Software

Set `ENABLE_RANGING = True` in `src/config.py` when hardware is installed. See `docs/SOFTWARE.md` → Sensor fusion.

### Decision log (fill in journal)


| Date | Decision          | Reason                                |
| ---- | ----------------- | ------------------------------------- |
|      | Skip LiDAR for v1 | Camera-first; budget/timeline         |
|      | Add ToF / LiDAR   | Open Challenge wall errors; weight OK |


