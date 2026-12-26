"""Priority queue and relaxation shared by Dijkstra and A*."""

from collections.abc import Callable, Mapping
from heapq import heappop, heappush
from itertools import count
from math import inf, isfinite

from algorithms.search_result import Cost, SearchResult, check_endpoints, reconstruct_path
from core.robot import Position
from core.warehouse import Warehouse

type Edge = tuple[Position, Position]


def heap_search(
    warehouse: Warehouse,
    start: Position,
    goal: Position,
    estimate: Callable[[Position], int],
    edge_costs: Mapping[Edge, Cost] | None = None,
    *, check_deadline: Callable[[], None] | None = None,
) -> SearchResult:
    check_endpoints(warehouse, start, goal)
    costs = dict(edge_costs) if edge_costs is not None else {}
    for (source, target), cost in costs.items():
        if target not in warehouse.neighbors(source):
            raise ValueError(f"Invalid edge {source} → {target}")
        if not isinstance(cost, (int, float)) or cost < 0 or (isinstance(cost, float) and not isfinite(cost)):
            raise ValueError(f"Edge {source} → {target} must have a finite nonnegative cost")

    order = count()
    frontier: list[tuple[Cost, int, Cost, Position]] = [(estimate(start), next(order), 0, start)]
    best: dict[Position, Cost] = {start: 0}
    parent: dict[Position, Position | None] = {start: None}
    explored: list[Position] = []
    overflowed = False

    while frontier:
        if check_deadline is not None:
            check_deadline()
        _, _, current_cost, current = heappop(frontier)
        if current_cost != best[current]:
            continue  # A better path was queued after this entry.
        explored.append(current)
        if current == goal:
            return SearchResult(reconstruct_path(parent, goal), current_cost, tuple(explored))

        for neighbor in warehouse.neighbors(current):
            step_cost = costs.get((current, neighbor), 1) if costs else 1
            try:
                candidate = current_cost + step_cost
            except OverflowError:
                overflowed = True
                continue
            if isinstance(candidate, float) and not isfinite(candidate):
                overflowed = True
                continue
            if candidate < best.get(neighbor, inf):
                best[neighbor] = candidate
                parent[neighbor] = current
                heappush(frontier, (candidate + estimate(neighbor), next(order), candidate, neighbor))

    if overflowed:
        raise OverflowError("Search exhausted after encountering an unrepresentable path cost")
    return SearchResult(None, None, tuple(explored))
