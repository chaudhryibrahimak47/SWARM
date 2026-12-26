"""Measure and compare unit-cost searches on one identical assignment."""

import argparse
import csv
import sys
import tracemalloc
from dataclasses import dataclass
from statistics import median
from time import perf_counter_ns

from algorithms.astar import astar
from algorithms.bfs import bfs
from algorithms.dijkstra import dijkstra
from algorithms.search_result import SearchResult
from core.robot import Robot
from core.scenario import read_scenario
from core.validator import validate_single_agent_path
from core.warehouse import Warehouse, read_map
from dataset.catalog import SCENARIO_FAMILIES, WAREHOUSE_NAMES, map_path, scenario_path
from experiments.measurement import MEASUREMENT_LOCK

SINGLE_AGENT_SOLVERS = (("BFS", bfs), ("Dijkstra", dijkstra), ("A*", astar))
DEFAULT_TRIALS = 5


@dataclass(frozen=True, slots=True)
class Measurement:
    algorithm: str
    result: SearchResult
    median_runtime_ns: float
    peak_python_bytes: int

    @property
    def status(self) -> str:
        return "Solved" if self.result.path is not None else "Unreachable"


def compare_single_agent(
    warehouse: Warehouse, robot: Robot, *, trials: int = DEFAULT_TRIALS
) -> tuple[Measurement, ...]:
    """Collect untraced runtime trials and one separate allocation run per solver."""
    if trials < 1:
        raise ValueError("At least one runtime trial is required")

    # Tracemalloc is process-wide. Serialize SWARM comparisons to keep their trials separate.
    with MEASUREMENT_LOCK:
        if tracemalloc.is_tracing():
            raise RuntimeError("Run the comparison without an existing tracemalloc session")

        args = warehouse, robot.start, robot.goal
        results: list[SearchResult] = []
        for _, solve in SINGLE_AGENT_SOLVERS:
            result = solve(*args)
            if result.path is not None:
                validate_single_agent_path(*args, result.path)
                if result.cost != len(result.path) - 1:
                    raise RuntimeError("A solver returned a cost inconsistent with its path")
            elif result.cost is not None:
                raise RuntimeError("An exhausted solver returned a path cost")
            results.append(result)
        if len({result.cost for result in results}) != 1:
            raise RuntimeError("Solvers gave different unit-cost answers on the same assignment")

        timings: list[list[int]] = [[] for _ in SINGLE_AGENT_SOLVERS]
        for trial in range(trials):
            for offset in range(len(SINGLE_AGENT_SOLVERS)):
                index = (trial + offset) % len(SINGLE_AGENT_SOLVERS)
                _, solve = SINGLE_AGENT_SOLVERS[index]
                started = perf_counter_ns()
                timed_result = solve(*args)
                elapsed = perf_counter_ns() - started
                del timed_result
                timings[index].append(elapsed)

        measurements = []
        for (name, solve), result, samples in zip(SINGLE_AGENT_SOLVERS, results, timings, strict=True):
            tracemalloc.start()
            try:
                traced_result = solve(*args)
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            del traced_result
            measurements.append(Measurement(name, result, median(samples), peak))
    return tuple(measurements)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warehouse", choices=WAREHOUSE_NAMES, default=WAREHOUSE_NAMES[0])
    parser.add_argument("--family", choices=SCENARIO_FAMILIES, default=SCENARIO_FAMILIES[0])
    parser.add_argument("--scenario", type=int, default=1)
    parser.add_argument("--assignment", type=int, default=1, help="One-based scenario row")
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    options = parser.parse_args()
    try:
        warehouse = read_map(map_path(options.warehouse))
        scene_file = scenario_path(options.warehouse, options.family, options.scenario)
        entries = read_scenario(scene_file, warehouse).entries
        if not 1 <= options.assignment <= len(entries):
            raise ValueError(f"Assignment must be between 1 and {len(entries)}")
        robot = entries[options.assignment - 1].robot
        measurements = compare_single_agent(warehouse, robot, trials=options.trials)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow((
        "warehouse", "family", "scenario", "assignment", "start_x", "start_y", "goal_x", "goal_y",
        "trials", "algorithm", "status", "path_moves", "nodes_expanded", "median_runtime_ms",
        "peak_python_bytes",
    ))
    for row in measurements:
        writer.writerow((
            warehouse.name, options.family, options.scenario, robot.id, *robot.start, *robot.goal,
            options.trials, row.algorithm, row.status, row.result.cost, row.result.nodes_expanded,
            f"{row.median_runtime_ns / 1_000_000:.6f}", row.peak_python_bytes,
        ))


if __name__ == "__main__":
    main()
