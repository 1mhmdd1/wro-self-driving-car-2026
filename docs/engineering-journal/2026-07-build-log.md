# Engineering journal stub — July 2026 build

Expand this into the full Appendix C journal before submission. Dates and names below are placeholders where marked TODO.

---

## 1. Team & project summary

- **Team name:** Zero One  
- **Members + roles:** Mohamad Ibrahim (project lead — mechanical / software / integration); Rim Wehbe (wiring & electrical); Rayan Hamze (testing & field support). Details: `docs/TEAM_ROLES.md`.  
- **Vehicle:** Ackermann RWD, Raspberry Pi 3B+ only  
- **Mission:** Autonomous Open (3 laps) and Obstacle (3 laps + parking) on the WRO Future Engineers 2026 field without teleoperation during scored rounds.

---

## 2. Mobility

- Front Ackermann steered by MG996; rear single axle driven by 25GA-370-class motor through a printed coupler.  
- Printed parts iterated: camera mast (height / ~12° tilt), motor-to-axle coupler, rear axle block, kingpin bushing. Sources in `cad/`.  
- `STEER_TRIM_DEG` set to **0.0** after left-drift observations with non-zero trim; `MAX_STEER_DEG = 38`.

---

## 3. Power & sensors

- **Power:** 3S LiPo → panel rocker → TB6612 VM + buck → 5 V for Pi / TB6612 VCC / servo; common star GND.  
- **Sensors kept:** 4× HC-SR04 (front, FL, FR, back), TCS3200, CSI Camera Module 2, motor encoder, START on GPIO 17.  
- **Removed after trials:** side ultrasonics, MPU-6050, VL53 ToF array, Arduino motor board (moved to Pi GPIO drive).  
- **Reason:** fewer failure points, lower mass, front-trio wall policy sufficient for Open; camera owns pillars and parking colours.

---

## 4. Software

- Baseline **V1:** `mission_open.py` / `mission.py` + `vision.py`.  
- Enhanced **V2:** stronger HSV for official colours + multi-stage parking; `v2_runner` falls back to V1 on failure.  
- Competition entry: `python3 -m main` — 1× START = Open, 2× = Obstacle.  
- Lap counting: TCS3200 on official orange/blue (CMYK from rules). Practice pastel cream tape (`#FDFD96`) false-triggered laps and must not be used as a proxy for official lines.

### Practice notes (fill with exact dates)

| Date | Test | Result / learning |
|------|------|-------------------|
| TODO | Open wall follow (front 90 / side 70 style thresholds) | Stable corridor behavior on practice walls |
| TODO | Obstacle distance run ~60 s | Encoder / battery must stay connected or stalls dominate |
| TODO | Tape colour test | Pastel yellow ≈ white → false BLUE; switch to official orange/blue |
| TODO | Camera mast raise | Better pillar visibility with Module 2 FOV |

---

## 5. Decisions

| Decision | Why |
|----------|-----|
| Pi-only actuation | One stack; no USB serial to Arduino |
| V2 + V1 fallback | Parking/perception upgrades without bricking the day |
| No wireless in rounds | Rules; `rfkill` documented in `other/competition-rf.md` |

---

## 6. Reproducibility checklist

- [ ] Public GitHub URL filled in README  
- [ ] ≥3 spaced meaningful commits before competition  
- [ ] `t-photos/`, `v-photos/`, `video/video.md` completed  
- [ ] Wiring photo in `schemes/`  
- [ ] This journal expanded with member names, measured mass/dims, and timed practice metrics  
