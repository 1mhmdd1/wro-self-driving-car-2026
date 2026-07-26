"""Deploy and run sequential left/back/right ToF tests (10s each)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.152.21.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
LOCAL = Path(__file__).with_name("test_tof_sequence.py")
REMOTE = "/home/pi/test_tof_sequence.py"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 120) -> int:
    print(f"$ {command[:110]}", flush=True)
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

    run(
        client,
        "python3 -c 'import board, adafruit_vl53l0x; print(\"driver OK\", hasattr(board,\"I2C\"))'",
        timeout_s=30,
    )

    sftp = client.open_sftp()
    sftp.put(str(LOCAL), REMOTE)
    sftp.close()

    print("\n>>> Watch logs: LEFT 10s, then BACK 10s, then RIGHT 10s", flush=True)
    print(">>> Wave hand in front of the sensor named in each block\n", flush=True)
    rc = run(client, f"python3 {REMOTE} 10", timeout_s=120)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
