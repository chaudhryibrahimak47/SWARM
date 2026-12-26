import pytest

from algorithms.space_time_astar import Constraint, space_time_astar
from core.conflict_detection import conflicts
from core.planning import SearchLimits, Status
from core.reservation_table import ReservationTable
from core.robot import Robot
from core.simulator import cell_visits, frame_at
from core.validator import validate_plan
from core.warehouse import parse_map
from experiments.metrics import motion_metrics


def grid(*rows):
    return parse_map(f'type octile\nheight {len(rows)}\nwidth {len(rows[0])}\nmap\n' + '\n'.join(rows), name='test')


def test_wait_to_cross_intersection():
    warehouse = grid('T.T', '...', 'T.T')
    robots = Robot(1, (1, 0), (1, 2)), Robot(2, (0, 1), (2, 1))
    leader = ((1, 0), (1, 1), (1, 2))
    table = ReservationTable()
    table.reserve(leader)
    result = space_time_astar(warehouse, robots[1], SearchLimits(5), reservations=table)
    assert result.path == ((0, 1), (0, 1), (1, 1), (2, 1))
    paths = {1: leader, 2: result.path}
    assert not validate_plan(warehouse, robots, paths)
    assert frame_at(paths, 1)[1].state == 'Waiting'
    assert frame_at(paths, 3)[0].state == 'At goal'
    assert cell_visits(paths, 9)[(1, 2)] == 1
    metrics = motion_metrics(paths)
    assert (metrics.distance, metrics.sum_of_costs, metrics.makespan, metrics.waiting) == (4, 5, 3, 1)


def test_detect_edge_and_every_vertex_pair_including_parked_goals():
    swap = {1: ((0, 0), (1, 0)), 2: ((1, 0), (0, 0))}
    (conflict,) = tuple(conflicts(swap))
    assert (conflict.kind, conflict.tick, conflict.previous, conflict.cell) == ('edge', 1, (1, 0), (0, 0))
    paths = {1: ((1, 0),), 2: ((0, 0), (1, 0)), 3: ((2, 0), (1, 0))}
    assert len(tuple(conflicts(paths))) == 3


def test_reservations_reject_swaps_and_permanent_goal_cells():
    table = ReservationTable()
    table.reserve(((0, 0), (1, 0)))
    assert table.swap((1, 0), (0, 0), 1)
    assert table.occupied((1, 0), 100)
    result = space_time_astar(grid('..'), Robot(2, (1, 0), (0, 0)), SearchLimits(5), reservations=table)
    assert result.path is None


def test_future_vertex_constraint_delays_first_arrival():
    robot = Robot(1, (0, 0), (1, 0))
    result = space_time_astar(grid('..'), robot, SearchLimits(5), constraints=frozenset({Constraint(robot.goal, 2)}))
    assert result.path == ((0, 0), (0, 0), (0, 0), (1, 0))


def test_stationary_robot_cannot_leave_goal_to_avoid_future_occupancy():
    robot = Robot(1, (0, 0), (0, 0))
    result = space_time_astar(grid('..'), robot, SearchLimits(5), constraints=frozenset({Constraint(robot.goal, 2)}))
    assert result.status == Status.INFEASIBLE
    with pytest.raises(ValueError, match='leaves the goal'):
        validate_plan(grid('..'), (robot,), {1: ((0, 0), (1, 0), (0, 0))})


def test_horizon_and_timeout_have_distinct_statuses():
    warehouse = grid('....')
    robot = Robot(1, (0, 0), (3, 0))
    assert space_time_astar(warehouse, robot, SearchLimits(2)).status == Status.HORIZON
    assert space_time_astar(warehouse, robot, SearchLimits(3)).status == Status.SOLVED
    assert space_time_astar(warehouse, robot, SearchLimits(3, 0)).status == Status.TIMEOUT
