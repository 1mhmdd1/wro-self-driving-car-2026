"""Optional wall ranging — ToF or 2D LiDAR. Stub until hardware is added."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from vision.lane_detector import LaneResult


@dataclass
class RangingResult:
    left_mm: Optional[float]
    right_mm: Optional[float]
    confidence: float

    @property
    def lateral_error(self) -> float:
        """-1..1 from wall balance. Negative = closer to left wall."""
        if self.left_mm is None or self.right_mm is None:
            return 0.0
        total = self.left_mm + self.right_mm
        if total < 1:
            return 0.0
        return float((self.right_mm - self.left_mm) / total)


class RangingSensor:
    """Placeholder driver. Replace read() when VL53L0X or LiDAR is wired."""

    def __init__(self, sensor_type: str = "none") -> None:
        self.sensor_type = sensor_type

    def read(self) -> RangingResult:
        # TODO: I2C dual VL53L0X or USB LiDAR scan → left_mm / right_mm
        return RangingResult(left_mm=None, right_mm=None, confidence=0.0)

    def close(self) -> None:
        pass


def fused_lateral_error(
    lane: LaneResult,
    ranging: RangingResult,
    lane_weight: float = 0.7,
) -> float:
    """Blend camera and ranging errors when both are available."""
    if ranging.confidence <= 0:
        return lane.lateral_error
    if lane.confidence <= 0.2:
        return ranging.lateral_error
    w = max(0.0, min(1.0, lane_weight))
    return w * lane.lateral_error + (1.0 - w) * ranging.lateral_error
