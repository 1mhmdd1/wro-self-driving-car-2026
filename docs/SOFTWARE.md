# Software Architecture

## Drive backends

Set `DRIVE_BACKEND` in `src/config.py`:

| Value | Hardware | When to use |
|-------|----------|-------------|
| `"arduino"` | **Pi 3B+ + Arduino Nano** | **Team default** — vision on Pi, motors on Arduino |
| `"pi_gpio"` | Pi only (no Arduino) | Alternate; requires `pigpio` on Pi |

## Overview

```
┌─────────────────────────────────────────────────────────┐
│  Raspberry Pi (Python)                                   │
│  ┌──────────┐  ┌────────────┐  ┌─────────────────────┐  │
│  │ Camera   │→ │ Vision     │→ │ State machine       │  │
│  │ capture  │  │ lane/signs │  │ OPEN / OBSTACLE /   │  │
│  └──────────┘  └────────────┘  │ PARK                │  │
│                                 └──────────┬──────────┘  │
│  ┌──────────┐  ┌────────────┐             │ throttle,   │
│  │ Start    │→ │ main loop  │─────────────┘ steer       │
│  │ button   │  └────────────┘             serial        │
└────────────────────────────────────────────┬────────────┘
                                             │ USB
┌────────────────────────────────────────────▼────────────┐
│  Arduino (C++)                                           │
│  Parse "T,<throttle>,-100..100 S,<angle>,-30..30\n"     │
│  → motor PWM + servo                                     │
└─────────────────────────────────────────────────────────┘
```

## Modes

| Mode | Trigger | Behavior |
|------|---------|----------|
| `WAIT` | After power on | Idle until START button |
| `OPEN` | Challenge type | Lane follow, 3 laps, no signs |
| `OBSTACLE` | Challenge type | Lane + red/green rules + parking |
| `DONE` | 3 laps or timeout | Stop motors |

## Vision Pipeline

1. **Lane:** ROI trapezoid → white mask (HSV or LAB) → centroid / line fit → lateral error
2. **Signs:** HSV blobs for red/green pillars → choose lane offset target
3. **Parking:** Detect magenta barriers + gap width → align + reverse arc

Tune colors on **your** printed mat under **your** lighting (competition allows calibration in practice only, not sensor tuning by moving parts at start).

## Serial Protocol (Pi → Arduino)

```
T,<int>    throttle -100..100 (negative = reverse)
S,<int>    steering -30..30 degrees equivalent
STOP       emergency stop
PING       heartbeat → PONG
```

## Optional sensor fusion (LiDAR / ToF)

Disabled by default (`ENABLE_RANGING = False` in `config.py`). Enable when optional hardware is mounted.

```
Camera  →  lane error, sign color, parking visuals  (always)
ToF/LiDAR  →  left/right wall distance  (optional)
                    ↓
            fuse_errors(camera_err, range_err)  →  PID  →  steer
```

| Source | Best for | Not for |
|--------|----------|---------|
| Camera | White lane, red/green pillars, magenta parking | Accurate wall distance in glare |
| ToF (side) | Corridor centering, 600 mm vs 1000 mm width | Sign colors |
| 2D LiDAR | Open Challenge wall follow, corner geometry | Sign colors |

**Fusion rule of thumb:** use camera for steering unless `lane.confidence < 0.3`, then blend in ranging:

```python
# see src/sensors/ranging.py
steer_cmd = pid.update(fused_lateral_error(lane, ranging), dt)
```

Implement and tune only after `main.py` runs reliably with camera alone.

## Config

Edit `src/config.py` for PID gains, color thresholds, ranging enable flag, lap counter GPIO if used.

## Running on Pi

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/main.py --mode open
```

Disable Wi-Fi/Bluetooth before rounds (WRO):

```bash
sudo rfkill block wifi
sudo rfkill block bluetooth
```

## Testing Without Car

```bash
pytest tests/
python src/main.py --mock-serial --mode open
```
