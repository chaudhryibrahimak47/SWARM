"""Compute motion and conflict statistics from full trajectories."""

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import pairwise

from core.conflict_detection import Path, conflicts


@dataclass(frozen=True, slots=True)
class MotionMetrics:
    distance: int
    sum_of_costs: int
    makespan: int
    waiting: int
    vertex_conflicts: int
    edge_conflicts: int


def motion_metrics(paths: Mapping[int, Path]) -> MotionMetrics:
    costs = [len(path) - 1 for path in paths.values()]
    waiting = sum(a == b for path in paths.values() for a, b in pairwise(path))
    vertex = edge = 0
    for conflict in conflicts(paths):
        vertex += conflict.kind == 'vertex'
        edge += conflict.kind == 'edge'
    total = sum(costs)
    return MotionMetrics(total - waiting, total, max(costs, default=0), waiting, vertex, edge)
