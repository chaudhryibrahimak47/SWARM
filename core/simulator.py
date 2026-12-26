"""Playback state computed from a fixed set of trajectories."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from core.conflict_detection import Path, position_at
from core.robot import Position


@dataclass(frozen=True, slots=True)
class RobotFrame:
    robot: int
    position: Position
    state: Literal['Ready', 'Moving', 'Waiting', 'At goal']


def frame_at(paths: dict[int, Path], tick: int) -> tuple[RobotFrame, ...]:
    if tick < 0:
        raise ValueError('Tick must be nonnegative')
    frames = []
    for robot, path in paths.items():
        cell = position_at(path, tick)
        if tick >= len(path) - 1:
            state = 'At goal'
        elif tick == 0:
            state = 'Ready'
        else:
            state = 'Waiting' if cell == path[tick - 1] else 'Moving'
        frames.append(RobotFrame(robot, cell, state))
    return tuple(frames)


def cell_visits(paths: dict[int, Path], tick: int) -> Counter[Position]:
    """Count route visits through this tick, excluding time parked after arrival."""
    return Counter(cell for path in paths.values() for cell in path[:tick + 1])
