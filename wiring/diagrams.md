# Wiring Diagram (Text)

Update this with a photo or Fritzing export before submission.

## Power (breadboard bring-up — current)

Battery: **3S LiPo 11.1V** (≈12.6V full). Buck adjusted to **5.0V OUT**.

```
LiPo (+) --[T-plug]--[ROCKER SWITCH]--+-- TB6612 VM          (motor 12V rail)
                                      |
                                      +-- Buck IN+
LiPo (-) -----------------------------+-- Buck IN−
                                      +-- TB6612 GND
                                      +-- Pi GND
                                      +-- Servo Brown (GND)
                                      = COMMON GND (star)

Buck OUT+ (5V) --> TB6612 VCC
               --> Pi 5V (or Pi powered separately; still tie GND)
               --> Servo Red

Buck OUT− --------> common GND
```

Do **not** put 11.1V on Pi, servo, or TB6612 VCC/logic pins.

## Pi-only pin map (current breadboard — no Arduino)

Verified working Jul 2026: motor forward/reverse + MG996 steer from Pi.

### Raspberry Pi 3B+ ↔ TB6612 (channel A)

| Signal | Pi BCM GPIO | Pi physical pin | TB6612 |
|--------|-------------|-----------------|--------|
| PWMA | **12** | 32 | PWMA |
| AIN1 | **5** | 29 | AIN1 |
| AIN2 | **6** | 31 | AIN2 |
| STBY | **13** | 33 | STBY |
| GND | GND | 6 / 9 / 14 / 20 / 25 / 30 / 34 / 39 | GND |
| Logic 5V | (from buck OUT+) | — | VCC |
| Motor power | (from switch 12V) | — | VM |

### Motor (25GA-370)

| Motor wire | Goes to |
|------------|---------|
| Red | TB6612 **AO1** |
| White | TB6612 **AO2** |
| Blue / Black / Yellow / Green | Encoder — **not wired yet** (tape aside) |

### Steering servo (MG996)

| Servo wire | Goes to |
|------------|---------|
| Brown | Common **GND** |
| Red | Buck **5V OUT** |
| Orange/Yellow (signal) | Pi **GPIO 18** (physical pin **12**) |

### Sensors (current — Jul 2026)

| Signal | Pi BCM GPIO | Notes |
|--------|-------------|-------|
| START button | **17** | Active-low, internal pull-up |
| Encoder A / B | **16** / **20** | 25GA-370 |
| US front C TRIG/ECHO | **23** / **24** | Front center |
| US front L TRIG/ECHO | **19** / **26** | ~10° out |
| US front R TRIG/ECHO | **15** / **8** | ~10° out (TRIG was moved off GPIO4) |
| US back TRIG/ECHO | **11** / **14** | Reverse safety |
| TCS3200 S2 / S3 / OUT | **21** / **27** / **25** | Floor orange/blue; S0=5V S1=GND |
| Camera | CSI | Picamera2 |

**Removed from car:** side L/R ultrasonics, MPU-6050, all VL53L0X ToFs.

Open Challenge: `python3 -m run_open` (deploy via `scripts/deploy_open_run.py`).  
Obstacle: `python3 -m run_obstacle` (deploy via `scripts/deploy_obstacle_run.py`).

### Drive logic (software)

| Action | AIN1 | AIN2 | PWMA | STBY |
|--------|------|------|------|------|
| Forward | 1 | 0 | PWM 0–1 | 1 |
| Reverse | 0 | 1 | PWM 0–1 | 1 |
| Stop | 0 | 0 | 0 | 1 or 0 |

This motor often needs **≳50% PWM** to start under load; lab scripts used **100%** for reliable motion.

---

## Legacy (not on competition vehicle)

Early prototypes explored Arduino USB serial drive and side ToF / IMU. **Current competition hardware is Pi-only** (section above). Do not wire Arduino for scored rounds.

## Start button

- Momentary button → Pi **BCM 17** (active-low, internal pull-up)
- Software: 1 press = Open, 2 presses = Obstacle (`robot/start_select.py` / `main.py`)

WRO allows one start button total on the vehicle. Wi-Fi/Bluetooth: see `other/competition-rf.md`.
