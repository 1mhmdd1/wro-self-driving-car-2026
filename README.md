# WRO Future Engineers 2026 — Team Zero One

**Team:** Zero One  
**Members:** Mohamad Ibrahim · Rim Wehbe · Rayan Hamze  
**Category:** Future Engineers (Self-Driving Cars)  
**Season:** 2026  
**Event:** World Robot Olympiad Lebanon 2026 · Rachid Karami International Fair, Tripoli  
**Compute:** Raspberry Pi 3B+ only (no secondary MCU for actuation)  
**Steering:** Ackermann · **Drive:** single rear axle (RWD) · TB6612 + MG996

This public repository contains the engineering documentation and source code for our autonomous vehicle competing in the **Open Challenge** and **Obstacle Challenge**. The vehicle drives without human teleoperation during scored rounds: one power switch, one start button, then hands off.

---

## Quick links

| Resource | Location |
|----------|----------|
| Hardware / BOM | [docs/HARDWARE.md](docs/HARDWARE.md) |
| Software architecture | [docs/SOFTWARE.md](docs/SOFTWARE.md) |
| Chassis & 3D print | [docs/CHASSIS.md](docs/CHASSIS.md), [docs/CHASSIS_3D_PRINT.md](docs/CHASSIS_3D_PRINT.md) |
| Wiring | [wiring/diagrams.md](wiring/diagrams.md), [schemes/](schemes/) |
| CAD / models | [cad/](cad/), [models/](models/) |
| Team roles & timeline | [docs/TEAM_ROLES.md](docs/TEAM_ROLES.md), [docs/TIMELINE.md](docs/TIMELINE.md) |
| Competition checklist | [docs/COMPETITION_CHECKLIST.md](docs/COMPETITION_CHECKLIST.md) |
| Engineering journal | [docs/engineering-journal/](docs/engineering-journal/) |
| Team photos | [t-photos/](t-photos/) |
| Vehicle photos | [v-photos/](v-photos/) |
| Demo videos | [video/video.md](video/video.md) |
| Official WRO rules | [WRO 2026 FE General Rules (PDF)](https://wro-association.org/wp-content/uploads/WRO-2026-Future-Engineers-Self-Driving-Cars-General-Rules.pdf) |

---

## 1. Challenge overview

We designed and programmed a compact autonomous car for the official WRO Future Engineers field.

### Open Challenge
Complete **three laps** of the randomized inner-wall layout. Navigation uses the front ultrasonic trio for corridor following and cornering, with the rear ultrasonic used only for reverse safety. Floor **section lines** (official orange and blue, 20 mm) are detected with a TCS3200 color sensor: **four section crossings = one lap**. The vehicle stops after the target lap count or a safety timeout.

### Obstacle Challenge
Complete **three laps** while managing traffic signs: **red parallelepiped → pass on the right**, **green parallelepiped → pass on the left** (camera + OpenCV). Ultrasonics protect against wall collisions during a dodge. After three laps the software enters a **parallel parking** sequence guided by the official **magenta** parking limits, using camera detection of magenta plus back/front ranging for a controlled reverse park.

### Start procedure (competition)
1. Place the vehicle fully inside the start zone; controllers OFF until check is complete.  
2. Power **ON** (single master switch).  
3. **START button (BCM GPIO 17):**  
   - **One press** within a 2-second window → Open Challenge  
   - **Two presses** within that window → Obstacle Challenge  
4. After selection the mission auto-starts; hands remain off — fully autonomous.

---

## 2. Mobility

**Motivation:** Rules require Ackermann-style (or equivalent non-differential-only) steering. A single driven rear axle keeps mechanical coupling simple and rule-compliant.

| Element | Implementation |
|---------|----------------|
| Steering | Front Ackermann linkage actuated by MG996-class servo |
| Drive | Geared DC motor (25GA-370 class) on one rear axle via coupler |
| Motor driver | TB6612FNG (PWM + AIN1/AIN2 + STBY) from Pi GPIO |
| Feedback | Quadrature encoder on motor for distance and stall detection |
| Limits | Vehicle kept within ≤300×200×300 mm and ≤1.5 kg |

Calibration parameters live in `src/robot/pins.py` (`WHEEL_DIAMETER_MM`, `PULSES_PER_REV`, `STEER_TRIM_DEG`, `MAX_STEER_DEG`, `US_OFFSET_CM`).

Open navigation uses a finite state machine: **CRUISE / CORNER / HOLD / REVERSE**. Obstacle mode adds a vision overlay that commits a pass-side steer when a strong red or green pillar is detected, while ultrasonics continue to enforce wall clearance.

---

## 3. Power

| Item | Role |
|------|------|
| 3S LiPo (~11.1 V nominal) | Primary energy |
| Panel rocker switch | Single master ON/OFF for judges |
| Buck converter → 5 V | Pi logic, servo, TB6612 logic VCC |
| Motor VM rail | Switched pack voltage to TB6612 VM |

Common ground is star-tied. The Pi never receives raw pack voltage. Detailed power tree: [wiring/diagrams.md](wiring/diagrams.md).

**Competition RF policy:** Wi-Fi and Bluetooth on the Pi are disabled before scored rounds (see [other/competition-rf.md](other/competition-rf.md)).

---

## 4. Sensing

| Sensor | Qty | Role |
|--------|-----|------|
| HC-SR04 ultrasonic | 4 | Front center, front-left (~10°), front-right (~10°), back |
| Raspberry Pi Camera Module 2 (CSI / IMX219) | 1 | Red/green pillars, magenta parking |
| TCS3200 color sensor | 1 | Orange/blue floor section lines |
| Wheel encoder | 1 | Distance / stall |

Side L/R ultrasonics and IMU were evaluated and **removed** from the final vehicle to reduce weight, wiring complexity, and failure modes. The active set is front-trio + back only.

### Official WRO field colours (rules §13)

| Element | Specification |
|---------|----------------|
| Track | White |
| Walls | Black |
| Orange section lines | CMYK (0, 60, 100, 0), 20 mm ≈ RGB (255, 102, 0) |
| Blue section lines | CMYK (100, 80, 0, 0), 20 mm ≈ RGB (0, 51, 255) |
| Red traffic sign | RGB (238, 39, 55) |
| Green traffic sign | RGB (68, 214, 44) |
| Parking limits | Magenta RGB (255, 0, 255) |

Printed mats can differ slightly from CMYK; we calibrate sensors under practice lighting and re-check during official practice time when allowed.

---

## 5. Software architecture

All high-level logic and actuation run on the **Raspberry Pi 3B+** in Python 3 with `gpiozero`, `Picamera2`, and OpenCV.

```
src/
  main.py                 Competition entry (button select → challenge)
  run_open.py             Open Challenge CLI
  run_obstacle.py         Obstacle Challenge CLI
  robot/
    pins.py               BCM pin map + mechanical constants
    drive.py              TB6612 + steering servo
    ultrasonic.py         HC-SR04 array
    encoder.py            Distance / stall
    color_tape.py         TCS3200 orange/blue (and debug modes)
    vision.py             Baseline pillar perception
    mission_open.py       Open FSM (baseline V1)
    mission.py            Obstacle FSM (baseline V1)
    start_select.py       GPIO17 1× / 2× challenge selector
  v2/
    v2_runner.py          Try V2 stack, fall back to V1 on failure
    v2_mission_open.py    Enhanced Open
    v2_mission_obstacle.py Enhanced Obstacle + multi-stage parking
    v2_vision.py          Tuned OpenCV ranges for official colours
cad/                      OpenSCAD sources + STL exports
wiring/                   Power and signal documentation
```

### Baseline (V1) vs enhanced (V2)

- **V1** is our field-proven baseline navigator (Open wall FSM; Obstacle with pillar overlay).  
- **V2** adds stronger perception (CLAHE / morphology / official HSV bands) and a **multi-stage parking FSM** after three Obstacle laps.  
- Default launch uses **V2 with automatic fallback to V1** if V2 fails to import or initialize, so a perception regression does not brick the competition entry. Force baseline with `python3 -m main --v1`.

### Module ↔ hardware mapping

| Software | Hardware |
|----------|----------|
| `robot/drive.py` | TB6612 PWMA/AIN1/AIN2/STBY + servo pin 18 |
| `robot/ultrasonic.py` | Front / FL / FR / back HC-SR04 |
| `robot/color_tape.py` | TCS3200 S2/S3/OUT |
| `robot/vision.py`, `v2/v2_vision.py` | CSI camera |
| `robot/encoder.py` | Motor encoder A/B |
| `robot/start_select.py` | START button GPIO 17 |
| `mission_open` / `mission` / `v2_*` | Mission logic only (no extra boards) |

---

## 6. Repository layout (WRO documentation template)

Aligned with the [official FE GitHub template](https://github.com/World-Robot-Olympiad-Association/wro2022-fe-template):

| Folder | Contents |
|--------|----------|
| `t-photos/` | Official team photo + one informal team photo |
| `v-photos/` | Vehicle: front, rear, left, right, top, bottom |
| `video/` | Links to YouTube demos (≥30 s autonomous each challenge) |
| `schemes/` | Wiring / schematic references |
| `models/` | Pointers to printable CAD |
| `other/` | Extra notes (RF disable, BOM snapshot, pinout) |
| `src/` | Source code |
| `cad/` | 3D design sources |
| `docs/` | Engineering write-ups |

---

## 7. Build, deploy, and run

### Hardware assembly
1. Print / assemble chassis parts from `cad/` (see `docs/CHASSIS_3D_PRINT.md`).  
2. Mount Pi, TB6612, servo, ultrasonics, TCS3200, camera mast.  
3. Wire per `wiring/diagrams.md` and `schemes/README.md`.  
4. Verify dimensions and mass.

### Raspberry Pi software

```bash
sudo apt update
sudo apt install -y python3-opencv python3-picamera2 python3-gpiozero git
git clone <THIS_PUBLIC_REPO_URL>
cd wro-self-driving-car-2026
# Optional: pip install -r requirements.txt for any extra deps
```

Enable the CSI camera (`raspi-config`). Place code under `/home/pi/wro` (or keep the clone path). From a development PC you may sync `src/` with the provided deploy scripts under `scripts/` for practice only.

### Competition launch (on vehicle)

```bash
cd /home/pi/wro
PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 python3 -m main
```

Practice / debug (not required for judges):

```bash
python3 -m main --mode open --no-button --cw
python3 -m main --mode obstacle --no-button --cw
python3 -m run_open --cw --speed 0.88 --timeout 180 --laps 3
python3 -m run_obstacle --cw --speed 0.78 --timeout 180 --laps 3
```

### Disable wireless before a scored round

```bash
sudo rfkill block wifi
sudo rfkill block bluetooth
# verify: rfkill list
```

Documented again in `other/competition-rf.md`.

---

## 8. Obstacle management (summary)

1. **Perception:** HSV masks for red (wrap-around hue) and green pillars; filter by area, aspect, and bottom position in frame.  
2. **Decision:** Red → positive steer (pass right); green → negative steer (pass left); short commit lock when strength is high.  
3. **Safety:** Front / FL / FR ultrasonics slow, corner, peel, or reverse (WALL_HUG) if threat is too close; back ultrasonic blocks reverse if rear is obstructed.  
4. **Parking (enhanced stack):** After three laps, detect magenta, align, reverse-swing, straighten, stop inside the parking limits.

---

## 9. Media checklist (team must complete)

Fill these before documentation deadline:

- [ ] `t-photos/` — official group photo + funny team photo  
- [ ] `v-photos/` — six clear vehicle photos  
- [ ] `video/video.md` — YouTube URLs: Open ≥30 s autonomous; Obstacle ≥30 s autonomous (parking preferred)  
- [ ] Expand engineering journal entries under `docs/engineering-journal/`  
- [ ] Keep GitHub **public**; at least three meaningful commits spaced as required by WRO (≈2 months / 1 month / 2 weeks before competition)

---

## 10. Design process (short)

We iterated mechanical mounts (camera mast height/tilt, axle coupler, rear axle block), ultrasonic placement, and software FSMs on a practice field. Software evolved from a reactive front-trio Open navigator to an Obstacle mode with camera pillars, then an enhanced stack with parking. Documentation in `docs/` and commit history record those iterations for judges.

Team organisation: see [docs/TEAM_ROLES.md](docs/TEAM_ROLES.md). Day-of procedure: [docs/COMPETITION_CHECKLIST.md](docs/COMPETITION_CHECKLIST.md).

---

## 11. License

- Source code: MIT (unless otherwise noted in file headers).  
- Documentation and photos: CC-BY 4.0.  
- Third-party references used only for learning; competition vehicle code and CAD in this repository are our team’s implementation for our hardware.

---

## 12. Team — Zero One

| Name | Role |
|------|------|
| Mohamad Ibrahim | Project lead — mechanical, software, integration (day-one through competition stack) |
| Rim Wehbe | Wiring & electrical support |
| Rayan Hamze | Testing & field / documentation support |
| Coach (non-coding) | Mentoring / logistics only |

---

*This repository is intended to remain publicly accessible for at least twelve months after the competition, consistent with WRO Future Engineers documentation rules. Judges should treat GitHub as the primary documentation source; a hard copy may be provided at international finals as required.*
