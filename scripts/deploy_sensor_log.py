"""Deploy and run sensors-only logger on the Pi (no motors)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.254.206.235"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
ROOT = Path(__file__).resolve().parents[1]
REMOTE = "/home/pi/wro"
FILES = [
    ("src/sensor_log.py", "sensor_log.py"),
    ("src/robot/tof.py", "robot/tof.py"),
    ("src/robot/ultrasonic.py", "robot/ultrasonic.py"),
    ("src/robot/pins.py", "robot/pins.py"),
]


def main() -> None:
    extra = " ".join(sys.argv[1:]) or "--seconds 120"
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=15)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=15)

    client.exec_command(
        "pkill -9 -f 'python3 -m run_open'; "
        "pkill -9 -f 'python3 -m run_obstacle'; "
        "pkill -9 -f sensor_log; sleep 1"
    )
    time.sleep(1.2)

    sftp = client.open_sftp()
    try:
        for local, remote in FILES:
            sftp.put(str(ROOT / local), f"{REMOTE}/{remote}")
            print(f"  put {remote}", flush=True)
    finally:
        sftp.close()

    cmd = (
        f"cd {REMOTE} && PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 "
        f"python3 sensor_log.py {extra}"
    )
    print(f"\n$ {cmd}\n", flush=True)
    _stdin, stdout, stderr = client.exec_command(cmd, get_pty=True)
    # 120s + init buffer
    deadline = time.monotonic() + 160
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            text = stdout.channel.recv(4096).decode(errors="ignore")
            try:
                sys.stdout.write(text)
            except UnicodeEncodeError:
                sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))
            sys.stdout.flush()
        time.sleep(0.05)
    while stdout.channel.recv_ready():
        sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
    err = stderr.read().decode(errors="ignore")
    if err:
        sys.stderr.write(err)
    rc = stdout.channel.recv_exit_status()
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
