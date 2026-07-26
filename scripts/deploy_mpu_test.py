"""Enable I2C, upload the MPU-6050 test, and run it on the Pi."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.115.2.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
LOCAL_TEST = Path(__file__).with_name("test_mpu6050.py")
REMOTE_TEST = "/home/pi/wro-self-driving-car-2026/scripts/test_mpu6050.py"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 120) -> int:
    _stdin, stdout, stderr = client.exec_command(command, get_pty=True)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            text = stdout.channel.recv(4096).decode(errors="ignore")
            sys.stdout.write(text)
            sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write(stdout.read().decode(errors="ignore"))
    sys.stdout.write(stderr.read().decode(errors="ignore"))
    return stdout.channel.recv_exit_status()


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, key_filename=KEY, timeout=15)

    rc = run(
        client,
        "sudo raspi-config nonint do_i2c 0 && "
        "sudo apt-get install -y i2c-tools python3-smbus "
        ">/tmp/i2c-install.log 2>&1 && "
        "sudo modprobe i2c-dev && /usr/sbin/i2cdetect -y 1",
    )
    if rc != 0:
        client.close()
        raise SystemExit(rc)

    sftp = client.open_sftp()
    sftp.put(str(LOCAL_TEST), REMOTE_TEST)
    sftp.close()

    rc = run(client, f"python3 {REMOTE_TEST}", timeout_s=30)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
