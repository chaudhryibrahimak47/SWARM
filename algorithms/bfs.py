"""Breadth-first search on the unit-cost warehouse graph."""

from collections import deque

from algorithms.search_result import SearchResult, check_endpoints, reconstruct_path
from core.robot import Position
from core.warehouse import Warehouse


def bfs(warehouse: Warehouse, start: Position, goal: Position) -> SearchResult:
    """Return a shortest path in number of moves, or report exhaustion."""
    check_endpoints(warehouse, start, goal)
    frontier = deque([start])
    parent: dict[Position, Position | None] = {start: None}
    explored: list[Position] = []
    while frontier:
        current = frontier.popleft()
        explored.append(current)
        if current == goal:
            path = reconstruct_path(parent, goal)
            return SearchResult(path, len(path) - 1, tuple(explored))
        for neighbor in warehouse.neighbors(current):
            if neighbor not in parent:
                parent[neighbor] = current
                frontier.append(neighbor)
    return SearchResult(None, None, tuple(explored))
