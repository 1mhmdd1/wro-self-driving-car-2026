# Hardware — Bill of Materials & Architecture

**Architecture:** Raspberry Pi 3B+ only (no Arduino / secondary MCU for drive).  
**Constraints:** vehicle ≤ **300 × 200 × 300 mm**, mass ≤ **1.5 kg**.  
**Mobility:** Ackermann front steering · single rear driven axle (RWD).

Authoritative pin map: `src/robot/pins.py`  
Wiring diagrams: [wiring/diagrams.md](../wiring/diagrams.md), [schemes/](../schemes/)

---

## System block diagram

```
[3S LiPo] --[rocker switch]--+-- TB6612 VM (motor rail)
                             +-- Buck IN → 5 V OUT → Pi / TB6612 VCC / servo
                             +-- common GND (star)

[Raspberry Pi 3B+]
    ├── CSI Camera Module 2          → pillars + parking (OpenCV)
    ├── GPIO → TB6612 (PWM/AIN/STBY) → geared DC motor → rear axle
    ├── GPIO → MG996 servo           → Ackermann steering
    ├── GPIO → 4× HC-SR04            → front / FL / FR / back
    ├── GPIO → TCS3200               → orange/blue section lines
    ├── GPIO → encoder A/B           → distance / stall
    └── GPIO → START button          → challenge select + start
```

**Not used on the competition vehicle:** Arduino, side L/R ultrasonics, MPU-6050, VL53 ToF array (evaluated earlier; removed to save weight and wiring).

**Not allowed by rules:** differential-only drive, omni wheels, wireless control during scored rounds.

---

## Core electronics (BOM)

| Qty | Part | Purpose | Est. cost |
| --- | ---- | ------- | --------- |
| 1 | Raspberry Pi 3B+ + microSD | All compute, vision, drive logic | owned / ~$35 used |
| 1 | Raspberry Pi Camera Module 2 (CSI) | Red/green pillars, magenta parking | $15–25 |
| 1 | TB6612FNG motor driver | Rear motor PWM | $5–8 |
| 1 | Geared DC motor 25GA-370 class + encoder | Single rear axle drive | $8–15 |
| 1 | MG996-class metal servo | Steering | $8–12 |
| 4 | HC-SR04 ultrasonic | Front, FL (~10°), FR (~10°), back | $8–12 |
| 1 | TCS3200 color sensor | Floor orange/blue section lines | $3–6 |
| 1 | 3S LiPo (~11.1 V) + connector | Main energy | $15–30 |
| 1 | 5 V buck converter (≥3 A) | Logic / Pi / servo rail | $5–8 |
| 1 | Panel rocker switch | Master ON/OFF | $2 |
| 1 | Momentary push button | START (BCM 17) | $2 |
| — | Jumpers, solder, heat shrink, standoffs | Assembly | $10 |

---

## Mechanical

| Qty | Part | Notes |
| --- | ---- | ----- |
| 4 | Wheels ~65 mm | Rubber; rear driven, front steered |
| 1 | Rear axle + coupler / bracket | One motor → one axle (`cad/motor_to_axle_coupler.scad`, `cad/rear_axle_block.scad`) |
| 1 | Ackermann steering linkage | Servo → tie rods → front knuckles |
| 1 | Camera mast | Height / tilt printable (`cad/camera_mast.scad`) |
| — | PLA/PETG chassis parts | See `docs/CHASSIS.md`, `cad/` |
| — | M3 hardware, bushings | Keep mass under 1.5 kg |

Practice pillars (optional): red RGB ~(238, 39, 55), green ~(68, 214, 44), 50×50×100 mm — `cad/practice_pillar.scad`.

---

## Raspberry Pi 3B+ notes

| Topic | Guidance |
|-------|----------|
| Vision | Picamera2 + OpenCV; official HSV bands in `src/v2/v2_vision.py` |
| RAM | 1 GB — avoid desktop apps during runs |
| Camera | CSI Module 2 (IMX219); mast height/tilt tuned for FOV |
| Cooling | Heatsink recommended under sustained OpenCV load |
| OS | Raspberry Pi OS 64-bit Bookworm |
| RF | Wi-Fi/Bluetooth **blocked** before scored rounds (`other/competition-rf.md`) |

Drive PWM and servo are generated on the Pi (`gpiozero`). Mission loops are sized so ultrasonic + vision remain responsive; stall detection uses the encoder.

---

## Power budget (rough)

| Load | Current |
| ---- | ------- |
| Pi 3B+ | ~0.8–1.2 A @ 5 V |
| Camera | ~0.2 A @ 5 V |
| Motor peak | 2–3 A @ pack voltage |
| Servo peak | 0.5–1 A @ 5 V |

Use thick motor leads; add 100–470 µF near the driver; never feed pack voltage into Pi 5 V or TB6612 logic VCC.

---

## Pin map (BCM) — current vehicle

| Function | GPIO |
|----------|------|
| TB6612 PWMA / AIN1 / AIN2 / STBY | 12 / 5 / 6 / 13 |
| Steering servo | 18 |
| START button | 17 |
| Encoder A / B | 16 / 20 |
| US front TRIG/ECHO | 23 / 24 |
| US front-left TRIG/ECHO | 19 / 26 |
| US front-right TRIG/ECHO | 15 / 8 |
| US back TRIG/ECHO | 11 / 14 |
| TCS3200 S2 / S3 / OUT | 21 / 27 / 25 |

Full table with physical pin numbers: [wiring/diagrams.md](../wiring/diagrams.md).

### Calibration constants (`pins.py`)

| Constant | Typical | Role |
|----------|---------|------|
| `WHEEL_DIAMETER_MM` | 65.0 | Distance from encoder |
| `PULSES_PER_REV` | 220.0 | Encoder scale |
| `STEER_TRIM_DEG` | 0.0 | Straight-line bias |
| `MAX_STEER_DEG` | 38.0 | Mechanical limit |
| `US_OFFSET_CM` | 2.5 | Sensor mount offset |

---

## Tools

- Soldering iron, multimeter  
- 3D printer (or print service)  
- Laptop for deploy / practice logs  
- Scale for mass check  

---

## Practice field

- Official-style white mat, black walls, 20 mm orange/blue section lines  
- Prefer official CMYK colours from WRO 2026 rules (not pastel practice tape)  
- Red / green pillars and magenta parking outline for Obstacle  

---

## Purchase / build priority

1. Pi 3B+ + microSD + Camera Module 2  
2. TB6612 + geared motor + MG996 + wheels / axle  
3. 3S LiPo + 5 V buck + switch + START button  
4. Four HC-SR04 + TCS3200  
5. Print chassis / mast / coupler from `cad/`  
6. Spares: servo, motor, wires, SD card  

---

## Decision log (sensors removed)

| Decision | Reason |
|----------|--------|
| Pi-only drive (no Arduino) | Fewer boards, one codebase, USB serial removed as failure point |
| Drop side US + IMU + ToF | Front trio + back sufficient for Open; camera owns pillars/parking |
| Keep TCS3200 | Reliable lap counting on official orange/blue lines |
| Camera mast iterations | Improve FOV for pillars without exceeding height envelope |
