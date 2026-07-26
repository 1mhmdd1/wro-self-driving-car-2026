"""Run a short motor encoder test on the Raspberry Pi."""
from __future__ import annotations

import base64
import sys
import time

import paramiko

HOST = "10.115.2.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"

TEST_SCRIPT = r'''#!/usr/bin/env python3
from time import sleep
from gpiozero import DigitalInputDevice, DigitalOutputDevice, PWMOutputDevice

PWMA = PWMOutputDevice(12, frequency=1000)
AIN1 = DigitalOutputDevice(5)
AIN2 = DigitalOutputDevice(6)
STBY = DigitalOutputDevice(13)
ENC_A = DigitalInputDevice(16, pull_up=False)
ENC_B = DigitalInputDevice(20, pull_up=False)

count = [0]


def on_a_rise():
    count[0] += 1 if ENC_B.value == 0 else -1


ENC_A.when_activated = on_a_rise


def stop():
    PWMA.value = 0
    AIN1.off()
    AIN2.off()


try:
    STBY.on()
    print(f"Initial A={ENC_A.value} B={ENC_B.value}")

    start = count[0]
    print("Forward 2 seconds...")
    AIN1.on()
    AIN2.off()
    PWMA.value = 0.70
    sleep(2)
    stop()
    sleep(0.3)
    forward = count[0] - start
    print(f"Forward encoder count: {forward}")

    start = count[0]
    print("Reverse 2 seconds...")
    AIN1.off()
    AIN2.on()
    PWMA.value = 0.70
    sleep(2)
    stop()
    sleep(0.3)
    reverse = count[0] - start
    print(f"Reverse encoder count: {reverse}")

    if forward == 0 and reverse == 0:
        print("FAIL: no encoder pulses detected")
    elif forward * reverse >= 0:
        print("PARTIAL: pulses detected, but direction did not invert")
    else:
        print("PASS: encoder pulses and direction detected")
finally:
    stop()
    STBY.off()
    ENC_A.close()
    ENC_B.close()
    PWMA.close()
    AIN1.close()
    AIN2.close()
    STBY.close()
'''


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, key_filename=KEY, timeout=15)

    # Stop previous experiments before taking control of the same GPIO pins.
    client.exec_command("pkill -f lane_follow_test.py; pkill -f room_roam_test.py")
    time.sleep(0.5)

    encoded = base64.b64encode(TEST_SCRIPT.encode()).decode()
    command = (
        f"echo {encoded} | base64 -d > ~/encoder_test.py && "
        "python3 ~/encoder_test.py"
    )
    _stdin, stdout, stderr = client.exec_command(command, get_pty=True)
    while not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
            sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write(stdout.read().decode(errors="ignore"))
    sys.stdout.write(stderr.read().decode(errors="ignore"))
    code = stdout.channel.recv_exit_status()
    client.close()
    raise SystemExit(code)


if __name__ == "__main__":
    main()
