"""Space-time A* with waits, following moves, and absorbing goals."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import chain, count

from algorithms.astar import manhattan
from core.conflict_detection import Path
from core.planning import Deadline, SearchLimits, Status
from core.reservation_table import ReservationTable
from core.robot import Position, Robot
from core.warehouse import Warehouse

type State = tuple[Position, int]


@dataclass(frozen=True, slots=True)
class Constraint:
    target: Position
    tick: int
    source: Position | None = None


@dataclass(frozen=True, slots=True)
class TimedPath:
    status: Status
    path: Path | None
    expanded: int


def space_time_astar(
    warehouse: Warehouse, robot: Robot, limits: SearchLimits, *,
    reservations: ReservationTable | None = None, constraints: frozenset[Constraint] = frozenset(),
    deadline: Deadline | None = None,
) -> TimedPath:
    """Find the earliest safe arrival within the horizon under the given restrictions."""
    deadline = deadline if deadline is not None else Deadline(limits.timeout)
    table = reservations if reservations is not None else ReservationTable()
    start, goal = robot.start, robot.goal
    if not warehouse.is_traversable(start) or not warehouse.is_traversable(goal):
        raise ValueError('Both endpoints must be traversable')
    last_goal_block = max((c.tick for c in constraints if c.target == goal and c.source in (None, goal)), default=-1)
    expanded = 0
    try:
        deadline.check()
        if table.occupied(start, 0) or Constraint(start, 0) in constraints:
            return TimedPath(Status.INFEASIBLE, None, 0)
        order = count()
        initial = (start, 0)
        parents: dict[State, State | None] = {initial: None}
        frontier = [(manhattan(start, goal), 0, next(order), start)]
        cutoff = False
        while frontier:
            deadline.check()
            _, negative_tick, _, cell = heappop(frontier)
            tick = -negative_tick
            expanded += 1
            if cell == goal:
                if tick > last_goal_block and table.can_park(cell, tick):
                    path = []
                    state = (cell, tick)
                    while state is not None:
                        path.append(state[0])
                        state = parents[state]
                    return TimedPath(Status.SOLVED, tuple(reversed(path)), expanded)
                continue  # First arrival is absorbing, including at tick zero.

            arrival = tick + 1
            for target in chain(warehouse.neighbors(cell), (cell,)):
                state = (target, arrival)
                if state in parents or table.occupied(target, arrival) or table.swap(cell, target, arrival):
                    continue
                if constraints and (Constraint(target, arrival) in constraints or Constraint(target, arrival, cell) in constraints):
                    continue
                priority = arrival + manhattan(target, goal)
                if priority > limits.horizon:
                    cutoff = True
                    continue
                parents[state] = (cell, tick)
                heappush(frontier, (priority, -arrival, next(order), target))
        return TimedPath(Status.HORIZON if cutoff else Status.INFEASIBLE, None, expanded)
    except TimeoutError:
        return TimedPath(Status.TIMEOUT, None, expanded)
