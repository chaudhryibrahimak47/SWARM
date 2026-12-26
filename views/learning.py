"""Algorithm reference and small step-throughs driven by the shipping solvers."""

from dataclasses import dataclass
from pathlib import Path
import re

import streamlit as st

from algorithms.dispatch import plan_fleet
from algorithms.prioritized_planning import Strategy
from core.conflict_detection import conflicts
from core.planning import SearchLimits, Status
from core.robot import Robot
from core.scenario import ScenarioEntry
from core.validator import validate_plan
from dataset.generated import synthetic_floor
from experiments.single_agent import SINGLE_AGENT_SOLVERS
from views.algorithm_registry import ALGORITHMS
from views.ui import page_header
from visualizations.fleet import fleet_figure
from visualizations.warehouse import PLOT_CONFIG, warehouse_figure

_DOCS = Path(__file__).resolve().parents[1] / 'docs'
_HEAP = 'O(V + E log(2 + E)) time · O(V + E) space'
_TIMED = 'O(S log(2 + S) + H(E + V)) time · O(S) search space'
_PRIORITY = 'Up to K timed searches · O(K(H+1)) reservations'


@dataclass(frozen=True, slots=True)
class StudyNote:
    section: str
    complexity: str
    advantage: str
    limit: str


_NOTES = {
    'BFS': StudyNote('Breadth-first search', 'O(V + E) time · O(V) space',
                     'A queue gives a simple shortest-path baseline for equal costs.',
                     'Search expands without geometric guidance.'),
    'Dijkstra': StudyNote("Dijkstra's algorithm", _HEAP, 'Supports nonnegative edge costs.',
                          'The heap adds overhead on the unit-cost benchmark.'),
    'A*': StudyNote('A* search', _HEAP, 'Manhattan distance can reduce accepted states.',
                    'Obstacles and equal priorities can weaken guidance.'),
    'Space-Time A*': StudyNote('Space-Time A*', _TIMED, 'Represents waits, reserved destinations and reverse-edge restrictions.',
                               'The horizon bounds reachable states and adds time to the search space.'),
    'Fixed order': StudyNote('Prioritized planning', _PRIORITY, 'Starts from the original input order with no ranking pass.',
                             'An early goal or route can block a feasible fleet schedule.'),
    'Shortest first': StudyNote('Prioritized planning', _PRIORITY + ' + static A* searches and O(K log K) sorting',
                               'Places short assignments first using static path lengths.',
                               'A short route can occupy a critical crossing.'),
    'Longest first': StudyNote('Prioritized planning', _PRIORITY + ' + static A* searches and O(K log K) sorting',
                               'Plans longer assignments before the others.',
                               'Long paths can constrain many subsequent routes.'),
    'Congestion-aware': StudyNote('Congestion-aware priority',
                                  _PRIORITY + ' + static A* searches; ranking takes O(L + K log K) time and O(L + K) space',
                                  'Makes overlap, bottlenecks and predicted conflicts explicit.',
                                  'Prediction uses preliminary paths and omits parked occupancy. Final reservations still enforce parking.'),
    'Independent A*': StudyNote('A* search', 'K static A* searches plus synchronized conflict scanning',
                               'Shows how individually optimal paths interact.',
                               'Independent planning does not avoid fleet conflicts.'),
    'Conflict-Based Search': StudyNote('Conflict-Based Search',
                                      'At most two timed replans per expanded tree node · exponential worst-case search and storage',
                                      'Replans only the affected robot in each child and can certify a bounded optimum.',
                                      'Branching can reach the deadline or consume the configured horizon.'),
}


def _pseudocode(name: str, section: str) -> str:
    if name == 'Independent A*':
        return 'run a static A* search for each robot\nretain full paths when available\ncheck synchronized vertex and opposing-edge conflicts'
    file = 'single-agent-search.md' if name in dict(SINGLE_AGENT_SOLVERS) else 'multi-agent-search.md'
    source = (_DOCS / file).read_text(encoding='utf-8')
    heading = f'## {section}\n'
    notes = source.split(heading, 1)[1].split('\n## ', 1)[0]
    return re.search(r'```text\s*\n(.*?)```', notes, re.DOTALL)[1].strip()


@st.cache_data(max_entries=3, show_spinner=False)
def _static_example(name: str):
    walls = {(3, y) for y in (0, 1, 2, 3, 5, 6)} | {(x, 2) for x in (5, 6, 7)}
    floor = synthetic_floor(10, 7, walls, 'learning-search')
    robot = Robot(1, (1, 3), (8, 3))
    return floor, robot, dict(SINGLE_AGENT_SOLVERS)[name](floor, robot.start, robot.goal)


