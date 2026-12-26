"""Run one of SWARM's fleet planners on a common input."""

from collections.abc import Sequence

from algorithms.congestion_aware import Weights
from algorithms.prioritized_planning import Strategy, prioritized_plan
from core.planning import Plan, SearchLimits
from core.robot import Robot
from core.warehouse import Warehouse


def plan_fleet(
    warehouse: Warehouse, robots: Sequence[Robot], limits: SearchLimits, strategy: Strategy,
    weights: Weights = Weights(),
) -> Plan:
    if strategy == Strategy.CBS:
        from algorithms.cbs import cbs

        return cbs(warehouse, robots, limits)
    return prioritized_plan(warehouse, robots, limits, strategy, weights)
