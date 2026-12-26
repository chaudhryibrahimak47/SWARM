"""Bounded, sum-of-costs Conflict-Based Search."""

from collections.abc import Sequence
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

from algorithms.astar import astar
from algorithms.space_time_astar import Constraint, space_time_astar
from core.conflict_detection import Conflict, Path, conflicts
from core.planning import Deadline, Plan, SearchLimits, Status, check_problem
from core.robot import Robot
from core.validator import validate_plan
from core.warehouse import Warehouse

type Rule = tuple[int, Constraint]


@dataclass(frozen=True, slots=True)
class _Node:
    constraints: frozenset[Rule]
    paths: dict[int, Path]
    cost: int


def _split(conflict: Conflict) -> tuple[Rule, Rule]:
    if conflict.previous is None:
        restriction = Constraint(conflict.cell, conflict.tick)
        return (conflict.first, restriction), (conflict.second, restriction)
    a = Constraint(conflict.cell, conflict.tick, conflict.previous)
    b = Constraint(conflict.previous, conflict.tick, conflict.cell)
    return (conflict.first, a), (conflict.second, b)


def cbs(warehouse: Warehouse, robots: Sequence[Robot], limits: SearchLimits) -> Plan:
    """Return an optimal solution within the horizon when best-first search succeeds."""
    check_problem(warehouse, robots)
    by_id = {robot.id: robot for robot in robots}
    deadline = Deadline(limits.timeout)
    expanded = high_level = 0
    try:
        paths: dict[int, Path] = {}
        for robot in robots:
            result = space_time_astar(warehouse, robot, limits, deadline=deadline)
            expanded += result.expanded
            if result.path is None:
                status = result.status
                if status == Status.HORIZON:
                    static = astar(warehouse, robot.start, robot.goal, check_deadline=deadline.check)
                    expanded += static.nodes_expanded
                    if static.path is None:
                        status = Status.INFEASIBLE
                return Plan(status, {}, expanded, f'No root route for R{robot.id:02d}')
            paths[robot.id] = result.path

        root = _Node(frozenset(), paths, sum(len(path) - 1 for path in paths.values()))
        serial = count()
        queue = [(root.cost, next(serial), root)]
        seen = {root.constraints}
        horizon_cut = False
        while queue:
            deadline.check()
            _, _, node = heappop(queue)
            high_level += 1
            conflict = next(conflicts(node.paths), None)
            deadline.check()
            if conflict is None:
                if validate_plan(warehouse, robots, node.paths):
                    raise RuntimeError('CBS produced a conflicting plan')
                return Plan(Status.SOLVED, node.paths, expanded, high_level_nodes=high_level)

            for robot_id, restriction in _split(conflict):
                rules = node.constraints | {(robot_id, restriction)}
                if rules in seen:
                    continue
                seen.add(rules)
                own = frozenset(rule for owner, rule in rules if owner == robot_id)
                result = space_time_astar(warehouse, by_id[robot_id], limits, constraints=own, deadline=deadline)
                expanded += result.expanded
                if result.status == Status.TIMEOUT:
                    raise TimeoutError
                if result.path is None:
                    horizon_cut |= result.status == Status.HORIZON
                    continue
                child_paths = node.paths.copy()
                child_paths[robot_id] = result.path
                cost = node.cost + len(result.path) - len(node.paths[robot_id])
                child = _Node(rules, child_paths, cost)
                heappush(queue, (cost, next(serial), child))
        return Plan(Status.HORIZON if horizon_cut else Status.INFEASIBLE, {}, expanded,
                    'No conflict-tree branch yielded a solution', high_level_nodes=high_level)
    except TimeoutError:
        return Plan(Status.TIMEOUT, {}, expanded, 'The shared CBS planning clock expired', high_level_nodes=high_level)
