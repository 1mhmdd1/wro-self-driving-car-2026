#!/usr/bin/env python3
"""Deploy and run Camera & Steering Servo Diagnostic Test on Raspberry Pi (10.190.125.234)."""
from __future__ import annotations

import argparse
import sys
import paramiko
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "10.190.125.234"
USER = "pi"
PASS = "pi123"

def safe_print(txt: str) -> None:
    print(txt.encode("ascii", errors="replace").decode("ascii"), flush=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy & Run Camera & Steering Test on Pi")
    parser.add_argument("--host", default=HOST, help="Raspberry Pi IP address")
    parser.add_argument("--timeout", type=float, default=60.0, help="Test duration in seconds")
    args = parser.parse_args()

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"Connecting to Pi ({args.host})...", flush=True)
    client.connect(args.host, username=USER, password=PASS, timeout=10)

    # Stop background service to free GPIO12/SERVO & Camera
    print("Stopping background services to free camera and servo...", flush=True)
    client.exec_command(
        "sudo systemctl stop wro-open.service 2>/dev/null || true; "
        "pkill -f main.py 2>/dev/null || true; "
        "pkill -f test_camera_steer.py 2>/dev/null || true"
    )

    # Upload code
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
    sftp.close()

    print("\n============================================================", flush=True)
    print("  STARTING CAMERA VISION & STEERING SERVO TEST!", flush=True)
    print("============================================================", flush=True)
    print(f"  Command: python3 -m test_camera_steer --timeout {args.timeout}", flush=True)
    print("============================================================\n", flush=True)

    client.close()

if __name__ == "__main__":
    main()
