"""Run seeded, paired fleet experiments and write one row per trial."""

import argparse
import csv
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from algorithms.prioritized_planning import Strategy
from core.planning import SearchLimits, Status
from core.robot import Robot
from core.scenario import read_scenario
from core.warehouse import Warehouse, read_map
from dataset.catalog import SCENARIO_FAMILIES, WAREHOUSE_NAMES, map_path, scenario_path
from dataset.generated import paired_robots, synthetic_floor
from experiments.measurement import measure_plan

PRIORITIES = (Strategy.FIXED, Strategy.SHORTEST, Strategy.LONGEST, Strategy.CONGESTION)
DEFAULT_SEEDS = (17, 42)
DEFAULT_POPULATIONS = (1, 5, 10, 20, 30, 50, 100)
DEFAULT_LIMITS = SearchLimits(650, 0.45)


@dataclass(frozen=True, slots=True)
class Case:
    workload: str
    warehouse: Warehouse
    robots: tuple[Robot, ...]
    seed: int
    family: str = 'custom'
    scenario: int | None = None
    condition: str = 'benchmark'

    @property
    def id(self) -> str:
        return f'{self.workload}/{self.warehouse.name}/{self.family}/{self.seed}/{len(self.robots)}'


def _density_cases(seed: int) -> Iterator[Case]:
    width, height = 14, 12
    candidates = [(x, y) for y in range(1, height, 2) for x in range(1, width, 2)]
    blocked_order = Random(seed).sample(candidates, len(candidates))
    safe = [(x, y) for y in range(height) for x in range(width) if (x, y) not in candidates]
    robots = paired_robots(safe, safe, 20, seed)
    for percent in (0, 10, 22):
        blocked = set(blocked_order[:round(width * height * percent / 100)])
        warehouse = synthetic_floor(width, height, blocked, f'density-{percent}')
        yield Case('obstacle-density', warehouse, robots, seed, condition=f'{percent}% target')


def _congestion_cases(seed: int) -> Iterator[Case]:
    width, height = 17, 11
    starts = [(x, y) for y in range(height) for x in range(5)]
    goals = [(x, y) for y in range(height) for x in range(12, width)]
    robots = paired_robots(starts, goals, 10, seed)
    scattered = [(x, y) for x in (6, 8, 10) for y in range(0, height, 2)]
    conditions = {
        'dispersed': set(Random(seed).sample(scattered, height - 1)),
        'single-gate': {(8, y) for y in range(height) if y != 5},
    }
    for name, blocked in conditions.items():
        yield Case('congestion', synthetic_floor(width, height, blocked, name), robots, seed, condition=name)


def _cbs_cases(seed: int) -> Iterator[Case]:
    starts = [(x, y) for x in range(2) for y in range(5)]
    goals = [(x, y) for x in range(5, 7) for y in range(5)]
    floor = synthetic_floor(7, 5, {(3, y) for y in (0, 1, 3, 4)}, 'small-gate')
    for size in (2, 3, 4):
        yield Case('cbs-small', floor, paired_robots(starts, goals, size, seed), seed, condition='single-gate')


def make_cases(suite: str, seeds: Sequence[int]) -> Iterator[Case]:
    if suite == 'cbs':
        for seed in seeds:
            yield from _cbs_cases(seed)
        return
    if suite not in ('quick', 'reference'):
        raise ValueError(f'Unknown suite {suite}')
    layouts = WAREHOUSE_NAMES if suite == 'reference' else (WAREHOUSE_NAMES[0], WAREHOUSE_NAMES[-1])
    for index, name in enumerate(layouts):
        warehouse = read_map(map_path(name))
        populations = (1, 5, 20) if suite == 'quick' else DEFAULT_POPULATIONS if index in (0, 3) else (5, 20)
        for family in SCENARIO_FAMILIES:
            for seed in seeds:
                number = Random(seed).randint(1, 25)
                scenario = read_scenario(scenario_path(name, family, number), warehouse)
                for population in populations:
                    yield Case('warehouse', warehouse, tuple(entry.robot for entry in scenario.select(population)),
                               seed, family, number)
    for seed in seeds:
        yield from _density_cases(seed)
        yield from _congestion_cases(seed)


