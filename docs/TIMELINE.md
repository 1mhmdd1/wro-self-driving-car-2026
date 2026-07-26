# Timeline — WRO Lebanon 2026

**Competition:** July 26, 2026 · Rachid Karami International Fair, Tripoli  
**Architecture (final):** Raspberry Pi 3B+ only · Ackermann RWD · 4× US + TCS + camera

This document tracks what was done and what remains for documentation / day-of.

---

## Completed (build & software)

| Area | Status |
|------|--------|
| Pi GPIO drive (TB6612 + MG996) | Done — no Arduino on vehicle |
| Front / FL / FR / back ultrasonics | Done |
| TCS3200 section lines | Done (use official orange/blue) |
| Camera Module 2 + pillar vision | Done (V1 + V2) |
| Open mission FSM | Done (`mission_open` / `v2_mission_open`) |
| Obstacle + parking (V2) | Done (`v2_mission_obstacle`) |
| START 1× / 2× challenge select | Done (`main.py`) |
| CAD mounts (mast, coupler, axle, pillars) | In `cad/` |

---

## Remaining before / at competition

| Task | Owner | Done |
|------|-------|------|
| Fill team names in README + journal | All | [x] Zero One — Mohamad / Rim / Rayan |
| Shoot `t-photos/` + `v-photos/` | All | [ ] |
| Upload YouTube demos; paste into `video/video.md` | Coach / video | [ ] |
| Wiring photo into `schemes/` | Integration | [ ] |
| Expand engineering journal PDF | All | [ ] |
| Measure final L×W×H and mass | Mechanical | [ ] |
| Practice Open 3 laps on official-colour lines | Software | [ ] |
| Practice Obstacle + parking | Software | [ ] |
| RF disable dry run (`other/competition-rf.md`) | Integration | [ ] |
| Pack spares + charged packs | Coach | [ ] |

---

## Documentation / GitHub (WRO)

| Item | Target |
|------|--------|
| README ≥5000 characters (English) | Done in repo root |
| Public GitHub ≥12 months after event | Keep public |
| ≥3 meaningful spaced commits | Verify history before submission |
| YouTube Open + Obstacle ≥30 s autonomous | Fill `video/video.md` |
| Engineering journal | `docs/engineering-journal/` |

---

## Competition day (Jul 26)

- Arrive early; use practice time for colour / HSV check only when allowed  
- Check: vehicle on table, controllers **off**, no code changes after  
- Start: power ON → START **1× Open** or **2× Obstacle** → hands off  
- Both Open + Obstacle rounds; sign score sheets  
- Ethics code signed; no phones in arena  

See [COMPETITION_CHECKLIST.md](COMPETITION_CHECKLIST.md).
