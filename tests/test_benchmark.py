from collections import defaultdict

from algorithms.prioritized_planning import Strategy
from core.planning import SearchLimits
from experiments.benchmark import make_cases, run_cases


def test_seeded_controls_hold_robot_endpoints_fixed():
    grouped = defaultdict(list)
    for case in make_cases('quick', (17,)):
        grouped[case.workload].append(case)
    for workload in ('congestion', 'obstacle-density'):
        cases = grouped[workload]
        assert all(case.robots == cases[0].robots for case in cases)
        assert all(case.warehouse.is_traversable(robot.start) and case.warehouse.is_traversable(robot.goal)
                   for case in cases for robot in case.robots)
    assert len({case.warehouse.grid.sum() for case in grouped['congestion']}) == 1
    assert len({case.warehouse.grid.sum() for case in grouped['obstacle-density']}) == 3


def test_paired_trials_and_timeout_rows():
    case = next(make_cases('quick', (17,)))
    planners = (Strategy.FIXED, Strategy.CONGESTION)
    rows = list(run_cases((case,), planners, SearchLimits(650, 1), trials=2))
    assert len(rows) == 4
    assert {row['case_id'] for row in rows} == {case.id}
    assert {row['sum_of_costs'] for row in rows} == {rows[0]['sum_of_costs']}
    assert all(row['solved'] and row['peak_python_bytes'] > 0 for row in rows)
    failures = list(run_cases((case,), planners, SearchLimits(650, 0)))
    assert all(row['timed_out'] and row['sum_of_costs'] is None and row['peak_python_bytes'] is None for row in failures)
