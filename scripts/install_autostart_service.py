#!/usr/bin/env python3
"""Install boot systemd service: python3 -m main (1× Open / 2× Obstacle)."""
from __future__ import annotations

import argparse
import sys

import paramiko

HOST = "10.190.125.234"
USER = "pi"
PASS = "pi123"

SERVICE_CONTENT = """[Unit]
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


def safe_print(txt: str) -> None:
    sys.stdout.buffer.write((txt + "\n").encode("utf-8", errors="replace"))
    sys.stdout.buffer.flush()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=HOST)
    args = parser.parse_args()

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    safe_print(f"Connecting to Pi ({args.host})...")
    try:
        client.connect(args.host, username=USER, key_filename=r"C:\Users\user\.ssh\id_ed25519", timeout=15)
    except Exception:
        client.connect(args.host, username=USER, password=PASS, timeout=15)

    sftp = client.open_sftp()
    with sftp.file("/tmp/wro-open.service", "w") as f:
        f.write(SERVICE_CONTENT)
    sftp.close()

    cmds = [
        "sudo mv /tmp/wro-open.service /etc/systemd/system/wro-open.service",
        "sudo chmod 644 /etc/systemd/system/wro-open.service",
        "sudo systemctl daemon-reload",
        "sudo systemctl enable wro-open.service",
        "sudo systemctl restart wro-open.service",
        "sleep 1",
        "systemctl is-active wro-open.service",
        "grep ExecStart /etc/systemd/system/wro-open.service",
    ]
    for cmd in cmds:
        _in, out, err = client.exec_command(cmd)
        safe_print(f"$ {cmd}")
        safe_print(out.read().decode("utf-8", errors="ignore").strip())
        e = err.read().decode("utf-8", errors="ignore").strip()
        if e:
            safe_print(e)

    _in, out, err = client.exec_command("journalctl -u wro-open.service -n 25 --no-pager")
    safe_print(out.read().decode("utf-8", errors="ignore"))
    client.close()


if __name__ == "__main__":
    main()
