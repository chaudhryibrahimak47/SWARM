"""Validate, label, and report same-instance fleet planner measurements."""

from collections.abc import Sequence
from dataclasses import dataclass

from algorithms.congestion_aware import Weights
from algorithms.prioritized_planning import Strategy
from core.conflict_detection import Conflict
from core.planning import SearchLimits, Status
from core.robot import Robot
from core.validator import validate_plan
from core.warehouse import Warehouse
from experiments.measurement import MeasuredPlan, measure_plan


@dataclass(frozen=True, slots=True)
class FleetResult:
    strategy: Strategy
    measured: MeasuredPlan
    conflicts: tuple[Conflict, ...] | None = None
    validation_error: str = ''

    @property
    def valid(self) -> bool:
        return (self.strategy != Strategy.INDEPENDENT and self.measured.plan.status == Status.SOLVED
                and self.conflicts == () and self.measured.motion is not None)

    @property
    def outcome(self) -> str:
        if self.validation_error:
            return 'Invalid trajectories'
        if self.conflicts:
            return 'Conflicting independent paths' if self.strategy == Strategy.INDEPENDENT else 'Invalid · conflicts detected'
        return str(self.measured.plan.status)

    @property
    def validity(self) -> str:
        if self.valid:
            return 'Validated · collision-free'
        if self.validation_error or self.conflicts:
            return 'Invalid'
        if self.conflicts == () and self.strategy == Strategy.INDEPENDENT:
            return 'Uncoordinated baseline · clear replay'
        return 'No valid fleet plan'

    @property
    def makespan(self) -> int:
        motion = self.measured.motion
        return motion.makespan if self.conflicts is not None and motion is not None else 0


def compare_fleets(
    warehouse: Warehouse, robots: tuple[Robot, ...], strategies: Sequence[Strategy], limits: SearchLimits, weights: Weights,
) -> tuple[FleetResult, ...]:
    """Measure each planner with the exact same map, assignment tuple, and search limits."""
    rows = []
    for strategy in strategies:
        measured = measure_plan(warehouse, robots, limits, strategy, weights)
        paths = measured.plan.paths
        if not paths:
            error = 'The planner reported success without complete trajectories.' if measured.plan.status == Status.SOLVED else ''
            rows.append(FleetResult(strategy, measured, validation_error=error))
            continue
        try:
            events = validate_plan(warehouse, robots, paths)
        except ValueError as error:
            rows.append(FleetResult(strategy, measured, validation_error=str(error)))
        else:
            rows.append(FleetResult(strategy, measured, conflicts=events))
    return tuple(rows)


def result_row(result: FleetResult) -> dict:
    """Keep invalid or incomplete path quality out of the comparison table."""
    measured = result.measured
    motion = measured.motion if result.valid else None
    events = result.conflicts
    return {
        'Planner': str(result.strategy),
        'Outcome': result.outcome,
        'Solution validity': result.validity,
        'Planning success': result.valid,
        'Timed out': measured.plan.status == Status.TIMEOUT,
        'Runtime (ms)': measured.runtime_ms,
        'Peak Python (KiB)': None if measured.peak_python_bytes is None else measured.peak_python_bytes / 1024,
        'Nodes expanded': measured.plan.expanded,
        'Robots reaching goal': len(measured.plan.paths) if result.valid else None,
        'Travel distance': None if motion is None else motion.distance,
        'Sum of costs': None if motion is None else motion.sum_of_costs,
        'Makespan': None if motion is None else motion.makespan,
        'Waiting time': None if motion is None else motion.waiting,
        'Vertex conflicts': None if events is None else sum(event.kind == 'vertex' for event in events),
        'Edge conflicts': None if events is None else sum(event.kind == 'edge' for event in events),
    }


def summaries(rows: Sequence[FleetResult]) -> tuple[tuple[tuple[str, str, str], ...], str]:
    """Compute all tied winners and compare congestion-aware with conventional orders."""
    measured = [result_row(row) for row in sorted(rows, key=lambda row: str(row.strategy))]
    successful = [row for row in measured if row['Planning success']]
    metrics = (
        ('Fastest successful', 'Runtime (ms)', 'ms', ',.3f'),
        ('Lowest valid sum of costs', 'Sum of costs', 'cost units', ',.0f'),
        ('Lowest valid makespan', 'Makespan', 'ticks', ',.0f'),
        ('Lowest traced peak', 'Peak Python (KiB)', 'KiB', ',.1f'),
    )
    highlights = []
    for label, field, unit, number_format in metrics:
        choices = measured if field == 'Peak Python (KiB)' else successful
        values = [row[field] for row in choices if row[field] is not None]
        if values:
            best = min(values)
            winners = ', '.join(row['Planner'] if row['Planning success'] else f"{row['Planner']} ({row['Outcome']})"
                                for row in choices if row[field] == best)
            highlights.append((label, f'{best:{number_format}} {unit}', winners))
        else:
            highlights.append((label, '—', 'No eligible measurement'))

    congestion = next((row for row in rows if row.strategy == Strategy.CONGESTION), None)
    conventional = [row for row in rows if row.strategy in (Strategy.FIXED, Strategy.SHORTEST, Strategy.LONGEST)]
    if congestion is None or not conventional:
        return tuple(highlights), ''
    conventional_valid = [row for row in conventional if row.valid]
    if congestion.valid and conventional_valid:
        congestion_cost = result_row(congestion)['Sum of costs']
        best_cost = min(result_row(row)['Sum of costs'] for row in conventional_valid)
        difference = congestion_cost - best_cost
        if difference == 0:
            note = f'Congestion-aware matched the best successful conventional priority at {best_cost:,} cost units.'
        else:
            direction = 'fewer' if difference < 0 else 'more'
            note = (f'Congestion-aware used {abs(difference):,} {direction} cost units than the best successful '
                    f'conventional priority ({congestion_cost:,} vs. {best_cost:,}).')
    else:
        outcomes = ', '.join(f'{row.strategy} ({row.outcome})' for row in conventional)
        note = f'Congestion-aware finished with {congestion.outcome}. The conventional priority outcomes were {outcomes}.'
    return tuple(highlights), note