def run_cases(
    cases: Iterable[Case], planners: Sequence[Strategy], limits: SearchLimits, *,
    trials: int = 1, profile: bool = True,
) -> Iterator[dict]:
    if trials < 1 or not planners:
        raise ValueError('Select at least one planner and one trial')
    for index, case in enumerate(cases):
        warehouse = case.warehouse
        density = 1 - float(warehouse.grid.sum()) / warehouse.grid.size
        for trial in range(1, trials + 1):
            shift = (index + trial - 1) % len(planners)
            for strategy in (*planners[shift:], *planners[:shift]):
                measured = measure_plan(warehouse, case.robots, limits, strategy, profile=profile)
                plan = measured.plan
                solved = plan.status == Status.SOLVED
                motion = asdict(measured.motion) if solved and measured.motion is not None else dict.fromkeys(
                    ('distance', 'sum_of_costs', 'makespan', 'waiting', 'vertex_conflicts', 'edge_conflicts')
                )
                if measured.motion is not None and not solved:
                    motion['vertex_conflicts'] = measured.motion.vertex_conflicts
                    motion['edge_conflicts'] = measured.motion.edge_conflicts
                yield {
                    'case_id': case.id, 'workload': case.workload, 'condition': case.condition,
                    'warehouse': warehouse.name, 'width': warehouse.width, 'height': warehouse.height,
                    'obstacle_density': round(density, 5), 'family': case.family, 'scenario': case.scenario,
                    'seed': case.seed, 'trial': trial, 'robots': len(case.robots), 'planner': str(strategy),
                    'status': str(plan.status), 'solved': int(solved), 'timed_out': int(plan.status == Status.TIMEOUT),
                    'horizon': limits.horizon, 'timeout_seconds': limits.timeout,
                    'runtime_ms': round(measured.runtime_ms, 6), 'peak_python_bytes': measured.peak_python_bytes,
                    'expanded': plan.expanded, 'high_level_nodes': plan.high_level_nodes, **motion,
                }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('quick', 'reference', 'cbs'), default='reference')
    parser.add_argument('--seeds', nargs='+', type=int, default=DEFAULT_SEEDS)
    parser.add_argument('--trials', type=int, default=1)
    parser.add_argument('--horizon', type=int, default=None)
    parser.add_argument('--timeout', type=float, default=DEFAULT_LIMITS.timeout)
    parser.add_argument('--skip-memory', action='store_true')
    parser.add_argument('--output', type=Path, default=Path('results/mapf_trials.csv'))
    options = parser.parse_args()
    bounds = SearchLimits(35, options.timeout) if options.suite == 'cbs' else replace(DEFAULT_LIMITS, timeout=options.timeout)
    if options.horizon is not None:
        bounds = replace(bounds, horizon=options.horizon)
    planners = (*PRIORITIES, Strategy.CBS) if options.suite == 'cbs' else PRIORITIES
    temporary = None
    try:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        with NamedTemporaryFile(mode='w', newline='', encoding='utf-8', dir=options.output.parent,
                                prefix=f'{options.output.stem}-', suffix='.tmp', delete=False) as destination:
            temporary = Path(destination.name)
            writer = None
            for row in run_cases(make_cases(options.suite, options.seeds), planners, bounds,
                                 trials=options.trials, profile=not options.skip_memory):
                if writer is None:
                    writer = csv.DictWriter(destination, fieldnames=row)
                    writer.writeheader()
                writer.writerow(row)
                count += 1
                if count % 40 == 0:
                    destination.flush()
                    print(f'{count} trials measured', file=sys.stderr, flush=True)
        if count == 0:
            raise ValueError('The suite produced no trials')
        temporary.replace(options.output)
    except (OSError, ValueError, RuntimeError) as error:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        parser.error(str(error))
    print(f'Wrote {count} trials to {options.output}')


if __name__ == '__main__':
    main()
