"""Descriptions indexed by the searches and strategies SWARM can execute."""

from dataclasses import dataclass

from algorithms.prioritized_planning import Strategy
from experiments.single_agent import SINGLE_AGENT_SOLVERS


@dataclass(frozen=True, slots=True)
class Algorithm:
    name: str
    paradigm: str
    scope: str
    description: str
    guarantee: str


_SINGLE = {
    'BFS': ('Uninformed search', 'Expands cells in increasing distance using a FIFO queue.',
            'Complete and optimal on the finite unit-cost grid.'),
    'Dijkstra': ('Greedy best-first search', 'Expands cells by accumulated cost with a min-heap.',
                 'Complete and optimal on finite graphs with nonnegative costs under the documented numeric model.'),
    'A*': ('Heuristic search', 'Uses Manhattan distance to focus expansion toward the goal.',
           'Complete and optimal on the finite cardinal unit-cost grid.'),
}
_FLEET = {
    Strategy.FIXED: ('Prioritized planning', 'Reserves robot trajectories in input order.',
                     'A returned fleet plan is validated. The priority choice is incomplete and may be suboptimal.'),
    Strategy.SHORTEST: ('Prioritized planning', 'Reserves robots with shorter static paths first.',
                        'A returned fleet plan is validated. The priority choice is incomplete and may be suboptimal.'),
    Strategy.LONGEST: ('Prioritized planning', 'Reserves robots with longer static paths first.',
                       'A returned fleet plan is validated. The priority choice is incomplete and may be suboptimal.'),
    Strategy.CONGESTION: ('Heuristic priority ordering', 'Ranks preliminary routes by distance, overlap, bottlenecks and predicted conflicts.',
                          'A returned fleet plan is validated. Performance and feasibility depend on the instance and weights.'),
    Strategy.INDEPENDENT: ('Uncoordinated baseline', 'Runs A* for each robot separately and records interactions during replay.',
                           'Each static route is shortest for its robot. Coordination is outside this strategy.'),
    Strategy.CBS: ('Constraint-tree search', 'Branches on conflicts and replans one robot per child.',
                   'A solution found within the configured limits minimizes sum of costs within the horizon.'),
}


def _entry(name: str, scope: str, details: tuple[str, str, str]) -> Algorithm:
    paradigm, description, guarantee = details
    return Algorithm(name, paradigm, scope, description, guarantee)


ALGORITHMS = (
    *(_entry(name, 'Single agent', _SINGLE[name]) for name, _ in SINGLE_AGENT_SOLVERS),
    _entry('Space-Time A*', 'Multi-agent low level',
           ('Time-expanded heuristic search', 'Plans moves and waits under timed reservations.',
            'An accepted route is earliest within the horizon under the supplied restrictions.')),
    *(_entry(strategy.value, 'Multi-agent', _FLEET[strategy]) for strategy in Strategy),
)
