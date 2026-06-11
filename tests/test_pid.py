from control.pid import PID


def test_pid_proportional_response():
    pid = PID(kp=1.0, ki=0.0, kd=0.0)
    out = pid.update(error=0.5, dt=0.1)
    assert abs(out - 0.5) < 1e-6


def test_pid_reset_clears_state():
    pid = PID(kp=1.0, ki=0.1, kd=0.1)
    pid.update(1.0, 0.1)
    pid.reset()
    assert pid.update(0.0, 0.1) == 0.0
