"""USB serial bridge to Arduino motor controller."""

from __future__ import annotations

import time
from typing import Optional


class SerialBridge:
    def __init__(self, port: str, baud: int, mock: bool = False) -> None:
        self.mock = mock
        self._ser: Optional[object] = None
        if not mock:
            import serial

            self._ser = serial.Serial(port, baud, timeout=0.1)
            time.sleep(2.0)  # Arduino reset after USB open

    def send_drive(self, throttle: int, steer: int) -> None:
        throttle = max(-100, min(100, int(throttle)))
        steer = max(-30, min(30, int(steer)))
        line = f"T,{throttle} S,{steer}\n"
        if self.mock:
            print(f"[mock serial] {line.strip()}")
            return
        assert self._ser is not None
        self._ser.write(line.encode("ascii"))

    def stop(self) -> None:
        if self.mock:
            print("[mock serial] STOP")
            return
        assert self._ser is not None
        self._ser.write(b"STOP\n")

    def ping(self) -> bool:
        if self.mock:
            return True
        assert self._ser is not None
        self._ser.write(b"PING\n")
        line = self._ser.readline().decode("ascii", errors="ignore").strip()
        return line == "PONG"

    def close(self) -> None:
        if self._ser is not None:
            self.stop()
            self._ser.close()
