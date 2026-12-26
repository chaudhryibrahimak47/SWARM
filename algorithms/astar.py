"""A* search with a consistent Manhattan heuristic and unit transitions."""

from collections.abc import Callable

from algorithms._heap_search import heap_search
from algorithms.search_result import SearchResult
from core.robot import Position
from core.warehouse import Warehouse


def manhattan(position: Position, goal: Position) -> int:
    """Lower bound on cardinal moves between two cells."""
    return abs(position[0] - goal[0]) + abs(position[1] - goal[1])


def astar(
    warehouse: Warehouse, start: Position, goal: Position, *, check_deadline: Callable[[], None] | None = None
) -> SearchResult:
    """Return a shortest unit-cost path using f = g + Manhattan distance."""
    return heap_search(warehouse, start, goal, lambda position: manhattan(position, goal), check_deadline=check_deadline)
