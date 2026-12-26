"""Shared time budgets and outcome types for MAPF planners."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite
from time import perf_counter

from core.conflict_detection import Path
from core.robot import Robot
from core.warehouse import Warehouse


class Status(StrEnum):
    SOLVED = 'Solved'
    INFEASIBLE = 'Infeasible'
    HORIZON = 'Horizon exhausted'
    TIMEOUT = 'Timed out'
    FAILED = 'Priority order failed'
    INDEPENDENT = 'Independent routes (no conflicts detected)'
    UNCOORDINATED = 'Conflicting independent paths'


@dataclass(frozen=True, slots=True)
class SearchLimits:
    horizon: int = 300
    timeout: float = 3.0

    def __post_init__(self) -> None:
        if self.horizon < 0 or self.timeout < 0 or not isfinite(self.timeout):
            raise ValueError('Use a nonnegative horizon and a finite nonnegative timeout')


@dataclass(frozen=True, slots=True)
class Plan:
    status: Status
    paths: dict[int, Path]
    expanded: int = 0
    detail: str = ''
    order: tuple[int, ...] = ()
    high_level_nodes: int = 0


def check_problem(warehouse: Warehouse, robots: Sequence[Robot]) -> None:
    if not robots:
        raise ValueError('Select at least one robot')
    if len({robot.id for robot in robots}) != len(robots):
        raise ValueError('Robot IDs must be distinct')
    if len({robot.start for robot in robots}) != len(robots):
        raise ValueError('Robot starts must be distinct')
    if len({robot.goal for robot in robots}) != len(robots):
        raise ValueError('Robot goals must be distinct')
    for robot in robots:
        if not warehouse.is_traversable(robot.start) or not warehouse.is_traversable(robot.goal):
            raise ValueError(f'R{robot.id:02d} has a blocked or out-of-bounds endpoint')


class Deadline:
    def __init__(self, seconds: float) -> None:
        self.end = perf_counter() + seconds

    def check(self) -> None:
        if perf_counter() >= self.end:
            raise TimeoutError('The planning budget expired')
