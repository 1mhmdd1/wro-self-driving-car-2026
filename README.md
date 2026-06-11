# WRO Future Engineers 2026 — Self-Driving Car (Lebanon)

Team project for **World Robot Olympiad Lebanon 2026**, Future Engineers category.  
**Competition:** July 26, 2026 · Rachid Karami International Fair, Tripoli.

## Quick Links

| Resource | Location |
|----------|----------|
| Master timeline | [docs/TIMELINE.md](docs/TIMELINE.md) |
| Parts list (BOM) | [docs/HARDWARE.md](docs/HARDWARE.md) |
| Chassis design | [docs/CHASSIS.md](docs/CHASSIS.md) |
| Software architecture | [docs/SOFTWARE.md](docs/SOFTWARE.md) |
| Team roles | [docs/TEAM_ROLES.md](docs/TEAM_ROLES.md) |
| Competition day checklist | [docs/COMPETITION_CHECKLIST.md](docs/COMPETITION_CHECKLIST.md) |
| Engineering journal template | [docs/engineering-journal/TEMPLATE.md](docs/engineering-journal/TEMPLATE.md) |
| Official WRO rules | [Google Drive PDF](https://drive.google.com/file/d/1y7aYGgJpOiP1VpGFuQUMWU3z6K6HyX0M/view) |
| Registration | [Google Form](https://forms.gle/hQiL2pGAAzXwd5pz7) |

## Repository Structure

```
firmware/arduino_motor_driver/   Arduino: PWM drive + servo (SBM)
src/
  main.py                        Pi main loop + state machine
  vision/                        Lane, signs, parking
  control/                       PID, mission states
  comms/                         USB serial to Arduino
docs/                            Guides, timeline, journal template
cad/                             STL/STEP chassis files
wiring/                          Power and signal diagrams
scripts/calibrate_camera.py      HSV tuning tool
tests/                           Unit tests
```

## System Overview

Autonomous vehicle for WRO **Time Attack** challenges:

1. **Open Challenge** — 3 laps, random inner wall layout (600 mm or 1000 mm corridors).
2. **Obstacle Challenge** — 3 laps with red/green pillars (keep red on right, green on left), then parallel parking.

**Compute split (team setup):**

- **Raspberry Pi 3B+** — camera, lane/sign detection, planning (SBC).
- **Arduino Nano** — motor PWM and steering servo (SBM).
- **USB serial** between Pi and Arduino (`DRIVE_BACKEND = "arduino"`).

Vehicle: 4 wheels, **one driven axle** (two motors mechanically linked), **one steering actuator**, max **30×20×30 cm**, **1.5 kg**.

## Build Instructions

### 1. Hardware

Follow [docs/HARDWARE.md](docs/HARDWARE.md). Assemble Ackermann chassis per [docs/CHASSIS.md](docs/CHASSIS.md). Wire per [wiring/diagrams.md](wiring/diagrams.md).

### 2. Flash Arduino

Open `firmware/arduino_motor_driver/motor_driver.ino` in Arduino IDE, select board (Nano/Uno), upload.

### 3. Raspberry Pi setup

```bash
sudo apt update && sudo apt install -y python3-venv python3-opencv python3-pip
git clone <this-repo> && cd wro-self-driving-car-2026
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Edit `src/config.py`: set `SERIAL_PORT` (`/dev/ttyACM0` on Pi, `COM3` on Windows for dev).

### 4. Calibrate vision

```bash
python scripts/calibrate_camera.py
```

Copy HSV values into `src/config.py`. Test on white track with black tape walls.

### 5. Run

```bash
# Development on PC (mock motors):
python src/main.py --mock-serial --mode open

# On vehicle:
python src/main.py --mode obstacle
```

**WRO start sequence:** power switch ON → wait → judge says Go → press START button once.

### 6. Tests

```bash
pytest
```

## Modules and Electromechanical Mapping

| Software module | Hardware |
|-----------------|----------|
| `vision/lane_detector.py` | Pi Camera → lane error |
| `vision/sign_detector.py` | Pi Camera → red/green pillars |
| `vision/parking.py` | Pi Camera → magenta parking barriers |
| `control/pid.py` | Lateral error → steer command |
| `control/state_machine.py` | Mission phases (drive / park) |
| `comms/serial_bridge.py` | USB → Arduino |
| `motor_driver.ino` | TB6612 + motors + servo |

## Documentation (WRO Scoring — 30 points)

Expand [docs/engineering-journal/TEMPLATE.md](docs/engineering-journal/TEMPLATE.md) into a PDF. This README must grow to **≥5000 characters** before submission with:

- Design rationale and tradeoffs
- Wiring and CAD references
- Build/flash/run steps (above)
- YouTube links (≥30 s autonomous driving per challenge)
- Team photo and vehicle photos (all sides)

**GitHub commits (required):** at least 3 meaningful commits (2 months, 1 month, 2 weeks before competition). Keep repo **public** until 12 months after the event.

## Competition Constraints Checklist

- [ ] Students built and coded the vehicle (coach did not)
- [ ] One power switch + one start button
- [ ] No Wi-Fi / Bluetooth active during rounds
- [ ] No differential-drive steering
- [ ] Dimensions and weight within limits
- [ ] One vehicle only in the competition area

## License

Document your chosen license before making the repository public for WRO. Suggested: MIT for code, CC-BY for docs.

---

*Replace `<this-repo>` and add team name, members, photos, and YouTube URLs as the project progresses.*
