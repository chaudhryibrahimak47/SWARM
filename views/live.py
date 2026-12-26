"""Streamlit controls and live playback for coordinated warehouse routes."""

from collections.abc import Sequence
from time import perf_counter

import pandas as pd
import streamlit as st

from algorithms.congestion_aware import Weights
from algorithms.prioritized_planning import Strategy
from core.conflict_detection import conflicts
from core.planning import SearchLimits, Status
from core.robot import Robot
from core.scenario import Scenario
from core.simulator import frame_at
from core.warehouse import Warehouse, parse_map
from dataset.generated import random_robots
from experiments.measurement import MeasuredPlan, measure_plan
from views.ui import page_header, robot_details
from visualizations.fleet import fleet_figure
from visualizations.warehouse import PLOT_CONFIG

_EDITED_FLOOR = '............\n..TT..TT....\n..TT..TT....\n............\n....TT..TT..\n....TT..TT..\n............\n............'
LIVE_STRATEGIES = tuple(Strategy)


def planning_controls(prefix: str) -> tuple[SearchLimits, Weights]:
    with st.sidebar.expander('Planning settings'):
        horizon = st.number_input('Horizon (ticks)', 0, 2000, 330, key=f'{prefix}_horizon', persist_state='session')
        timeout = st.number_input('Timeout (seconds)', 0.1, 30.0, 2.0, step=0.1, key=f'{prefix}_timeout', persist_state='session')
        st.caption('Congestion-aware priority weights')
        left, right = st.columns(2)
        distance = left.number_input('Distance', 0.0, 20.0, 1.0, key=f'{prefix}_distance', persist_state='session')
        overlap = right.number_input('Overlap', 0.0, 20.0, 2.0, key=f'{prefix}_overlap', persist_state='session')
        bottleneck = left.number_input('Bottleneck', 0.0, 20.0, 1.0, key=f'{prefix}_bottleneck', persist_state='session')
        conflict = right.number_input('Conflict', 0.0, 20.0, 2.0, key=f'{prefix}_conflict', persist_state='session')
    return SearchLimits(horizon, timeout), Weights(distance, overlap, bottleneck, conflict)


def _performance(measured: MeasuredPlan, total: int) -> None:
    motion = measured.motion
    st.caption(measured.plan.detail or f'{total} assignments planned and validated')
    items = (
        ('Planning time', f'{measured.runtime_ms:,.2f} ms'),
        ('Robots', str(total)), ('Nodes expanded', f'{measured.plan.expanded:,}'),
        ('Peak Python allocation', '—' if measured.peak_python_bytes is None else f'{measured.peak_python_bytes / 1024:,.0f} KiB'),
        ('Travel distance', '—' if motion is None else f'{motion.distance:,}'),
        ('Sum of costs', '—' if motion is None else f'{motion.sum_of_costs:,}'),
        ('Makespan', '—' if motion is None else str(motion.makespan)),
        ('Waiting time', '—' if motion is None else f'{motion.waiting:,}'),
        ('Route conflicts', '—' if motion is None else f'{motion.vertex_conflicts + motion.edge_conflicts:,}'),
    )
    for offset in range(0, len(items), 3):
        for column, (label, value) in zip(st.columns(3), items[offset:offset + 3], strict=True):
            column.metric(label, value, border=True)


