# Master Timeline — WRO Lebanon 2026 (July 26)

**Today:** June 11, 2026 · **~45 days to competition**

Registration deadline: confirm with Mind Power (form says June 30; IEEE email said June 15).

---

## Phase 0 — This Week (Jun 11–15)

| Task | Owner | Done |
|------|-------|------|
| Register team ($60) | Coach | [ ] |
| Order core electronics (Pi, Arduino, motors, driver, camera) | All | [ ] |
| Create public GitHub repo + first commit (≥20% skeleton code) | Dev lead | [ ] |
| Assign roles (mechanical / software / integration) | Coach | [ ] |
| Print/download WRO track mat PDF for floor testing | Mechanical | [ ] |

**First GitHub commit deadline (WRO):** ~May 26 already passed for “2 months before” — commit **immediately** with real project structure and partial code.

---

## Phase 1 — Chassis & Basic Drive (Jun 16–29)

- Design Ackermann chassis in CAD (max **30×20×30 cm**, **1.5 kg**)
- 3D print or laser-cut frame; mount **one driving axle** (2 motors geared together) + **one steering servo**
- Arduino firmware: serial commands → throttle + steering angle
- Pi sends commands; verify **one power switch + one start button** workflow
- Drive forward/backward on open floor

**Second GitHub commit (WRO):** ~Jun 26 — working motor control + chassis photos.

---

## Phase 2 — Vision & Lane Following (Jun 30 – Jul 12)

- Mount camera; calibrate (`scripts/calibrate_camera.py`)
- White track + black wall detection on practice mat
- PID lane following on straight sections
- Tune for **1000 mm** and **600 mm** corridor widths (tape on floor)
- Record **Open Challenge** practice video (30+ sec autonomous)

---

## Phase 3 — Obstacles & Parking (Jul 13–20)

- Red/green pillar detection (HSV color + position in frame)
- Logic: red → bias right, green → bias left
- Parallel parking state machine after 3 laps
- Full obstacle run on practice field
- Record **Obstacle Challenge** video

**Third GitHub commit (WRO):** ~Jul 12 — feature-complete code + README draft.

---

## Optional — Ranging / LiDAR (only if Phase 2 done early)

Skip unless camera autonomy is solid and budget allows.

- [ ] Mount 2× VL53L0X (preferred) or 1× 2D LiDAR
- [ ] Implement `src/sensors/ranging.py` `read()`
- [ ] Set `ENABLE_RANGING = True` in `config.py`
- [ ] Tune fusion in Open Challenge narrow sections
- [ ] Document in engineering journal (sensor tradeoffs)

---

## Phase 4 — Competition Prep (Jul 21–25)

- Vehicle check dry run (dimensions, weight, switches, no wireless active)
- Engineering journal PDF finalized
- README ≥5000 characters English
- Pack spares: tires, screws, USB cable, tape, charged batteries
- Practice: 90s setup routine, one repair scenario

---

## Competition Day (Jul 26) — Tripoli

- Arrive early; 60+ min practice time before Round 1
- Check time: vehicle on table, controllers **off**, no code changes after
- Both Open + Obstacle rounds; sign score sheets
- Ethics code signed; no phones in arena

---

## Documentation Deadlines (International rules — confirm for Lebanon)

| Item | Target |
|------|--------|
| GitHub link submitted | 3 weeks before event (~Jul 5) |
| Repo public 12 months | After competition |
| YouTube demos | In README before submission |
| Engineering journal | PDF + repo |
