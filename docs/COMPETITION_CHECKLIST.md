# Competition Day Checklist

## Before leaving home

- [ ] Vehicle ≤300×200×300 mm, ≤1.5 kg (measured)
- [ ] One power switch, one START button (GPIO 17) — judges can identify both
- [ ] Wi-Fi / Bluetooth disable procedure ready (`other/competition-rf.md`)
- [ ] Only **one** vehicle in bag (no spare in arena)
- [ ] Charged 3S LiPo + charger; buck set to 5.0 V
- [ ] Spares: wheels, screws, tape, servo horn, jumper wires, microSD
- [ ] Laptop optional for practice time only — **no phones in arena**
- [ ] GitHub public; docs / photos / video links filled
- [ ] Official orange/blue practice lines available if calibrating TCS (not pastel cream tape)

## Vehicle check (each round)

- [ ] Placed in check area, **controllers OFF**
- [ ] No program/mechanical changes after check time
- [ ] Single rear driven axle (Ackermann front) — no omni / casters
- [ ] Camera mast secure; ultrasonics facing correct directions
- [ ] Confirm Pi boots to competition entry (`python3 -m main` or systemd if configured)

## Start procedure (memorize)

1. Vehicle **OFF** in start zone, fully inside dashed lines  
2. Orient front wheels toward next corner in driving direction  
3. Switch **ON** (one switch)  
4. Wait state — judge asks “ready?”  
5. Judge: “Three, two, one, Go” →  
   - **Open:** press START **once**  
   - **Obstacle:** press START **twice** within ~2 s  
6. Hands off — fully autonomous  

## Scoring reminders

- **Open:** 3 laps; stop in finish section for max points when required  
- **Obstacle:** red pillar → pass **right**; green → pass **left**  
- Avoid knocking signs out of the 85 mm circle (bonus)  
- Parking: parallel inside magenta limits; don’t touch barriers  
- One repair per round if stopped (timer runs)

## Software quick reference

```bash
cd /home/pi/wro
sudo rfkill block wifi && sudo rfkill block bluetooth
PYTHONUNBUFFERED=1 python3 -m main
# force baseline if needed: python3 -m main --v1
```

## After round

- [ ] Sign score sheet if no dispute  
- [ ] Note track layout (direction, narrow sections, sign positions)  
- [ ] Journal: what worked / what to change before next attempt  