def _playback(warehouse: Warehouse, robots: Sequence[Robot], measured: MeasuredPlan) -> None:
    paths = measured.plan.paths
    if measured.motion is None:
        st.plotly_chart(fleet_figure(warehouse, robots, {}, 0), theme=None, config=PLOT_CONFIG)
        return
    plays = st.session_state.fleet_playback
    last = measured.motion.makespan
    marks = tuple(conflicts(paths)) if measured.plan.status == Status.UNCOORDINATED else ()
    left, middle, right, intersections, speed_column = st.columns(5)
    show_paths = left.toggle('Planned paths', value=len(robots) <= 12, key='fleet_paths', persist_state='session')
    congestion = middle.toggle('Congestion', key='fleet_congestion', persist_state='session')
    ids = right.toggle('Robot IDs', key='fleet_ids', persist_state='session')
    junctions = intersections.toggle('Intersections', key='fleet_intersections', persist_state='session',
                                     help='Mark traversable cells with four open cardinal neighbors.')
    speed = speed_column.select_slider('Ticks per second', [1, 2, 4, 8], value=4, key='fleet_speed', persist_state='session')

    @st.fragment(run_every=1 / speed if plays['playing'] else None)
    def player() -> None:
        now = perf_counter()
        if plays['playing'] and now - plays['last_update'] >= 0.85 / speed:
            plays['tick'] = min(last, plays['tick'] + 1)
            plays['last_update'] = now
            if plays['tick'] == last:
                plays['playing'] = False
                st.rerun()

        first, back, step, reset = st.columns(4)
        label = 'Pause' if plays['playing'] else 'Resume' if 0 < plays['tick'] < last else 'Start'
        if first.button(label, key='fleet_play', disabled=last == 0, icon=':material/pause:' if plays['playing'] else ':material/play_arrow:',
                        type='primary', width='stretch'):
            if not plays['playing'] and plays['tick'] == last:
                plays['tick'] = 0
            plays['playing'] = not plays['playing']
            plays['last_update'] = perf_counter()
            st.rerun()
        if back.button('Step back', key='fleet_back', disabled=plays['tick'] == 0, icon=':material/skip_previous:', width='stretch'):
            plays.update(tick=plays['tick'] - 1, playing=False)
            st.rerun()
        if step.button('Step forward', key='fleet_step', disabled=plays['tick'] >= last, icon=':material/skip_next:', width='stretch'):
            plays['playing'] = False
            plays['tick'] += 1
            st.rerun()
        if reset.button('Restart', key='fleet_reset', icon=':material/restart_alt:', width='stretch'):
            plays.update(tick=0, playing=False)
            st.rerun()

        if last:
            def seek() -> None:
                plays['tick'] = st.session_state.fleet_timeline
                plays['playing'] = False

            st.session_state.fleet_timeline = plays['tick']
            st.slider('Simulation timeline', 0, last, key='fleet_timeline', on_change=seek)
        tick = plays['tick']
        frames = frame_at(paths, tick)
        reached = sum(frame.state == 'At goal' for frame in frames)
        st.progress(tick / last if last else 1.0, text=f'Tick {tick:,} / {last:,} · {reached} of {len(robots)} robots at goal')
        active = sum(mark.tick == tick for mark in marks)
        if active:
            message = '1 conflict event' if active == 1 else f'{active} conflict events'
            st.error(f'{message} at this tick')
        board, inspector = st.columns((3.5, 1.2), gap='medium')
        roster = {robot.id: robot for robot in robots}
        current = {frame.robot: frame for frame in frames}
        if st.session_state.get('live_robot') not in current:
            st.session_state.live_robot = None

        def inspect_marker() -> None:
            points = st.session_state.fleet_plot.selection.points
            if points:
                point = points[0]
                robot_id = point.get('customdata')
                index = point.get('curve_number')
                ordinal = point.get('point_index', point.get('point_number'))
                if isinstance(index, int) and isinstance(ordinal, int):
                    trace = figure.data[index]
                    if trace.name == 'Robot':
                        robot_id = int(trace.text[ordinal][1:])
                if robot_id in current:
                    st.session_state.live_robot = robot_id
                    plays['playing'] = False

        with inspector.container(border=True, key='surface_robot_inspector'):
            st.markdown('#### Robot inspector')
            focus = st.selectbox('Robot', (None, *current), key='live_robot',
                                 format_func=lambda robot: f'R{robot:02d}' if robot else 'All robots',
                                 placeholder='All robots', persist_state='session')
            if focus is None:
                st.caption('Select a marker on the floor or choose a robot here.')
                st.caption(f'{reached} of {len(robots)} robots at goal.')
            else:
                robot_details(roster[focus], current[focus], paths[focus], tick)
        with board.container(border=True, key='surface_live_floor'):
            st.markdown('#### Warehouse floor')
            figure = fleet_figure(
                warehouse, robots, paths, tick, show_paths=show_paths, show_congestion=congestion,
                show_labels=ids, collisions=marks, focused_robot=focus, show_intersections=junctions,
            )
            st.container(height=426, border=False, key='warehouse_canvas').plotly_chart(
                figure, key='fleet_plot', theme=None, config=PLOT_CONFIG, height='stretch',
                on_select=inspect_marker, selection_mode='points',
            )
        with st.expander('Robot status'):
            st.dataframe(pd.DataFrame([{'Robot': f'R{item.robot:02d}', 'Cell': str(item.position), 'Status': item.state}
                                       for item in frames]), hide_index=True)

    player()


