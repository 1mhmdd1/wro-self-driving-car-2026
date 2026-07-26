# Engineering Journal Template (export to PDF for submission)

Use this structure for WRO Appendix C criteria. Replace bracketed text with your team's work.  
See also the filled stub: [2026-07-build-log.md](2026-07-build-log.md).

---

## 1. Team & Project Summary

- Team name: **Zero One**
- Members + roles: Mohamad Ibrahim (project lead); Rim Wehbe (wiring); Rayan Hamze (testing / field support) — see `docs/TEAM_ROLES.md`
- Vehicle name:
- One-paragraph mission statement

---

## 2. Mobility and Mechanical Design

### 2.1 Chassis choice
Why this wheelbase? Why Ackermann vs alternatives?

### 2.2 Drive system
Motor specs, gearing, how one motor drives one rear axle (diagram). Coupler / axle block iterations.

### 2.3 Steering
Servo selection (MG996), linkage, measured turn radius at ±15°, ±25°, trim (`STEER_TRIM_DEG`).

### 2.4 Iterations
| Version | Change | Test result |
|---------|--------|-------------|
| v1 | | |
| v2 | | |

### 2.5 Photos & diagrams
Insert top/side/front views; CAD screenshots from `cad/` / `v-photos/`.

---

## 3. Power and Sensor Architecture

### 3.1 Power tree
3S LiPo → rocker → TB6612 VM; same switch → buck 5 V → Pi / logic / servo. Wire gauges, fuse if used.

### 3.2 Wiring diagram
(Include image from `wiring/diagrams.md` / `schemes/`)

### 3.3 Sensors
Camera Module 2 mast height/tilt; 4× HC-SR04; TCS3200; encoder. Why side US / IMU / ToF were removed.

### 3.4 Calibration
Orange/blue TCS thresholds; red/green/magenta HSV on practice mat under venue-like lighting.

---

## 4. Software Architecture and Obstacle Strategy

### 4.1 Module diagram
`main` → `v2_runner` / missions → `drive` / `ultrasonic` / `vision` / `color_tape`

### 4.2 State machine
Open CRUISE/CORNER/HOLD/REVERSE; Obstacle + parking stages (flowchart).

### 4.3 Wall following
Front-trio ultrasonic policy; thresholds used in successful practice runs.

### 4.4 Sign logic
How red/green commits pass side. Edge cases (two signs in view, glare).

### 4.5 Parking
Steps: detect magenta → align → reverse arc → straighten → stop.

### 4.6 Test metrics
e.g. distance in 60 s, lap count reliability, false tape triggers on wrong colours.

---

## 5. Systems Thinking and Engineering Decisions

### 5.1 Constraints
Weight, Pi CPU, round time, rules (Ackermann / single axle, no wireless control).

### 5.2 Tradeoffs
"We chose Pi-only drive because…"  
"We rejected pastel practice tape for lap counting because…"

### 5.3 Risks & mitigations
| Risk | Mitigation |
|------|------------|
| Pack disconnect / stall | Encoder stall detect; pre-round battery check |
| Lighting change | HSV + TCS calibrated on site practice |
| V2 perception failure | Automatic fallback to V1 missions |

---

## 6. Reproducibility

- GitHub URL:
- Commit dates (3+ meaningful commits at required spacing):
- Build steps: clone → install deps → wire per `wiring/diagrams.md` → `python3 -m main`
- CAD files in `cad/`

---

## 7. Appendices

- Bill of materials (`docs/HARDWARE.md`)
- Competition photos (`t-photos/`, `v-photos/`)
- Link to YouTube Open Challenge demo (`video/video.md`)
- Link to YouTube Obstacle Challenge demo (`video/video.md`)
