# Engineering Journal Template (export to PDF for submission)

Use this structure for WRO Appendix C criteria. Replace bracketed text with your team's work.

---

## 1. Team & Project Summary

- Team name:
- Members + roles:
- Vehicle name:
- One-paragraph mission statement

---

## 2. Mobility and Mechanical Design

### 2.1 Chassis choice
Why this wheelbase? Why Ackermann vs alternatives?

### 2.2 Drive system
Motor specs, gearing, how both motors share one axle (diagram).

### 2.3 Steering
Servo selection, linkage, measured turn radius at ±15°, ±25°.

### 2.4 Iterations
| Version | Change | Test result |
|---------|--------|-------------|
| v1 | | |
| v2 | | |

### 2.5 Photos & diagrams
Insert top/side/front views; CAD screenshots.

---

## 3. Power and Sensor Architecture

### 3.1 Power tree
Battery → buck → Pi; battery → driver → motors. Wire gauges, fuse.

### 3.2 Wiring diagram
(Include image from `wiring/diagrams.md` export)

### 3.3 Sensors
Camera model, mount height, FOV. Any IMU/encoders? Why or why not?

### 3.4 Calibration
How you set white/black thresholds and red/green HSV on practice mat.

---

## 4. Software Architecture and Obstacle Strategy

### 4.1 Module diagram
`main` → `vision` → `control` → `serial_bridge`

### 4.2 State machine
OPEN vs OBSTACLE vs PARK states (flowchart).

### 4.3 Lane following
Algorithm (centroid / Stanley / PID on lateral error). PID values and tuning process.

### 4.4 Sign logic
How red/green shifts target point in lane. Edge cases (two signs in view).

### 4.5 Parking
Steps: detect slot → align → reverse arc → stop.

### 4.6 Test metrics
e.g. "Open lap 42 s on home track, 600 mm section success rate 8/10."

---

## 5. Systems Thinking and Engineering Decisions

### 5.1 Constraints
Weight, Pi CPU, 3 min round, rules (no differential).

### 5.2 Tradeoffs
"We chose Pi + Arduino because..."
"We rejected encoder-only odometry because..."

### 5.3 Risks & mitigations
| Risk | Mitigation |
|------|------------|
| EM interference | Shielded USB, separate grounds |
| Lighting change | HSV ranges tested morning/evening |

---

## 6. Reproducibility

- GitHub URL:
- Commit dates (3+ meaningful commits):
- Build steps: clone → install deps → flash Arduino → run `main.py`
- CAD files in `cad/`

---

## 7. Appendices

- Bill of materials (`docs/HARDWARE.md`)
- Competition photos
- Link to YouTube Open Challenge demo
- Link to YouTube Obstacle Challenge demo
