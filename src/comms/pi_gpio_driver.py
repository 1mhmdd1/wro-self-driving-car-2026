"""Pi-only motor + servo control via GPIO (no Arduino).

Requires pigpio on the Raspberry Pi:
  sudo apt install pigpio python3-pigpio
  sudo systemctl enable pigpiod && sudo systemctl start pigpiod
"""

from __future__ import annotations


class PiGpioDriver:
    def __init__(
        self,
        motor_a: tuple[int, int],
        motor_b: tuple[int, int],
        servo_pin: int,
        mock: bool = False,
    ) -> None:
        self.mock = mock
        self._motor_a = motor_a
        self._motor_b = motor_b
        self._servo_pin = servo_pin
        self._pi = None
        if not mock:
            import pigpio

            self._pi = pigpio.pi()
            if not self._pi.connected:
                raise RuntimeError("pigpio daemon not running — start pigpiod")
            for pin in (*motor_a, *motor_b):
                self._pi.set_mode(pin, pigpio.OUTPUT)
            self._pi.set_mode(servo_pin, pigpio.OUTPUT)
            self._pi.set_PWM_frequency(servo_pin, 50)

    def _set_motor_pair(self, pins: tuple[int, int], pct: int) -> None:
        pct = max(-100, min(100, int(pct)))
        pwm = int(abs(pct) * 2.55)
        if self.mock:
            return
        assert self._pi is not None
        if pct >= 0:
            self._pi.write(pins[0], 1)
            self._pi.write(pins[1], 0)
            self._pi.set_PWM_dutycycle(pins[0], pwm)
            self._pi.set_PWM_dutycycle(pins[1], 0)
        else:
            self._pi.write(pins[0], 0)
            self._pi.write(pins[1], 1)
            self._pi.set_PWM_dutycycle(pins[0], 0)
            self._pi.set_PWM_dutycycle(pins[1], pwm)

    def send_drive(self, throttle: int, steer: int) -> None:
        steer = max(-30, min(30, int(steer)))
        if self.mock:
            print(f"[mock gpio] T={throttle} S={steer}")
            return
        self._set_motor_pair(self._motor_a, throttle)
        self._set_motor_pair(self._motor_b, throttle)
        # ~1 ms per degree from 1500 µs center; tune per servo
        pulse = 1500 + steer * 10
        assert self._pi is not None
        self._pi.set_servo_pulsewidth(self._servo_pin, pulse)

    def stop(self) -> None:
        self.send_drive(0, 0)

    def ping(self) -> bool:
        return True

    def close(self) -> None:
        if self._pi is not None:
            self.stop()
            self._pi.stop()
