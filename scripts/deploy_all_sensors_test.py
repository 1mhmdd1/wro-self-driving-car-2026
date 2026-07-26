"""Deploy and run test_all_sensors.py on the Pi."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.152.21.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
LOCAL = Path(__file__).with_name("test_all_sensors.py")
REMOTE = "/home/pi/test_all_sensors.py"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 120) -> int:
    print(f"$ {command[:100]}")
    _stdin, stdout, stderr = client.exec_command(command, get_pty=True)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
            sys.stdout.flush()
        time.sleep(0.1)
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

    run(
        client,
        "sudo raspi-config nonint do_i2c 0 && sudo modprobe i2c-dev && "
        "sudo apt-get install -y i2c-tools python3-smbus >/tmp/i2c.log 2>&1; "
        "pip3 install --break-system-packages adafruit-circuitpython-vl53l0x adafruit-blinka "
        ">/tmp/vl53.log 2>&1; echo PREP_DONE",
        timeout_s=180,
    )

    sftp = client.open_sftp()
    sftp.put(str(LOCAL), REMOTE)
    sftp.close()

    rc = run(client, f"python3 {REMOTE}", timeout_s=90)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
