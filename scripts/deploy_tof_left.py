"""Deploy LEFT ToF test (GPIO 19)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.254.206.235"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
LOCAL = Path(__file__).with_name("test_tof_left.py")
REMOTE = "/home/pi/test_tof_left.py"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 90) -> int:
    print(f"$ {command}", flush=True)
    _stdin, stdout, stderr = client.exec_command(command, get_pty=True)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            text = stdout.channel.recv(4096).decode(errors="ignore")
            try:
                sys.stdout.write(text)
            except UnicodeEncodeError:
                sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))
            sys.stdout.flush()
        time.sleep(0.08)
    while stdout.channel.recv_ready():
        text = stdout.channel.recv(4096).decode(errors="ignore")
        try:
            sys.stdout.write(text)
        except UnicodeEncodeError:
            sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))
    return stdout.channel.recv_exit_status()


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    run(client, "pkill -9 -f test_tof || true", 10)
    sftp = client.open_sftp()
    sftp.put(str(LOCAL), REMOTE)
    sftp.close()

    print("\n>>> LEFT ToF GPIO19 — cover/wave at LEFT sensor\n", flush=True)
    rc = run(client, f"PYTHONUNBUFFERED=1 python3 {REMOTE}", 80)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
