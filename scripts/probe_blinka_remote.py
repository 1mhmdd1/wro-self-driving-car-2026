"""Diagnose Blinka on Pi, then try Adafruit VL53 via forced board."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import paramiko

HOST = "10.152.21.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"

PROBE = r'''#!/usr/bin/env python3
import os, sys
print("model:", open("/proc/device-tree/model").read().replace("\x00","") if os.path.exists("/proc/device-tree/model") else "?")
try:
    import board
    print("board file:", board.__file__)
    print("has I2C:", hasattr(board, "I2C"))
    print("has SCL/SDA:", hasattr(board, "SCL"), hasattr(board, "SDA"))
except Exception as e:
    print("board import fail:", e)

os.environ["BLINKA_FORCEBOARD"] = "RASPBERRY_PI_3B"
# reimport trick
for m in list(sys.modules):
    if m == "board" or m.startswith("adafruit_blinka"):
        del sys.modules[m]
try:
    import board
    print("forced board I2C:", hasattr(board, "I2C"))
    if hasattr(board, "I2C"):
        i2c = board.I2C()
        print("I2C open OK", i2c)
except Exception as e:
    print("forced fail:", e)

try:
    import busio
    print("busio file:", busio.__file__)
    print("busio.I2C:", hasattr(busio, "I2C"))
except Exception as e:
    print("busio fail:", e)
'''


def run(client, command, timeout_s=120):
    print(f"$ {command[:100]}", flush=True)
    _stdin, stdout, stderr = client.exec_command(command, get_pty=True)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
            sys.stdout.flush()
        time.sleep(0.08)
    sys.stdout.write(stdout.read().decode(errors="ignore"))
    sys.stdout.write(stderr.read().decode(errors="ignore"))
    return stdout.channel.recv_exit_status()


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=15)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=15)

    sftp = client.open_sftp()
    with sftp.file("/home/pi/probe_blinka.py", "w") as f:
        f.write(PROBE)
    sftp.close()

    run(
        client,
        "pip3 install --break-system-packages -U --force-reinstall Adafruit-Blinka "
        "adafruit-circuitpython-vl53l0x >/tmp/blinka.log 2>&1; "
        "python3 /home/pi/probe_blinka.py",
        timeout_s=180,
    )
    client.close()


if __name__ == "__main__":
    main()
