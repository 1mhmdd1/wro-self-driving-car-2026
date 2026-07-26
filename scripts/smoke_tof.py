"""Upload ToF code and run 10s smoke test on the Pi."""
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


def put_file(sftp: paramiko.SFTPClient, local: Path, remote: str) -> None:
    sftp.put(str(local), remote)
    print(f"  put {local.name}", flush=True)


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=15)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=15)

    client.exec_command(
        "pkill -9 -f 'python3 -m run_obstacle' || true; "
        "pkill -9 -f smoke_tof || true; sleep 1"
    )
    time.sleep(1.5)

    sftp = client.open_sftp()
    try:
        put_file(sftp, ROOT / "src" / "robot" / "tof.py", f"{REMOTE}/robot/tof.py")
        put_file(sftp, ROOT / "src" / "robot" / "pins.py", f"{REMOTE}/robot/pins.py")
        put_file(sftp, ROOT / "src" / "smoke_tof.py", f"{REMOTE}/smoke_tof.py")
    finally:
        sftp.close()

    cmd = f"cd {REMOTE} && PYTHONUNBUFFERED=1 python3 smoke_tof.py"
    print(f"\n$ {cmd}\n", flush=True)
    _stdin, stdout, stderr = client.exec_command(cmd, get_pty=True)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and not stdout.channel.exit_status_ready():
        if stdout.channel.recv_ready():
            sys.stdout.write(stdout.channel.recv(4096).decode(errors="ignore"))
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
