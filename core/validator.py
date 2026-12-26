"""Independent checks of paths produced by single-agent planners."""

from collections.abc import Mapping, Sequence
from itertools import pairwise

from core.conflict_detection import Conflict, Path, conflicts
from core.robot import Position, Robot
from core.warehouse import Warehouse


def validate_single_agent_path(
    warehouse: Warehouse, start: Position, goal: Position, path: Sequence[Position]
) -> None:
    """Raise ValueError for an incorrect endpoint, cell, or move."""
    _validate_path(warehouse, start, goal, path, allow_wait=False)


def _validate_path(
    warehouse: Warehouse, start: Position, goal: Position, path: Sequence[Position], *, allow_wait: bool
) -> None:
    if not path or path[0] != start or path[-1] != goal:
        raise ValueError("Path must begin at the start and end at the goal")
    for position in path:
        if not warehouse.is_traversable(position):
            raise ValueError(f"Path visits a blocked or out-of-bounds cell {position}")
    for (x, y), (next_x, next_y) in pairwise(path):
        if (x, y) == goal:
            raise ValueError("Path leaves the goal after arrival")
        distance = abs(x - next_x) + abs(y - next_y)
        if distance > 1 or (distance == 0 and not allow_wait):
            raise ValueError(f"Invalid cardinal move {(x, y)} → {(next_x, next_y)}")


def validate_plan(
    warehouse: Warehouse, robots: Sequence[Robot], paths: Mapping[int, Path]
) -> tuple[Conflict, ...]:
    """Require complete legal trajectories and independently report their pairwise conflicts."""
    if set(paths) != {robot.id for robot in robots} or len(paths) != len(robots):
        raise ValueError('A trajectory is required for every robot ID')
    for robot in robots:
        _validate_path(warehouse, robot.start, robot.goal, paths[robot.id], allow_wait=True)
    return tuple(conflicts(paths))
