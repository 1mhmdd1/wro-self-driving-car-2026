"""Test the active-low START button on Raspberry Pi BCM GPIO 17."""
from __future__ import annotations

from time import sleep

from gpiozero import Button

button = Button(17, pull_up=True, bounce_time=0.05)
presses = 0


def pressed() -> None:
    global presses
    presses += 1
    print(f"PRESSED ({presses})", flush=True)


def released() -> None:
    print("RELEASED", flush=True)


button.when_pressed = pressed
button.when_released = released

print(
    f"Initial state: {'PRESSED' if button.is_pressed else 'released'}",
    flush=True,
)
print("Press and release the START button now (20-second test)...", flush=True)
sleep(20.0)

if presses:
    print(f"PASS: detected {presses} press(es)", flush=True)
else:
    print("FAIL: no button presses detected", flush=True)
button.close()
