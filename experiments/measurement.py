"""Fleet planning measurements with separately traced Python allocations."""

import tracemalloc
from collections.abc import Sequence
from dataclasses import dataclass
from time import perf_counter_ns

from algorithms.congestion_aware import Weights
from algorithms.dispatch import plan_fleet
from algorithms.prioritized_planning import Strategy
from core.planning import Plan, SearchLimits, Status
from core.robot import Robot
from core.warehouse import Warehouse
from experiments.metrics import MotionMetrics, motion_metrics

from threading import Lock

MEASUREMENT_LOCK = Lock()


@dataclass(frozen=True, slots=True)
class MeasuredPlan:
    plan: Plan
    runtime_ms: float
    peak_python_bytes: int | None
    motion: MotionMetrics | None


def measure_plan(
    warehouse: Warehouse, robots: Sequence[Robot], limits: SearchLimits, strategy: Strategy,
    weights: Weights = Weights(), *, profile: bool = True,
) -> MeasuredPlan:
    with MEASUREMENT_LOCK:
        if tracemalloc.is_tracing():
            raise RuntimeError('End the existing tracemalloc session before measuring')
        started = perf_counter_ns()
        result = plan_fleet(warehouse, robots, limits, strategy, weights)
        elapsed_ms = (perf_counter_ns() - started) / 1_000_000
        peak = None
        if profile and result.status != Status.TIMEOUT:
            # Tracing slows Python search, so allow safely bounded extra profiling time.
            profiling_limits = SearchLimits(limits.horizon, min(limits.timeout * 4, max(12, limits.timeout)))
            tracemalloc.start()
            try:
                profiled = plan_fleet(warehouse, robots, profiling_limits, strategy, weights)
                _, sample = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            if profiled == result:
                peak = sample
    return MeasuredPlan(result, elapsed_ms, peak, motion_metrics(result.paths) if result.paths else None)
