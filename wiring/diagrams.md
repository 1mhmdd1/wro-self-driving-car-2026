# Wiring Diagram (Text)

Update this with a photo or Fritzing export before submission.

## Power

```
2S LiPo (+) ----[POWER SWITCH]----+---- Motor driver VM
                                  |
                                  +---- Buck IN+  ---- Buck OUT 5V ---- Pi USB-C or GPIO 5V
2S LiPo (-) ----------------------+---- Common GND (star at driver)
```

## Pi-only — GPIO ↔ Driver ↔ Motors (no Arduino)

Use **pigpio** (or RPi.GPIO hardware PWM pins) for stable timing. TB6612 logic pins are 3.3 V compatible.

```
Pi GPIO (pigpio)     →  TB6612
  e.g. GPIO 12,13    →  AIN1, AIN2  →  Motor A (rear axle)
  e.g. GPIO 5,6      →  BIN1, BIN2  →  Motor B (same axle)
  e.g. GPIO 18       →  Servo signal (hardware PWM)
Pi GPIO 17           →  START button (input, pull-up)
Pi CSI / USB         →  Camera
Pi GND               →  Driver GND, servo GND (star ground)
```

Motor VM still fed from battery (7.4 V), not from Pi 5 V pin.

---

## Arduino ↔ Driver ↔ Motors (if using Option B)

```
Arduino D5,D6  →  TB6612 AIN1, AIN2  →  Motor A (left rear on axle)
Arduino D9,D10 →  TB6612 BIN1, BIN2  →  Motor B (right rear on axle)
Arduino D3     →  Servo signal
Arduino GND    →  Driver GND, Pi GND (tie at one point)
```

## Pi ↔ Arduino

```
Pi USB  →  Arduino Nano USB (serial @ 115200)
Pi CSI  →  Camera module
GPIO    →  START button (input, pull-up) — optional if button on Arduino instead
```

**Note:** Only **wired** comms between subsystems during competition.

## Optional ranging (Phase 2+)

```
Pi GPIO 2 (SDA), 3 (SCL)  →  VL53L0X left (0x29) + right (0x30, ADDR lifted)
Pi USB                    →  2D LiDAR only if used (separate from Arduino port)
```

Power ToF sensors from Pi 3.3 V or a regulated 3.3 V rail. Keep LiDAR motor/USB load in mind for battery budget.

## Start Button Options

- **Option A:** Button on GPIO to Pi (software waits before `RUN`)
- **Option B:** Button on Arduino pin (sends `GO` over serial to Pi) — ensure Pi still controls mission

WRO allows one start button total on the vehicle.
