"""Sequential reservation planning and the independent-route demonstration."""

from collections.abc import Sequence
from enum import StrEnum

from algorithms.astar import astar
from algorithms.congestion_aware import Weights, congestion_scores
from algorithms.space_time_astar import space_time_astar
from core.conflict_detection import Path
from core.planning import Deadline, Plan, SearchLimits, Status, check_problem
from core.reservation_table import ReservationTable
from core.robot import Robot
from core.validator import validate_plan
from core.warehouse import Warehouse


class Strategy(StrEnum):
    FIXED = 'Fixed order'
    SHORTEST = 'Shortest first'
    LONGEST = 'Longest first'
    CONGESTION = 'Congestion-aware'
    INDEPENDENT = 'Independent A*'
    CBS = 'Conflict-Based Search'


def prioritized_plan(
    warehouse: Warehouse, robots: Sequence[Robot], limits: SearchLimits,
    strategy: Strategy = Strategy.FIXED, weights: Weights = Weights(),
) -> Plan:
    """Use an immutable chosen order and reserve each complete route in turn."""
    check_problem(warehouse, robots)
    if strategy not in (Strategy.FIXED, Strategy.SHORTEST, Strategy.LONGEST, Strategy.CONGESTION, Strategy.INDEPENDENT):
        raise ValueError(f'Unsupported priority strategy {strategy}')
    deadline = Deadline(limits.timeout)
    expanded = 0
    order = tuple(robot.id for robot in robots)
    planned: dict[int, Path] = {}
    try:
        if strategy != Strategy.FIXED:
            preliminary: dict[int, Path] = {}
            for robot in robots:
                result = astar(warehouse, robot.start, robot.goal, check_deadline=deadline.check)
                expanded += result.nodes_expanded
                if result.path is None:
                    return Plan(Status.INFEASIBLE, {}, expanded, f'R{robot.id:02d} has no static route', order)
                preliminary[robot.id] = result.path
            if any(len(path) - 1 > limits.horizon for path in preliminary.values()):
                return Plan(Status.HORIZON, {}, expanded, 'A shortest static route exceeds the horizon', order)
            if strategy == Strategy.INDEPENDENT:
                collisions = validate_plan(warehouse, robots, preliminary)
                status = Status.UNCOORDINATED if collisions else Status.INDEPENDENT
                return Plan(status, preliminary, expanded, 'Each route was planned independently', order)
            if strategy == Strategy.CONGESTION:
                scores = congestion_scores(warehouse, preliminary, weights, deadline)
                robots = sorted(robots, key=lambda robot: (-scores[robot.id], -len(preliminary[robot.id])))
            else:
                robots = sorted(robots, key=lambda robot: len(preliminary[robot.id]), reverse=strategy == Strategy.LONGEST)
            order = tuple(robot.id for robot in robots)

        reservations = ReservationTable()
        for robot in robots:
            result = space_time_astar(warehouse, robot, limits, reservations=reservations, deadline=deadline)
            expanded += result.expanded
            if result.path is None:
                status = result.status
                if status != Status.TIMEOUT:
                    status = Status.FAILED if status == Status.INFEASIBLE else status
                    if strategy == Strategy.FIXED:
                        static = astar(warehouse, robot.start, robot.goal, check_deadline=deadline.check)
                        expanded += static.nodes_expanded
                        if static.path is None:
                            return Plan(Status.INFEASIBLE, {}, expanded, f'R{robot.id:02d} has no static route', order)
                return Plan(status, {}, expanded, f'Planning stopped at R{robot.id:02d}', order)
            planned[robot.id] = result.path
            reservations.reserve(result.path)
        if validate_plan(warehouse, robots, planned):
            raise RuntimeError('Reservation planner produced a conflicting plan')
        return Plan(Status.SOLVED, planned, expanded, order=order)
    except TimeoutError:
        return Plan(Status.TIMEOUT, {}, expanded, 'The shared planning clock expired', order)
