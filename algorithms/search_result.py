"""Results and shared path reconstruction for single-agent searches."""

from dataclasses import dataclass

from core.robot import Position
from core.warehouse import Warehouse

type Cost = int | float


@dataclass(frozen=True, slots=True)
class SearchResult:
    """A path and its cost, or an exhausted search with both fields set to None."""

    path: tuple[Position, ...] | None
    cost: Cost | None
    explored: tuple[Position, ...]

    @property
    def nodes_expanded(self) -> int:
        """Count accepted removals from the frontier, including the goal."""
        return len(self.explored)


def check_endpoints(warehouse: Warehouse, start: Position, goal: Position) -> None:
    for label, position in (("Start", start), ("Goal", goal)):
        if not warehouse.is_traversable(position):
            raise ValueError(f"{label} {position} must be a traversable cell")


def reconstruct_path(parent: dict[Position, Position | None], goal: Position) -> tuple[Position, ...]:
    """Follow parent links back to the start and reverse the chain."""
    path = [goal]
    while (previous := parent[path[-1]]) is not None:
        path.append(previous)
    return tuple(reversed(path))
