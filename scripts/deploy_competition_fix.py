#!/usr/bin/env python3
"""Deploy WRO Autonomous Standalone Competition Service (Root GPIO Permission).

Ensures systemd autostart service wro-open.service:
  • Runs as root (User=root) for 100% unrestricted GPIO, PWM, & Camera access.
  • Launches automatically on Pi power-up.
  • Centers steering to 0.0° neutral on boot.
  • Listens for START button (GPIO 17):
      - 1 Press  = Open Challenge
      - 2 Presses = Obstacle Challenge
"""
from __future__ import annotations

import argparse
import sys
import paramiko
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "10.190.125.234"
USER = "pi"
PASS = "pi123"

SERVICE_CONTENT = """[Unit]
Description=WRO Self Driving Car Competition Boot Selector
After=multi-user.target network.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/pi/wro
Environment=PYTHONUNBUFFERED=1
Environment=PYTHONIOENCODING=utf-8
ExecStart=/usr/bin/python3 -m main
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

def safe_print(txt: str) -> None:
    print(txt.encode("ascii", errors="replace").decode("ascii"), flush=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy WRO Competition Boot Selector to Pi")
    parser.add_argument("--host", default=HOST, help="Raspberry Pi IP address")
    args = parser.parse_args()

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"Connecting to Pi ({args.host})...", flush=True)
    client.connect(args.host, username=USER, password=PASS, timeout=10)

    # 1. Stop existing processes
    print("Stopping existing background processes on Pi...", flush=True)
    client.exec_command(
        "sudo systemctl stop wro-open.service 2>/dev/null || true; "
        "pkill -9 -f main.py 2>/dev/null || true; "
        "pkill -9 -f run_open.py 2>/dev/null || true; "
        "pkill -9 -f run_obstacle.py 2>/dev/null || true; "
        "pkill -9 -f test_camera_steer.py 2>/dev/null || true"
    )

    # 2. Upload all source code
    print("\nUploading source code C:\\Users\\user\\Projects\\wro-self-driving-car-2026\\src -> /home/pi/wro...", flush=True)
    sftp = client.open_sftp()
    src_dir = ROOT / "src"
    for path in src_dir.rglob("*.py"):
        rel = path.relative_to(src_dir)
        remote_path = f"/home/pi/wro/{rel.as_posix()}"
        remote_parent = "/".join(remote_path.split("/")[:-1])
        try:
            sftp.mkdir(remote_parent)
        except Exception:
            pass
        safe_print(f"  put {rel}")
        sftp.put(str(path), remote_path)

    # 3. Save & install systemd service with User=root
    remote_service_path = "/tmp/wro-open.service"
    with sftp.file(remote_service_path, "w") as f:
        f.write(SERVICE_CONTENT)
    sftp.close()

    cmds = [
        "sudo mv /tmp/wro-open.service /etc/systemd/system/wro-open.service",
        "sudo chmod 644 /etc/systemd/system/wro-open.service",
        "sudo systemctl daemon-reload",
        "sudo systemctl enable wro-open.service",
        "sudo systemctl restart wro-open.service"
    ]

    print("\nInstalling & activating competition boot service (User=root)...", flush=True)
    for cmd in cmds:
        _in, out, err = client.exec_command(cmd)
        out_txt = out.read().decode("utf-8", errors="ignore").strip()
        err_txt = err.read().decode("utf-8", errors="ignore").strip()
        if out_txt:
            safe_print(f"  [{cmd}] -> {out_txt}")
        if err_txt:
            safe_print(f"  [{cmd}] stderr: {err_txt}")

    print("\n============================================================", flush=True)
    print("  STANDALONE AUTOSTART SERVICE INSTALLED & ACTIVE! ", flush=True)
    print("============================================================", flush=True)
    print("  On Power-Up (No Laptop / No SSH needed):", flush=True)
    print("    1. Press START button 1x  -> Open Challenge", flush=True)
    print("    2. Press START button 2x  -> Obstacle Challenge + Parking FSM", flush=True)
    print("============================================================\n", flush=True)

    _in, out, err = client.exec_command("sudo systemctl status wro-open.service --no-pager")
    safe_print(out.read().decode("utf-8", errors="ignore"))
    client.close()

if __name__ == "__main__":
    main()
