"""Rank robots using congestion measured on static preliminary routes."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import pairwise
from math import isfinite

from core.conflict_detection import Path
from core.planning import Deadline
from core.warehouse import Warehouse


@dataclass(frozen=True, slots=True)
class Weights:
    distance: float = 1.0
    overlap: float = 2.0
    bottleneck: float = 1.0
    conflicts: float = 2.0

    def __post_init__(self) -> None:
        values = (self.distance, self.overlap, self.bottleneck, self.conflicts)
        if any(not isfinite(value) or value < 0 for value in values):
            raise ValueError('Congestion weights must be finite and nonnegative')


def congestion_scores(
    warehouse: Warehouse, routes: Mapping[int, Path], weights: Weights, deadline: Deadline
) -> dict[int, float]:
    """Score route length, spatial overlap, low-degree cells, and timed conflicts."""
    traffic = Counter(cell for path in routes.values() for cell in path)
    visits = Counter((tick, cell) for path in routes.values() for tick, cell in enumerate(path))
    moves = Counter((tick, a, b) for path in routes.values() for tick, (a, b) in enumerate(pairwise(path), 1))
    narrow = {cell for cell in traffic if sum(1 for _ in warehouse.neighbors(cell)) <= 2}
    longest = max(1, max(len(path) - 1 for path in routes.values()))
    others = max(1, len(routes) - 1)
    scores = {}
    for robot, path in routes.items():
        deadline.check()
        risky = {tick for tick, cell in enumerate(path) if visits[tick, cell] > 1}
        risky.update(tick for tick, (a, b) in enumerate(pairwise(path), 1) if moves[tick, b, a])
        scores[robot] = (
            weights.distance * (len(path) - 1) / longest
            + weights.overlap * sum(traffic[cell] - 1 for cell in path) / (len(path) * others)
            + weights.bottleneck * sum(cell in narrow for cell in path) / len(path)
            + weights.conflicts * len(risky) / len(path)
        )
    return scores
