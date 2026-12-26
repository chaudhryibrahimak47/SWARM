"""Synchronous occupancy and conflict detection with persistent goals."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

from core.robot import Position

type Path = tuple[Position, ...]


@dataclass(frozen=True, slots=True)
class Conflict:
    kind: Literal['vertex', 'edge']
    tick: int
    first: int
    second: int
    cell: Position
    previous: Position | None = None


def position_at(path: Path, tick: int) -> Position:
    return path[min(tick, len(path) - 1)]


def conflicts(paths: Mapping[int, Path], *, first_tick: int = 0) -> Iterator[Conflict]:
    """Yield every colliding pair in chronological order; edge time is arrival time."""
    makespan = max((len(path) - 1 for path in paths.values()), default=0)
    for tick in range(first_tick, makespan + 1):
        occupants: dict[Position, list[int]] = {}
        moves: dict[tuple[Position, Position], list[int]] = {}
        for robot, path in paths.items():
            cell = position_at(path, tick)
            occupants.setdefault(cell, []).append(robot)
            if tick:
                previous = position_at(path, tick - 1)
                if previous != cell:
                    for other in moves.get((cell, previous), ()):
                        yield Conflict('edge', tick, robot, other, cell, previous)
                    moves.setdefault((previous, cell), []).append(robot)
        for cell, robots in occupants.items():
            for first, second in combinations(robots, 2):
                yield Conflict('vertex', tick, first, second, cell)
