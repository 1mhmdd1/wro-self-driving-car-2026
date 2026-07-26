"""Deploy Open Challenge code to the Pi and run it."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.190.125.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"

LOCAL_SRC = Path(__file__).resolve().parents[1] / "src"
REMOTE_ROOT = "/home/pi/wro"


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 240) -> int:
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


def upload_tree(sftp: paramiko.SFTPClient, local: Path, remote: str) -> None:
    try:
        sftp.stat(remote)
    except OSError:
        sftp.mkdir(remote)
    for path in local.rglob("*"):
        if "__pycache__" in path.parts:
            continue
        rel = path.relative_to(local).as_posix()
        dest = f"{remote}/{rel}"
        if path.is_dir():
            try:
                sftp.stat(dest)
            except OSError:
                sftp.mkdir(dest)
        else:
            sftp.put(str(path), dest)
            print(f"  put {rel}", flush=True)


def main() -> None:
    extra = " ".join(sys.argv[1:])
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    client.exec_command(
        "sudo systemctl stop wro-open.service 2>/dev/null || true; "
        "pkill -f run_open.py 2>/dev/null || true; "
        "pkill -f run_obstacle.py 2>/dev/null || true; "
        "pkill -f run_rc.py 2>/dev/null || true; "
        "pkill -f run_record_rc.py 2>/dev/null || true"
    )
    time.sleep(1.2)

    print(f"\n>>> Upload {LOCAL_SRC} -> {REMOTE_ROOT}\n", flush=True)
    sftp = client.open_sftp()
    try:
        upload_tree(sftp, LOCAL_SRC, REMOTE_ROOT)
    finally:
        sftp.close()

    cmd = (
        f"cd {REMOTE_ROOT} && PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8 "
        f"python3 -m run_open {extra}"
    )
    print("\n>>> Open Challenge run\n", flush=True)
    rc = run(client, cmd, timeout_s=220)
    client.close()
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
