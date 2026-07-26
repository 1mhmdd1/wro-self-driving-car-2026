"""TB6612 motor + steering servo."""
from __future__ import annotations

import time

from robot import pins


class Drive:
    def __init__(
        self,
        trim_deg: float = pins.STEER_TRIM_DEG,
        invert_steer: bool = getattr(pins, "STEER_INVERT", False),
    ) -> None:
        from gpiozero import AngularServo, DigitalOutputDevice, PWMOutputDevice

        self.trim = float(trim_deg)
        self.max_steer = float(pins.MAX_STEER_DEG)
        self.invert_steer = bool(invert_steer)

        self.pwm = PWMOutputDevice(pins.PWMA, frequency=1000, initial_value=0)
        self.ain1 = DigitalOutputDevice(pins.AIN1, initial_value=False)
        self.ain2 = DigitalOutputDevice(pins.AIN2, initial_value=False)
        self.stby = DigitalOutputDevice(pins.STBY, initial_value=False)

        # Standard MG996 pulse width (0.6ms to 2.4ms) prevents saturation / binding
        self.servo = AngularServo(
            pins.SERVO,
            min_angle=-self.max_steer,
            max_angle=self.max_steer,
            min_pulse_width=0.0006,
            max_pulse_width=0.0024,
            initial_angle=self.trim,
        )
        self._angle = self.trim

    def enable(self) -> None:
        self.stby.on()

    def center_steering(self, hold_s: float = 0.5) -> None:
        """Park wheels straight before starting."""
        self.steer(self.trim)
        time.sleep(hold_s)

    def forward(self, speed: float) -> None:
        self.ain1.on()
        self.ain2.off()
        self.pwm.value = max(0.0, min(1.0, float(speed)))

    def reverse(self, speed: float) -> None:
        self.ain1.off()
        self.ain2.on()
        self.pwm.value = max(0.0, min(1.0, float(speed)))

    def stop(self) -> None:
        self.pwm.value = 0
        self.ain1.off()
        self.ain2.off()

    def steer(self, angle_deg: float) -> None:
        angle = float(angle_deg)
        self._angle = angle
        # Invert angle if linkage orientation requires reversed PWM mapping
        target = -angle if self.invert_steer else angle
        servo_angle = max(-self.max_steer, min(self.max_steer, target))
        self.servo.angle = servo_angle

    @property
    def steer_angle(self) -> float:
        return self._angle

    def detach_steering(self) -> None:
        self.servo.detach()

    def close(self) -> None:
        self.stop()
        self.stby.off()
        try:
            self.steer(self.trim)
            time.sleep(0.15)
        finally:
            self.servo.close()
            self.pwm.close()
            self.ain1.close()
            self.ain2.close()
            self.stby.close()
