"""High-level mission states for WRO challenges."""

from __future__ import annotations

from enum import Enum, auto


class RunMode(Enum):
    OPEN = auto()
    OBSTACLE = auto()


class MissionState(Enum):
    WAIT_START = auto()
    DRIVING = auto()
    PARKING = auto()
    DONE = auto()


class MissionController:
    def __init__(self, mode: RunMode, laps_required: int) -> None:
        self.mode = mode
        self.laps_required = laps_required
        self.state = MissionState.WAIT_START
        self.laps_completed = 0

    def on_start_pressed(self) -> None:
        if self.state == MissionState.WAIT_START:
            self.state = MissionState.DRIVING

    def on_lap_complete(self) -> None:
        if self.state != MissionState.DRIVING:
            return
        self.laps_completed += 1
        if self.laps_completed >= self.laps_required:
            if self.mode == RunMode.OBSTACLE:
                self.state = MissionState.PARKING
            else:
                self.state = MissionState.DONE

    def on_parked(self) -> None:
        self.state = MissionState.DONE
