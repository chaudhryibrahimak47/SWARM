from heapq import heappop, heappush
from itertools import permutations, product

from algorithms.cbs import cbs
from core.planning import SearchLimits, Status
from core.robot import Robot
from core.validator import validate_plan
from dataset.generated import synthetic_floor


def _joint_optimum(warehouse, robots, horizon):
    """Exhaustive joint-state cost oracle independent of CBS and reservations."""
    starts, goals = (tuple(getattr(robot, field) for robot in robots) for field in ('start', 'goal'))
    queue = [(0, 0, starts)]
    best = {(0, starts): 0}
    while queue:
        cost, tick, positions = heappop(queue)
        if cost != best[tick, positions]:
            continue
        if positions == goals:
            return cost
        if tick == horizon:
            continue
        options = []
        for (x, y), goal in zip(positions, goals, strict=True):
            options.append(((x, y),) if (x, y) == goal else tuple(
                (x + dx, y + dy) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
                if warehouse.is_traversable((x + dx, y + dy))
            ))
        charge = sum(a != b for a, b in zip(positions, goals))
        for targets in product(*options):
            if len(set(targets)) != len(robots):
                continue
            if any(targets[i] == positions[j] and targets[j] == positions[i]
                   for i in range(len(robots)) for j in range(i)):
                continue
            state = (tick + 1, targets)
            if cost + charge < best.get(state, float('inf')):
                best[state] = cost + charge
                heappush(queue, (cost + charge, *state))
    return None


def test_cbs_matches_joint_optimum_on_all_ordered_square_assignments():
    warehouse = synthetic_floor(2, 2, set(), 'square')
    pairs = tuple(permutations(product(range(2), repeat=2), 2))
    for starts, goals in product(pairs, repeat=2):
        robots = tuple(Robot(i, start, goal) for i, (start, goal) in enumerate(zip(starts, goals)))
        expected = _joint_optimum(warehouse, robots, 4)
        actual = cbs(warehouse, robots, SearchLimits(4, 1))
        if expected is None:
            assert actual.status in (Status.HORIZON, Status.INFEASIBLE)
        else:
            assert actual.status == Status.SOLVED, (robots, actual)
            assert sum(len(path) - 1 for path in actual.paths.values()) == expected
            assert not validate_plan(warehouse, robots, actual.paths)


def test_cbs_congested_gate_and_limits():
    warehouse = synthetic_floor(5, 2, {(x, 1) for x in (0, 1, 3, 4)}, 'gate')
    robots = Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0))
    actual = cbs(warehouse, robots, SearchLimits(8, 1))
    assert actual.status == Status.SOLVED and actual.high_level_nodes > 1
    assert sum(len(path) - 1 for path in actual.paths.values()) == _joint_optimum(warehouse, robots, 8) == 7
    assert cbs(warehouse, robots, SearchLimits(3, 1)).status == Status.HORIZON
    assert cbs(warehouse, robots, SearchLimits(8, 0)).status == Status.TIMEOUT
