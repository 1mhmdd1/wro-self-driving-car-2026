"""Deploy and run ToF status test (15s each side) on the Pi."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.254.206.235"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
LOCAL = Path(__file__).with_name("test_tof_status.py")
REMOTE = "/home/pi/test_tof_status.py"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 180) -> int:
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
    err = stderr.read().decode(errors="ignore")
    if err:
        sys.stderr.write(err)
    return stdout.channel.recv_exit_status()


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    # Stop anything holding ToF GPIOs
    run(client, "pkill -9 -f run_obstacle || true; pkill -9 -f test_tof || true", timeout_s=15)

    sftp = client.open_sftp()
    sftp.put(str(LOCAL), REMOTE)
    sftp.close()

    print("\n>>> ToF status: probe + 15s LEFT / BACK / RIGHT\n", flush=True)
    rc = run(client, f"PYTHONUNBUFFERED=1 python3 {REMOTE}", timeout_s=200)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
