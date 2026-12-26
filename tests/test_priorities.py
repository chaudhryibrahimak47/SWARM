import pytest

from algorithms.congestion_aware import Weights, congestion_scores
from algorithms.prioritized_planning import Strategy, prioritized_plan
from core.planning import Deadline, SearchLimits, Status
from core.robot import Robot
from core.validator import validate_plan
from core.warehouse import parse_map


def _aisle():
    return parse_map('type octile\nheight 2\nwidth 5\nmap\n.....\nTT.TT\n', name='aisle')


def test_narrow_corridor_priority_can_lose_a_feasible_solution():
    warehouse = _aisle()
    robots = Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0))
    limits = SearchLimits(8)
    assert prioritized_plan(warehouse, robots, limits).status == Status.HORIZON
    result = prioritized_plan(warehouse, robots, limits, Strategy.LONGEST)
    assert result.status == Status.SOLVED
    assert result.order == (2, 1)
    assert not validate_plan(warehouse, robots, result.paths)
    assert result.paths[1] == ((2, 1), (2, 1), (2, 1), (2, 0))


def test_independent_routes_explicitly_report_conflicts():
    robots = Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0))
    result = prioritized_plan(_aisle(), robots, SearchLimits(8), Strategy.INDEPENDENT)
    assert result.status == Status.UNCOORDINATED
    assert validate_plan(_aisle(), robots, result.paths)


def test_congestion_weights_are_deterministic_and_change_ranking():
    warehouse = _aisle()
    paths = {1: ((2, 1), (2, 0)), 2: ((0, 0), (1, 0), (2, 0), (3, 0), (4, 0))}
    scores = congestion_scores(warehouse, paths, Weights(1, 0, 0, 0), Deadline(1))
    assert scores[2] > scores[1]
    scores = congestion_scores(warehouse, paths, Weights(0, 1, 0, 0), Deadline(1))
    assert scores[1] > scores[2]
    with pytest.raises(ValueError):
        Weights(overlap=-1)


def test_static_disconnect_is_infeasible_and_zero_budget_times_out():
    warehouse = parse_map('type octile\nheight 1\nwidth 3\nmap\n.T.\n', name='disconnected')
    robots = (Robot(1, (0, 0), (2, 0)),)
    assert prioritized_plan(warehouse, robots, SearchLimits(8)).status == Status.INFEASIBLE
    assert prioritized_plan(warehouse, robots, SearchLimits(8, 0)).status == Status.TIMEOUT
