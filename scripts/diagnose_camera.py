"""Remote camera hardware diagnose."""
from __future__ import annotations

import sys

import paramiko

HOST = "10.254.206.235"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"

CMDS = [
    "libcamera-hello --list-cameras 2>&1 || rpicam-hello --list-cameras 2>&1 || true",
    "vcgencmd get_camera 2>&1 || true",
    "ls -la /dev/video* 2>&1 | head -20 || true",
    "dmesg | grep -iE 'imx219|unicam|csi|ov5647|camera' | tail -40 || true",
    "grep -E 'camera|dtoverlay|start_x|gpu_mem' /boot/firmware/config.txt 2>/dev/null || grep -E 'camera|dtoverlay|start_x|gpu_mem' /boot/config.txt 2>/dev/null || true",
]


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    for cmd in CMDS:
        print(f"\n$ {cmd}", flush=True)
        _i, out, err = client.exec_command(cmd, get_pty=True)
        text = out.read().decode(errors="ignore") + err.read().decode(errors="ignore")
        sys.stdout.write(text)
        sys.stdout.flush()
    client.close()


if __name__ == "__main__":
    main()
