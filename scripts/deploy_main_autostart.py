"""Upload src/ to Pi and restart wro-open.service as python3 -m main."""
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

SERVICE = """[Unit]
Description=WRO Zero One — main (button select Open/Obstacle)
After=multi-user.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/wro
Environment=PYTHONUNBUFFERED=1
Environment=PYTHONIOENCODING=utf-8
ExecStart=/usr/bin/python3 -m main
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
"""


def spit(text: str) -> None:
    sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))
    sys.stdout.buffer.flush()


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 60) -> None:
    spit(f"$ {command}\n")
    _i, out, err = client.exec_command(command, get_pty=True, timeout=timeout_s)
    spit(out.read().decode(errors="ignore"))
    e = err.read().decode(errors="ignore")
    if e:
        spit(e)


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
            spit(f"  put {rel}\n")


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    run(
        client,
        "sudo systemctl stop wro-open.service 2>/dev/null || true; "
        "pkill -9 -f 'python3 -m main' || true; "
        "pkill -9 -f 'python3 -m run_' || true; "
        "pkill -9 -f _motor_full || true; true",
    )
    time.sleep(1.0)

    spit("Uploading src/...\n")
    sftp = client.open_sftp()
    upload_tree(sftp, LOCAL_SRC, REMOTE_ROOT)
    with sftp.file("/tmp/wro-open.service", "w") as f:
        f.write(SERVICE)
    sftp.close()

    run(client, "sudo mv /tmp/wro-open.service /etc/systemd/system/wro-open.service")
    run(client, "sudo systemctl daemon-reload")
    run(client, "sudo systemctl enable wro-open.service")
    run(client, "sudo systemctl restart wro-open.service")
    time.sleep(1.5)
    run(client, "systemctl is-active wro-open.service")
    run(client, "grep ExecStart /etc/systemd/system/wro-open.service")
    run(client, "journalctl -u wro-open.service -n 30 --no-pager")
    client.close()
    spit("\nREADY: press START 1x = Open, 2x = Obstacle\n")


if __name__ == "__main__":
    main()