def show_live(warehouse: Warehouse, scenario: Scenario, version: tuple) -> None:
    page_header('Live warehouse simulation', 'Plan coordinated routes and inspect the fleet at each synchronized tick.')
    strategy = st.sidebar.selectbox('Fleet planner', LIVE_STRATEGIES, key='fleet_strategy', persist_state='session')
    if strategy == Strategy.CBS:
        st.sidebar.caption('CBS is intended for small fleets. Larger instances can reach the search limits.')
    limits, weights = planning_controls('fleet')
    with st.expander('Edit a small warehouse and its assignments'):
        edit = st.toggle('Use the edited floor', key='fleet_edit', persist_state='session')
        grid_text = st.text_area('Floor rows (. open, T obstacle)', _EDITED_FLOOR, key='fleet_floor_text', persist_state='session')
        assignment_text = st.text_area('Start x, start y, goal x, goal y (one robot per line)',
                                       '0,0,11,7\n11,0,0,7\n0,3,11,3', key='fleet_assignment_text', persist_state='session')
    generated = st.sidebar.toggle('Generate seeded assignments', key='fleet_generated', persist_state='session')
    bound = 100 if edit or generated else min(len(scenario.entries), 100)
    count = st.sidebar.number_input('Fleet size', 1, bound, min(bound, 5), key='fleet_count',
                                    disabled=edit and not generated, persist_state='session')
    seed = st.sidebar.number_input('Scenario seed', 0, 2_147_483_647, 42, key='fleet_seed',
                                   disabled=not generated, persist_state='session')
    try:
        if edit:
            rows = grid_text.strip().splitlines()
            if not rows or max(len(rows), len(rows[0])) > 64:
                raise ValueError('Enter a rectangle with up to 64 rows and 64 columns')
            warehouse = parse_map(
                f'type octile\nheight {len(rows)}\nwidth {len(rows[0])}\nmap\n' + '\n'.join(rows), name='edited-floor',
            )
            version = (grid_text, assignment_text)
        if generated:
            if '_fleet_generated_cache' not in st.session_state:
                st.session_state._fleet_generated_cache = None
            generated_key = (version, count, seed)
            cache = st.session_state._fleet_generated_cache
            if cache is None or cache[0] != generated_key:
                cache = (generated_key, random_robots(warehouse, count, seed))
                st.session_state._fleet_generated_cache = cache
            robots = cache[1]
        elif edit:
            robots = tuple(Robot(index, (sx, sy), (gx, gy))
                           for index, (sx, sy, gx, gy) in enumerate(
                               (map(int, line.split(',')) for line in assignment_text.splitlines() if line.strip()), 1))
            if not 1 <= len(robots) <= 100:
                raise ValueError('Enter between 1 and 100 assignments')
        else:
            robots = tuple(entry.robot for entry in scenario.select(count))
    except ValueError as error:
        st.error(f'Check the scenario input. {error}')
        return

    identifier = (version, robots, strategy, limits, weights)
    if st.button('Plan routes', key='plan_fleet', type='primary'):
        try:
            with st.spinner('Planning, validating and measuring routes…'):
                measured = measure_plan(warehouse, robots, limits, strategy, weights)
            st.session_state.fleet_run = identifier, measured
            st.session_state.fleet_playback = {'tick': 0, 'playing': False, 'last_update': 0.0}
        except (ValueError, RuntimeError) as error:
            st.error(str(error))
            return

    active, measured = st.session_state.get('fleet_run', (None, None))
    if active != identifier:
        with st.container(border=True, key='surface_live_idle'):
            st.markdown('#### Warehouse floor')
            st.caption('Plan routes to enable playback. Circles mark starts and diamonds mark destinations.')
            st.plotly_chart(fleet_figure(warehouse, robots, {}, 0), theme=None, config=PLOT_CONFIG)
        return
    if measured.plan.status == Status.SOLVED and strategy != Strategy.INDEPENDENT:
        st.success(f'{strategy} · collision-free plan')
    else:
        st.warning(f'{strategy} · {measured.plan.status}')
    _playback(warehouse, robots, measured)
    with st.expander('Plan measurements', expanded=measured.motion is None):
        _performance(measured, len(robots))
