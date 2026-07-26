# Software Architecture

**Platform:** Raspberry Pi 3B+, Python 3  
**Drive:** Pi GPIO → TB6612 + servo (`src/robot/drive.py`) — no Arduino on the competition vehicle  
**Legacy note:** `DRIVE_BACKEND = "arduino"` and `src/comms/serial_bridge.py` remain in-tree for historical experiments only; competition entry uses the Pi GPIO stack.

---

## Overview

```
┌──────────────────────────────────────────────────────────────┐
│  Raspberry Pi 3B+ (Python)                                    │
│                                                                │
│  START GPIO17 ──► start_select (1× Open / 2× Obstacle)        │
│                         │                                      │
│                         ▼                                      │
│                   main / v2_runner                             │
│                    │            │                              │
│            ┌───────┘            └────────┐                     │
│            ▼                             ▼                     │
│     Open mission                  Obstacle mission             │
│     (V2 → fallback V1)            (V2 → fallback V1)           │
│            │                             │                     │
│   ultrasonics + TCS + encoder     + CSI camera (pillars/park)  │
│            │                             │                     │
│            └──────────► drive.py (throttle / steer) ◄──────────┘
│                         TB6612 + MG996                         │
└──────────────────────────────────────────────────────────────┘
```

---

## Entry points

| Command | Role |
|---------|------|
| `python3 -m main` | Competition: wait for START presses, run selected challenge |
| `python3 -m main --mode open --no-button` | Practice Open without button |
| `python3 -m main --mode obstacle --no-button` | Practice Obstacle without button |
| `python3 -m main --v1` | Force baseline missions (skip V2) |
| `python3 -m run_open` | Open CLI (`--cw`, `--speed`, `--timeout`, `--laps`) |
| `python3 -m run_obstacle` | Obstacle CLI |

Deploy helpers for practice sync from a PC: `scripts/deploy_open_run.py`, `scripts/deploy_obstacle_run.py`, `scripts/stop_pi_run.py`.

---

## Challenge select (START button)

After power-on, software waits for presses on **BCM 17** (active-low):

| Presses in ~2 s window | Challenge |
|------------------------|-----------|
| 1 | Open |
| 2 | Obstacle |

Then the selected mission starts autonomously.

---

## Modes / mission states

| Mode | Behavior |
|------|----------|
| Wait | Idle until START selection |
| Open | Front-trio wall follow + corner FSM; TCS section lines → laps; stop after N laps / timeout |
| Obstacle | Open-style walls + camera red/green pass side; after 3 laps → parking (V2) |
| Done | Motors stopped |

### Open FSM (conceptual)

`CRUISE` → wall clearance OK, gentle steer from FL/FR  
`CORNER` → front threat / asymmetry → commit turn  
`HOLD` / `REVERSE` → peel or reverse when too close; back US blocks unsafe reverse  

Lap rule: **four official section-line crossings = one lap** (orange or blue via TCS3200).

### Obstacle additions

1. Detect red / green pillars (HSV + geometry filters).  
2. Red → pass **right**; green → pass **left** (short steer commit).  
3. Ultrasonics remain the collision safety layer.  
4. **Parking (V2):** magenta detection → align → reverse swing → straighten → stop.

---

## Package map

```
src/
  main.py
  run_open.py
  run_obstacle.py
  config.py                 # backend flags / shared toggles
  robot/
    pins.py                 # BCM map + mechanical constants
    drive.py                # TB6612 + servo
    ultrasonic.py           # HC-SR04
    encoder.py
    color_tape.py           # TCS3200
    vision.py               # baseline pillars
    mission_open.py         # Open V1
    mission.py              # Obstacle V1
    start_select.py
  v2/
    v2_runner.py            # V2 with V1 fallback
    v2_mission_open.py
    v2_mission_obstacle.py  # + parking stages
    v2_vision.py            # official colour HSV
```

### Module ↔ hardware

| Module | Hardware |
|--------|----------|
| `drive.py` | TB6612 + servo GPIO 18 |
| `ultrasonic.py` | Front / FL / FR / back |
| `color_tape.py` | TCS3200 |
| `vision.py` / `v2_vision.py` | CSI camera |
| `encoder.py` | Motor encoder |
| `start_select.py` | Button GPIO 17 |
| missions | Logic only |

---

## Vision pipeline

1. Capture frame (Picamera2).  
2. Optional CLAHE / blur (V2).  
3. HSV masks: red (wrap-around hue), green, magenta.  
4. Contour filter: area, aspect, vertical position.  
5. Output: strongest pillar colour + strength; magenta for parking stages.

Tune under practice lighting; re-check during official practice when allowed. Official RGB targets are documented in the README and WRO 2026 rules §13.

---

## Config & calibration

| Location | What to tune |
|----------|--------------|
| `src/robot/pins.py` | Pins, wheel diameter, encoder pulses, steer trim, US offset |
| `src/config.py` | Backend / feature flags (competition: `DRIVE_BACKEND = "pi_gpio"`) |
| Mission CLIs | `--speed`, `--timeout`, `--laps`, `--cw` / `--ccw` |
| `v2_vision.py` | HSV ranges if venue lighting differs |

---

## Running on the Pi

```bash
cd /home/pi/wro
sudo rfkill block wifi
sudo rfkill block bluetooth
PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 python3 -m main
```

Dependencies typically via apt: `python3-opencv`, `python3-picamera2`, `python3-gpiozero`.

---

## Design notes (for judges)

- **Why Pi-only:** one language, no USB serial jitter between boards, simpler power and failure analysis.  
- **Why V2 + V1 fallback:** enhanced perception/parking without risking a hard failure if V2 import fails on the day.  
- **Why ultrasonics + camera:** walls are geometric (range); signs and parking colours are visual (HSV).  
- **Why TCS3200 for laps:** floor lines are thin and lighting-sensitive for the camera alone; a dedicated colour sensor is reliable for section counting.
