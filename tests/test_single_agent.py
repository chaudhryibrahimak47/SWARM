"""Check optimality, failure handling, and measurement on small warehouse graphs."""

from itertools import pairwise, product
from math import inf

import pytest

from algorithms.astar import astar
from algorithms.bfs import bfs
from algorithms.dijkstra import dijkstra
from core.robot import Robot
from core.validator import validate_single_agent_path
from core.warehouse import parse_map
from experiments.single_agent import compare_single_agent


SOLVERS = (bfs, dijkstra, astar)


def _map(*rows: str):
    text = f"type octile\nheight {len(rows)}\nwidth {len(rows[0])}\nmap\n" + "\n".join(rows)
    return parse_map(text, name="case")


@pytest.mark.parametrize("solve", SOLVERS)
def test_straight_path_and_zero_move_task(solve) -> None:
    warehouse = _map("....")
    route = solve(warehouse, (0, 0), (3, 0))
    assert route.path == ((0, 0), (1, 0), (2, 0), (3, 0))
    assert route.cost == 3
    assert route.nodes_expanded == 4

    stationary = solve(warehouse, (1, 0), (1, 0))
    assert stationary.path == stationary.explored == ((1, 0),)
    assert stationary.cost == 0


@pytest.mark.parametrize("solve", SOLVERS)
def test_shortest_detour_and_unreachable_goal(solve) -> None:
    detour = _map(".T.", ".T.", "...")
    route = solve(detour, (0, 0), (2, 0))
    assert route.path is not None
    validate_single_agent_path(detour, (0, 0), (2, 0), route.path)
    assert route.cost == 6

    disconnected = _map(".T.", ".T.")
    exhausted = solve(disconnected, (0, 0), (2, 0))
    assert exhausted.path is None
    assert exhausted.cost is None
    assert set(exhausted.explored) == {(0, 0), (0, 1)}


@pytest.mark.parametrize("solve", SOLVERS)
@pytest.mark.parametrize("start,goal", [((-1, 0), (0, 0)), ((0, 0), (1, 0))])
def test_invalid_endpoints_are_rejected(solve, start, goal) -> None:
    with pytest.raises(ValueError, match="traversable cell"):
        solve(_map(".T"), start, goal)


def test_dijkstra_accounts_for_directional_zero_and_fractional_costs() -> None:
    warehouse = _map("...", "...")
    weights = {
        ((0, 0), (1, 0)): 9,
        ((0, 0), (0, 1)): 0,
        ((0, 1), (1, 1)): 0.25,
    }
    result = dijkstra(warehouse, (0, 0), (2, 0), edge_costs=weights)
    assert result.path is not None
    validate_single_agent_path(warehouse, (0, 0), (2, 0), result.path)
    assert result.cost == sum(weights.get(edge, 1) for edge in pairwise(result.path)) == 2.25
    reverse = dijkstra(warehouse, (2, 0), (0, 0), edge_costs={((0, 0), (1, 0)): 9})
    assert reverse.cost == 2


def test_dijkstra_discards_superseded_queue_entries() -> None:
    warehouse = _map("...", "...")
    result = dijkstra(warehouse, (0, 0), (2, 0), edge_costs={
        ((0, 0), (1, 0)): 8, ((1, 0), (2, 0)): 20, ((2, 1), (2, 0)): 20,
    })
    assert result.cost == 23
    assert result.explored.count((1, 0)) == 1


@pytest.mark.parametrize("cost", [-1, -0.5, float("nan"), inf])
def test_dijkstra_rejects_invalid_costs_before_an_early_goal(cost) -> None:
    warehouse = _map("....")
    with pytest.raises(ValueError, match="finite nonnegative"):
        dijkstra(warehouse, (0, 0), (0, 0), edge_costs={((2, 0), (3, 0)): cost})


def test_dijkstra_rejects_override_for_an_illegal_edge() -> None:
    with pytest.raises(ValueError, match="Invalid edge"):
        dijkstra(_map("..", ".."), (0, 0), (1, 1), edge_costs={((0, 0), (1, 1)): 0})


def test_dijkstra_skips_overflowing_routes_and_reports_a_numeric_limit() -> None:
    warehouse = _map("...")
    start, goal = (0, 0), (2, 0)
    weights = {(start, (1, 0)): 1e308, ((1, 0), start): 1e308}
    assert dijkstra(warehouse, start, goal, edge_costs=weights).cost == 1e308
    weights[((1, 0), goal)] = 1e308
    with pytest.raises(OverflowError, match="unrepresentable path cost"):
        dijkstra(warehouse, start, goal, edge_costs=weights)


def test_all_two_by_three_grids_against_floyd_warshall() -> None:
    for symbols in product(".T", repeat=6):
        warehouse = _map("".join(symbols[:3]), "".join(symbols[3:]))
        floors = [(i % 3, i // 3) for i, symbol in enumerate(symbols) if symbol == "."]
        count = len(floors)
        distances = [[inf] * count for _ in floors]
        for i, (x, y) in enumerate(floors):
            distances[i][i] = 0
            for j, (xx, yy) in enumerate(floors):
                if abs(x - xx) + abs(y - yy) == 1:
                    distances[i][j] = 1
        for k, i, j in product(range(count), repeat=3):
            distances[i][j] = min(distances[i][j], distances[i][k] + distances[k][j])

        for i, start in enumerate(floors):
            for j, goal in enumerate(floors):
                expected = distances[i][j] if distances[i][j] != inf else None
                for solve in SOLVERS:
                    result = solve(warehouse, start, goal)
                    assert result.cost == expected, (solve.__name__, symbols, start, goal)
                    if expected is None:
                        assert result.path is None
                    else:
                        assert result.path is not None and len(result.path) == expected + 1
                        validate_single_agent_path(warehouse, start, goal, result.path)


@pytest.mark.parametrize("path", [
    [], [(0, 0)], [(0, 0), (1, 1), (2, 0)], [(0, 0), (0, 0), (2, 0)],
    [(0, 0), (1, 0), (2, 0)], [(0, 0), (-1, 0), (2, 0)],
    [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0), (2, 1), (2, 0)],
])
def test_validator_rejects_illegal_paths(path) -> None:
    with pytest.raises(ValueError):
        validate_single_agent_path(_map(".T.", "..."), (0, 0), (2, 0), path)


def test_comparison_reports_measured_success_and_unreachable() -> None:
    robot = Robot(1, (0, 0), (2, 0))
    rows = compare_single_agent(_map(".T.", "..."), robot, trials=3)
    assert [row.algorithm for row in rows] == ["BFS", "Dijkstra", "A*"]
    for row in rows:
        assert row.result.cost == 4
        assert row.status == "Solved"
        assert row.median_runtime_ns > 0
        assert row.peak_python_bytes > 0

    unreachable = compare_single_agent(_map(".T."), robot, trials=1)
    assert all(row.status == "Unreachable" and row.result.cost is None for row in unreachable)


def test_comparison_rejects_empty_timing_trials() -> None:
    with pytest.raises(ValueError, match="At least one"):
        compare_single_agent(_map("."), Robot(1, (0, 0), (0, 0)), trials=0)
