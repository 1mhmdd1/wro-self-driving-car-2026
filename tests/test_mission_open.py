from robot.mission_open import OpenConfig, _steer_decision
from robot import pins


def test_open_config_defaults():
    cfg = OpenConfig()
    assert cfg.front_gate_cm == 70.0
    assert cfg.peel_cm == 20.0
    assert cfg.peel_steer_deg == 12.0


def test_steer_decision_open_straight():
    cfg = OpenConfig()
    # C > 70 and sides clear -> GO
    steer, tag = _steer_decision(100.0, 50.0, 50.0, cfg)
    assert tag == "GO"
    assert steer == pins.STEER_TRIM_DEG


def test_steer_decision_open_peel_left_wall():
    cfg = OpenConfig()
    # C > 70, FL scraping (<= 20) -> PEEL_R (steer away from left wall)
    steer, tag = _steer_decision(100.0, 15.0, 50.0, cfg)
    assert tag == "PEEL_R"
    assert steer == pins.STEER_TRIM_DEG + cfg.peel_steer_deg


def test_steer_decision_open_peel_right_wall():
    cfg = OpenConfig()
    # C > 70, FR scraping (<= 20) -> PEEL_L (steer away from right wall)
    steer, tag = _steer_decision(100.0, 50.0, 18.0, cfg)
    assert tag == "PEEL_L"
    assert steer == pins.STEER_TRIM_DEG - cfg.peel_steer_deg


def test_steer_decision_open_peel_both_scraping():
    cfg = OpenConfig()
    # C > 70, both scraping, FL closer -> PEEL_R
    steer, tag = _steer_decision(100.0, 12.0, 18.0, cfg)
    assert tag == "PEEL_R"
    assert steer == pins.STEER_TRIM_DEG + cfg.peel_steer_deg


def test_steer_decision_closed_turn():
    cfg = OpenConfig()
    # C <= 70, FL <= 70 -> TURN_R (clamped to MAX_STEER_DEG)
    steer, tag = _steer_decision(50.0, 30.0, 80.0, cfg)
    assert tag == "TURN_R"
    assert steer == pins.MAX_STEER_DEG
