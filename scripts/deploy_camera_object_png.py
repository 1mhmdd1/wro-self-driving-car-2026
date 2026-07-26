"""Deploy camera object test, run on Pi, download PNGs to Desktop."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import paramiko

HOST = "10.254.206.235"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
LOCAL = Path(__file__).with_name("test_camera_object_png.py")
REMOTE = "/home/pi/test_camera_object_png.py"
DESKTOP = Path(r"C:\Users\user\Desktop")


def run(client: paramiko.SSHClient, command: str, timeout_s: float = 90) -> int:
    print(f"$ {command}", flush=True)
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
        client.connect(HOST, username=USER, key_filename=KEY, timeout=20)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20)

    # Free camera if another process holds it
    run(client, "pkill -f test_camera_object_png.py || true; pkill -f run_obstacle || true; pkill -f obstacle_track_test.py || true", 15)

    sftp = client.open_sftp()
    sftp.put(str(LOCAL), REMOTE)
    sftp.close()

    print("\n>>> Point camera at red/green pillar(s) now\n", flush=True)
    rc = run(client, f"python3 {REMOTE}", timeout_s=60)
    if rc != 0:
        client.close()
        raise SystemExit(rc)

    sftp = client.open_sftp()
    remote_files = [
        "camera_object_detect.png",
        "camera_object_detect_1.png",
        "camera_object_detect_2.png",
        "camera_object_detect_3.png",
        "camera_object_raw_1.png",
    ]
    print("\nDownloading PNGs to Desktop...", flush=True)
    for name in remote_files:
        remote = f"/home/pi/{name}"
        local = DESKTOP / name
        try:
            sftp.get(remote, str(local))
            print(f"  saved {local}", flush=True)
        except FileNotFoundError:
            print(f"  skip missing {name}", flush=True)
    sftp.close()
    client.close()
    print("\nOpen camera_object_detect.png on your Desktop", flush=True)


if __name__ == "__main__":
    main()