@st.cache_data(max_entries=7, show_spinner=False)
def _fleet_example(name: str):
    floor = synthetic_floor(5, 2, {(0, 1), (1, 1), (3, 1), (4, 1)}, 'learning-passing-pocket')
    robots = (Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0)))
    strategy = Strategy.FIXED if name == 'Space-Time A*' else Strategy(name)
    if name == 'Space-Time A*':
        # Reserve the crossing robot first so the second search can demonstrate legal waiting.
        robots = tuple(reversed(robots))
    plan = plan_fleet(floor, robots, SearchLimits(12, 2), strategy)
    if plan.status == Status.SOLVED and validate_plan(floor, robots, plan.paths):
        raise RuntimeError('The teaching plan failed independent validation.')
    return floor, robots, plan


def _change_step(key: str, value: int) -> None:
    st.session_state[key] = value


def _stepper(label: str, key: str, maximum: int) -> int:
    if not maximum:
        return 0
    current = min(st.session_state.get(key, 0), maximum)
    tick = st.slider(label, 0, maximum, key=key, persist_state='session')
    back, forward = st.columns(2)
    back.button('Previous', key=f'{key}_back', icon=':material/chevron_left:', width='stretch',
                disabled=current == 0, on_click=_change_step, args=(key, current - 1))
    forward.button('Next', key=f'{key}_next', icon=':material/chevron_right:', width='stretch',
                   disabled=current == maximum, on_click=_change_step, args=(key, current + 1))
    return tick


def _demonstrate(name: str) -> None:
    token = str(tuple(_NOTES).index(name))
    if name in dict(SINGLE_AGENT_SOLVERS):
        floor, robot, result = _static_example(name)
        st.caption('The tinted cells are the actual cells accepted by the search, in order. The route appears when the goal is accepted.')
        step = _stepper('Accepted cells', f'learn_step_{token}', result.nodes_expanded)
        path = result.path if step == result.nodes_expanded else ()
        figure = warehouse_figure(floor, (ScenarioEntry(robot, 0, 0.0),), path=path or (),
                                  explored=result.explored[:step], show_labels=True)
        if step:
            st.caption(f'Accepted cell {step} of {result.nodes_expanded} · {result.explored[step - 1]}')
    else:
        st.caption('A two-robot passing pocket shows the effect of waiting, parking and planner order.')
        floor, robots, plan = _fleet_example(name)
        marks = tuple(conflicts(plan.paths))
        st.caption(f'{plan.status} · {plan.detail}' if plan.detail else str(plan.status))
        if plan.order:
            st.caption('Planning order · ' + ' → '.join(f'R{robot_id:02d}' for robot_id in plan.order))
        end = max((len(path) - 1 for path in plan.paths.values()), default=0)
        tick = _stepper('Replay tick', f'learn_step_{token}', end)
        if active := [mark for mark in marks if mark.tick == tick]:
            st.warning(f'{len(active)} recorded conflict events at tick {tick}.')
        figure = fleet_figure(floor, robots, plan.paths, tick, show_paths=True, show_labels=True, collisions=marks)
    figure.update_layout(height=306, margin={'l': 20, 'r': 15, 't': 12, 'b': 38})
    st.plotly_chart(figure, theme=None, config=PLOT_CONFIG, key=f'learn_map_{token}', width='stretch')


def _select(name: str) -> None:
    st.session_state.learning_algorithm = name


def show_learning() -> None:
    page_header('About the algorithms', 'Explore search order, timed reservations and the conditions behind each guarantee.')
    scope = st.segmented_control('Algorithm family', ('Single-agent searches', 'Fleet planning'),
                                 default='Single-agent searches', required=True, key='learning_family')
    library = tuple(algorithm for algorithm in ALGORITHMS
                    if (algorithm.scope == 'Single agent') == (scope == 'Single-agent searches'))
    names = {item.name for item in library}
    current = st.session_state.get('learning_algorithm')
    if current not in names:
        current = library[0].name
        st.session_state.learning_algorithm = current
    for start in range(0, len(library), 3):
        batch = library[start:start + 3]
        for column, item in zip(st.columns(3)[:len(batch)], batch, strict=True):
            with column.container(border=True, key=f'surface_learning_{item.name}'):
                st.markdown(f'**{item.name}**')
                st.caption(item.paradigm)
                st.button('Selected' if current == item.name else f'Study {item.name}', key=f'learn_{item.name}',
                          type='primary' if current == item.name else 'secondary', disabled=current == item.name,
                          on_click=_select, args=(item.name,), width='stretch')
    item = next(item for item in library if item.name == current)
    note = _NOTES[current]
    with st.container(border=True, key='surface_learning_reader'):
        st.subheader(current, anchor=False)
        content, example = st.columns((1.08, 1))
        with content:
            st.caption(f'{item.scope} · {item.paradigm}')
            st.write(item.description)
            st.markdown('**Guarantee**')
            st.write(item.guarantee)
            st.markdown('**Strength and limitation**')
            st.write(f'{note.advantage} {note.limit}')
            with st.expander('Pseudocode and complexity'):
                st.code(_pseudocode(current, note.section), language='text')
                st.write(note.complexity)
                st.caption('V floor cells · E directed moves · K robots · H horizon · S = (H+1)V · L preliminary route cells')
        with example:
            st.markdown('#### Step through an example')
            _demonstrate(current)
