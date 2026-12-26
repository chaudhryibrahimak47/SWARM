"""Interactive analysis of measured benchmark rows and small local reruns."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.planning import SearchLimits
from dataset.catalog import map_path, WAREHOUSE_NAMES
from experiments.benchmark import PRIORITIES, make_cases, run_cases
from views.dashboard_data import collision_summary, prepare_trials
from views.project import _result_versions
from views.ui import page_header, panel_note
from visualizations.theme import CHART_COLORS, CHART_CONFIG, style_chart


@st.cache_resource(max_entries=8)
def _available_cases(seed: int) -> dict:
    return {case.id: case for case in make_cases('quick', (seed,)) if len(case.robots) <= 20}


@st.cache_data(max_entries=8, show_spinner=False)
def _archived_results(versions: tuple) -> tuple[list[pd.DataFrame], list[str]]:
    tables, errors = [], []
    for path, _, _ in versions:
        try:
            tables.append(pd.read_csv(path))
        except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
            errors.append(path.name)
    return tables, errors


def _reset_filters() -> None:
    for key in tuple(st.session_state):
        if key.startswith('research_filter_'):
            del st.session_state[key]


def _focus_planner(key: str, known: tuple[str, ...]) -> None:
    points = st.session_state[key].selection.points
    if points and points[0].get('customdata'):
        name = points[0]['customdata'][0]
        if name in known:
            st.session_state.research_filter_planner = [name]


def show_analysis() -> None:
    page_header('Experimental analysis', 'Inspect success, runtime and solution quality in repeated same-instance trials.')
    tables, errors = _archived_results(_result_versions())
    if errors:
        st.warning(f'Unable to import {", ".join(errors)}.')
    with st.expander('Run a selected experiment locally'):
        left, right = st.columns(2)
        seed = left.number_input('Seed', 0, 2147483647, 17)
        trials = right.number_input('Trials per planner', 1, 5, 2)
        try:
            cases = _available_cases(seed) if map_path(WAREHOUSE_NAMES[0]).is_file() else {}
        except (OSError, ValueError) as error:
            st.warning(f'Unable to open the benchmark inputs. {error}')
            cases = {}
        if cases:
            case_id = st.selectbox('Instance', tuple(cases))
            if st.button('Run experiment', key='run_experiment'):
                with st.spinner('Running paired trials…'):
                    st.session_state.experiment_results = pd.DataFrame(
                        run_cases((cases[case_id],), PRIORITIES, SearchLimits(400, .45), trials=trials)
                    )
        else:
            st.caption('Extract the Moving AI archives to run additional benchmark trials.')
    if 'experiment_results' in st.session_state:
        tables.append(st.session_state.experiment_results.assign(workload='local repeated trial'))
    if not tables:
        st.info('Run the benchmark suite to populate this view.')
        st.code('python -m experiments.benchmark --suite reference', language='powershell')
        return

    frame = pd.concat(tables, ignore_index=True)
    with st.container(border=True, key='research_filters'):
        a, b, c = st.columns((1.1, 1.4, .75), vertical_alignment='bottom')
        workload = a.selectbox('Workload', frame['workload'].unique(), key='research_filter_workload')
        c.button('Reset filters', key='research_reset', on_click=_reset_filters, width='stretch',
                 icon=':material/restart_alt:')
        segment = frame[frame['workload'] == workload]
        group_name = 'warehouse' if workload == 'warehouse' else 'condition'
        groups = sorted(segment[group_name].dropna().unique())
        group_label = 'Warehouse' if workload == 'warehouse' else 'Conditions'
        selection = b.multiselect(group_label, groups, default=groups, key=f'research_filter_group_{workload}')
        filtered = segment[segment[group_name].isin(selection)]
        if workload == 'warehouse':
            families = sorted(segment['family'].dropna().unique())
            selected_families = st.multiselect('Scenario families', families, default=families,
                                               key='research_filter_families')
            filtered = filtered[filtered['family'].isin(selected_families)]
        known = tuple(sorted(frame['planner'].dropna().unique()))
        planners = st.multiselect('Filter planners', known, placeholder='All planners',
                                  key='research_filter_planner')
        if planners:
            filtered = filtered[filtered['planner'].isin(planners)]
    if filtered.empty:
        st.info('No trials match these filters.')
        return
    by_planner = filtered.groupby('planner', as_index=False).agg(solved=('solved', 'sum'), trials=('status', 'size'))
    tied = by_planner.assign(rate=by_planner['solved'] / by_planner['trials']).sort_values('rate', ascending=False)
    leading_rate = tied['rate'].iat[0]
    leaders = ', '.join(tied.loc[tied['rate'].eq(leading_rate), 'planner'])
    panel_note(f'{int(filtered["solved"].sum()):,} of {len(filtered):,} selected attempts solved. '
               f'Highest observed solve rate: {leading_rate:.1%} · {leaders}.')
    series = 'robots' if workload in ('warehouse', 'cbs-small') else 'condition'
    summary = filtered.groupby([series, 'planner'], as_index=False).agg(
        solved=('solved', 'mean'), runtime_ms=('runtime_ms', 'median'), trials=('status', 'size'),
    )
    summary['Success rate (%)'] = 100 * summary.pop('solved')
    summary = summary.rename(columns={'runtime_ms': 'Median runtime (ms)', 'robots': 'Robots', 'condition': 'Condition'})
    label = 'Robots' if series == 'robots' else 'Condition'
    palette = {name: CHART_COLORS[i % len(CHART_COLORS)] for i, name in enumerate(known)}
    large = st.toggle('Expand charts', key='research_expand')
    height = 382 if large else 285
    left, right = st.columns(2)
    for target, value, key in ((left, 'Success rate (%)', 'research_success_chart'),
                               (right, 'Median runtime (ms)', 'research_runtime_chart')):
        with target.container(border=True, key=f'surface_{key}'):
            st.markdown(f'#### {value}')
            figure = px.line(summary, x=label, y=value, color='planner', markers=True, hover_data=['trials'],
                             color_discrete_map=palette, custom_data=['planner'])
            style_chart(figure, height=height)
            figure.update_layout(xaxis_type='category', legend_title=None, clickmode='event+select',
                                 legend={'orientation':'h', 'y': -.25}, margin={'l': 23, 'r': 16, 'b': 52, 't': 14})
            st.plotly_chart(figure, width='stretch', theme=None, config=CHART_CONFIG, key=key,
                            on_select=lambda name=key: _focus_planner(name, known), selection_mode='points')
    st.caption('Select a point to focus results on its planner. Runtime includes timed-out attempts in the selected workload.')

    with st.container(border=True, key='surface_research_effort'):
        st.subheader('Search effort and allocation', anchor=False)
        measure = st.segmented_control('Search measure', ('Nodes expanded', 'Peak Python allocation'),
                                       default='Nodes expanded', required=True, key='research_effort')
        field = 'expanded' if measure == 'Nodes expanded' else 'peak_python_bytes'
        effort = filtered.dropna(subset=[field]).copy()
        if effort.empty:
            st.caption('The selected trials have no measurements for this metric.')
        else:
            unit = 'Expanded nodes' if field == 'expanded' else 'Peak Python allocation (KiB)'
            effort[unit] = effort[field] if field == 'expanded' else effort[field] / 1024
            box = px.box(effort, x='planner', y=unit, color='planner', color_discrete_map=palette,
                         hover_data=['case_id'])
            style_chart(box, height=height)
            box.update_layout(showlegend=False, xaxis_title=None, margin={'l': 25, 'r': 15, 't': 8, 'b': 25})
            st.plotly_chart(box, width='stretch', theme=None, config=CHART_CONFIG, key='research_effort_chart')
    st.subheader('Paired solution quality', anchor=False)
    successful = filtered[filtered['solved'] == 1]
    pair_options = tuple(sorted(filtered['planner'].unique()))
    if st.session_state.get('research_filter_pair_options') != pair_options:
        st.session_state.research_filter_pair_options = pair_options
        st.session_state.research_filter_pairs = list(pair_options)
    selected = st.multiselect('Compared planners', pair_options, key='research_filter_pairs')
    quality = successful[successful['planner'].isin(selected)]
    pair_columns = ['case_id', 'trial', 'horizon', 'timeout_seconds']
    grouped = quality.groupby(pair_columns)['planner']
    complete_sets = grouped.transform('nunique').eq(len(selected)) & grouped.transform('size').eq(len(selected))
    paired = quality.loc[complete_sets].copy()
    if not paired.empty:
        paired['Minimum cost'] = paired.groupby(pair_columns)['sum_of_costs'].transform('min')
        paired['Extra cost (%)'] = 100 * (paired['sum_of_costs'] - paired['Minimum cost']) / paired['Minimum cost'].clip(lower=1)
        measures = {'Extra cost (%)': 'Extra cost (%)', 'Sum of costs': 'sum_of_costs',
                    'Makespan': 'makespan', 'Waiting time': 'waiting'}
        selected_measure = st.selectbox('Solution-quality measure', tuple(measures), key='research_quality')
        figure = px.box(paired, x='planner', y=measures[selected_measure], color='planner', color_discrete_map=palette,
                        hover_data=['case_id'])
        style_chart(figure, height=height)
        figure.update_layout(showlegend=False, xaxis_title=None, yaxis_title=selected_measure,
                             margin={'l': 30, 'r': 15, 't': 8, 'b': 36})
        st.plotly_chart(figure, width='stretch', theme=None, config=CHART_CONFIG, key='research_quality_chart')
        st.caption(f'{len(paired[pair_columns].drop_duplicates()):,} matched trials had a solution from every selected planner.')
    else:
        st.caption('The selected planners share no solved cases in this filter.')
    with st.expander('Collision measurements'):
        details = collision_summary(prepare_trials((('filtered', filtered),)))
        if details.empty:
            st.write('No complete conflict counts for these trials.')
        else:
            st.dataframe(details.rename(columns={'planner': 'Planner', 'checked': 'Checked', 'vertex': 'Vertex',
                                                 'edge': 'Edge', 'rate': 'Collision-free (%)'}), hide_index=True)
    st.subheader('Trial records', anchor=False)
    st.caption('Missing route metrics indicate an unsuccessful attempt. Memory is omitted when the profiling run does not reproduce the outcome.')
    st.dataframe(filtered, hide_index=True)
    st.download_button('Download filtered CSV', filtered.to_csv(index=False), file_name='swarm_trials.csv', mime='text/csv',
                       icon=':material/download:', on_click='ignore')
