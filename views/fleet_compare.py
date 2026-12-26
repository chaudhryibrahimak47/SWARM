"""Interactive same-instance fleet planner comparison."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from algorithms.congestion_aware import Weights
from algorithms.prioritized_planning import Strategy
from core.planning import SearchLimits, Status
from core.robot import Position, Robot
from core.scenario import Scenario
from core.warehouse import Warehouse
from dataset.generated import largest_floor, paired_robots
from views.fleet_playback import ComparisonClock, show_playback
from views.fleet_results import FleetResult, compare_fleets, result_row, summaries
from views.live import LIVE_STRATEGIES, planning_controls
from visualizations.theme import AMBER, BLUE, MUTED, style_chart

type InputVersion = tuple[Path, int, Path, int]


@dataclass(frozen=True, slots=True)
class ComparisonSetup:
    version: tuple[Path | int, ...]
    count: int
    seed: int | None
    strategies: tuple[Strategy, ...]
    limits: SearchLimits
    weights: Weights


@dataclass(frozen=True, slots=True)
class ComparisonRun:
    setup: ComparisonSetup
    robots: tuple[Robot, ...]
    results: tuple[FleetResult, ...]


@st.cache_data(max_entries=12, show_spinner=False)
def _seed_floor(map_file: Path, modified_ns: int, _warehouse: Warehouse) -> tuple[Position, ...]:
    return tuple(largest_floor(_warehouse))


def show_fleet_comparison(warehouse: Warehouse, scenario: Scenario, version: InputVersion) -> None:
    st.subheader('Compare fleet planners', anchor=False)
    st.caption('Each planner receives the same floor, robot assignments, horizon and timeout.')
    limits, weights = planning_controls('comparison_fleet')
    with st.container(border=True, key='surface_comparison_configuration'):
        input_mode = st.segmented_control('Robot assignments', ('Scenario order', 'Seeded placements'),
                                          selection_mode='single', default='Scenario order',
                                          key='comparison_fleet_assignment_source', persist_state='session')
        seeded = input_mode == 'Seeded placements'
        floor = _seed_floor(version[0], version[1], warehouse) if seeded else ()
        capacity = min(100, len(floor) if seeded else len(scenario.entries))
        if capacity == 0:
            st.error('This warehouse has no connected floor cells for seeded placements.')
            return

        count_field, seed_field = st.columns(2)
        count_key = 'comparison_fleet_count'
        stored_count = st.session_state.get(count_key)
        if stored_count is None or stored_count > capacity:
            st.session_state[count_key] = min(5, capacity) if stored_count is None else capacity
        count = count_field.number_input('Robots', 1, capacity, value=None, key=count_key, persist_state='session')
        seed = seed_field.number_input('Assignment seed', 0, 2_147_483_647, 42, key='comparison_fleet_seed',
                                       persist_state='session') if seeded else None
        strategies = st.multiselect('Planners', LIVE_STRATEGIES, default=(Strategy.FIXED, Strategy.CONGESTION),
                                    key='comparison_fleet_planners', persist_state='session')
        scenario_name = 'Seeded floor placements' if seeded else version[2].name
        st.caption(f'{warehouse.name} · {scenario_name} · {limits.horizon:,}-tick horizon · {limits.timeout:g} s per planner')
        configured = count is not None and (not seeded or seed is not None) and len(strategies) >= 2
        run_clicked = st.button('Compare fleet plans', key='run_fleet_comparison', type='primary', disabled=not configured)

    if not configured:
        st.caption('Enter a robot count and select at least two planners to compare.')
        return
    setup = ComparisonSetup(version[:2] if seeded else version, count, seed, tuple(strategies), limits, weights)
    if run_clicked:
        try:
            robots = (paired_robots(floor, floor, count, seed) if seed is not None
                      else tuple(entry.robot for entry in scenario.select(count)))
            with st.spinner('Measuring and independently validating each fleet plan…'):
                rows = compare_fleets(warehouse, robots, strategies, limits, weights)
            st.session_state.comparison_fleet_run = ComparisonRun(setup, robots, rows)
            st.session_state.comparison_fleet_clock = ComparisonClock()
        except (RuntimeError, ValueError) as error:
            st.error(str(error))
            return

    run = st.session_state.get('comparison_fleet_run')
    if run is None:
        return
    if run.setup != setup:
        st.session_state.comparison_fleet_clock.pause()
        st.info('Run the comparison to apply the current settings.')
        return

    _show_summary(run.results)
    show_playback(warehouse, run.robots, run.results, st.session_state.comparison_fleet_clock)
    _show_measurements(warehouse.name, scenario_name, run)


def _show_summary(results: tuple[FleetResult, ...]) -> None:
    st.subheader('Run summary', anchor=False)
    highlights, congestion_note = summaries(results)
    for column, (label, value, planner) in zip(st.columns(4), highlights, strict=True):
        with column.container(border=True):
            st.metric(label, value)
            st.caption(planner)
    successes = sum(row.valid for row in results)
    details = [f'{successes} of {len(results)} planners returned valid coordinated solutions.']
    other = [f'{row.strategy} ({row.outcome})' for row in results if not row.valid]
    if other:
        details.append('Other outcomes include ' + ', '.join(other) + '.')
    if congestion_note:
        details.append(congestion_note)
    st.caption(' '.join(details))


def _show_measurements(warehouse_name: str, scenario_name: str, run: ComparisonRun) -> None:
    st.subheader('Planning measurements', anchor=False)
    data = pd.DataFrame(result_row(result) for result in run.results)
    st.caption('Travel, cost, arrivals and makespan use valid coordinated solutions. Conflicts are counted for complete replays.')
    st.dataframe(
        data, hide_index=True, width='stretch',
        column_config={'Runtime (ms)': st.column_config.NumberColumn(format='%.3f'),
                       'Peak Python (KiB)': st.column_config.NumberColumn(format='%.1f')},
    )
    setup = run.setup
    output = data.assign(**{
        'Warehouse': warehouse_name, 'Assignments': scenario_name, 'Requested robots': setup.count,
        'Assignment seed': setup.seed, 'Horizon (ticks)': setup.limits.horizon, 'Timeout (s)': setup.limits.timeout,
        'Distance weight': setup.weights.distance, 'Overlap weight': setup.weights.overlap,
        'Bottleneck weight': setup.weights.bottleneck, 'Conflict weight': setup.weights.conflicts,
    })
    st.download_button('Download comparison CSV', output.to_csv(index=False), 'swarm-fleet-comparison.csv', 'text/csv',
                       key='comparison_download', on_click='ignore', icon=':material/download:')
    metric = st.selectbox(
        'Chart metric', ('Runtime (ms)', 'Peak Python (KiB)', 'Nodes expanded', 'Robots reaching goal', 'Sum of costs',
                         'Makespan', 'Waiting time', 'Travel distance', 'Vertex conflicts', 'Edge conflicts'),
        key='comparison_chart_metric', persist_state='session',
    )
    if metric is None:
        return
    sample = data[data[metric].notna()]
    if sample.empty:
        st.info(f'No comparable {metric.lower()} measurements are available for this run.')
        return

    color_map = {str(Status.TIMEOUT): AMBER, str(Status.HORIZON): AMBER}
    colors = [BLUE if succeeded else color_map.get(outcome, MUTED)
              for succeeded, outcome in zip(sample['Planning success'], sample['Outcome'], strict=True)]
    selected = st.session_state.get('comparison_focus')
    figure = go.Figure(go.Bar(
        x=sample[metric], y=sample['Planner'], orientation='h', marker_color=colors,
        marker_opacity=[1 if selected in (None, name) else .42 for name in sample['Planner']],
        customdata=sample['Outcome'], hovertemplate='%{y}<br>%{x:,.3~f}<br>%{customdata}<extra></extra>',
    ))
    style_chart(figure, height=max(230, 47 * len(sample) + 55))
    figure.update_layout(
        margin={'l': 12, 'r': 20, 't': 12, 'b': 45}, clickmode='event+select',
        xaxis_title=metric, xaxis_rangemode='tozero', yaxis_autorange='reversed',
    )

    def focus_planner() -> None:
        points = st.session_state.comparison_metrics_chart.selection.points
        if points and points[0].get('y') in set(sample['Planner']):
            st.session_state.comparison_focus = points[0]['y']

    st.plotly_chart(figure, width='stretch', key='comparison_metrics_chart', config={'displayModeBar': False},
                    on_select=focus_planner, selection_mode='points', theme=None)
