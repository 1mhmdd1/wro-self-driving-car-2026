"""Stop Open/Obstacle runs on the Pi and kill local deploy if needed."""
from __future__ import annotations

import paramiko

HOST = "10.190.125.234"
USER = "pi"
KEY = r"C:\Users\user\.ssh\id_ed25519"
PASSWORD = "pi123"
CMD = (
    "pkill -9 -f 'python3 -m run_open'; "
    "pkill -9 -f 'python3 -m run_obstacle'; "
    "pkill -9 -f run_open; "
    "pkill -9 -f run_obstacle; "
    "echo STOPPED"
)


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(HOST, username=USER, key_filename=KEY, timeout=12)
    except Exception:
        client.connect(HOST, username=USER, password=PASSWORD, timeout=12)
    _stdin, stdout, stderr = client.exec_command(CMD)
    print(stdout.read().decode(errors="ignore"))
    err = stderr.read().decode(errors="ignore")
    if err:
        print(err)
    client.close()


if __name__ == "__main__":
    main()
