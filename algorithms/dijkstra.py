"""Dijkstra's algorithm on a weighted warehouse grid."""

from collections.abc import Mapping

from algorithms._heap_search import Edge, heap_search
from algorithms.search_result import Cost, SearchResult
from core.robot import Position
from core.warehouse import Warehouse


def dijkstra(
    warehouse: Warehouse,
    start: Position,
    goal: Position,
    *,
    edge_costs: Mapping[Edge, Cost] | None = None,
) -> SearchResult:
    """Minimize cost with optional nonnegative directed edge overrides.

    Each omitted edge costs one. Zero-cost edges are allowed. Both directions
    of an edge can be specified separately without changing grid topology.
    """
    return heap_search(warehouse, start, goal, lambda _: 0, edge_costs)
