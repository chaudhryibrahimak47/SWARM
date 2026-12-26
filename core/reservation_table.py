"""Vertex and directed-edge reservations indexed by arrival tick."""

from core.conflict_detection import Path
from core.robot import Position


class ReservationTable:
    def __init__(self) -> None:
        self.vertices: set[tuple[Position, int]] = set()
        self.edges: set[tuple[Position, Position, int]] = set()
        self.parked: dict[Position, int] = {}
        self.last_visit: dict[Position, int] = {}

    def reserve(self, path: Path) -> None:
        for tick, cell in enumerate(path):
            self.vertices.add((cell, tick))
            self.last_visit[cell] = max(tick, self.last_visit.get(cell, -1))
            if tick:
                self.edges.add((path[tick - 1], cell, tick))
        self.parked[path[-1]] = len(path) - 1

    def occupied(self, cell: Position, tick: int) -> bool:
        parked_since = self.parked.get(cell)
        return (cell, tick) in self.vertices or (parked_since is not None and tick >= parked_since)

    def swap(self, source: Position, target: Position, tick: int) -> bool:
        return (target, source, tick) in self.edges

    def can_park(self, cell: Position, tick: int) -> bool:
        return cell not in self.parked and tick > self.last_visit.get(cell, -1)
