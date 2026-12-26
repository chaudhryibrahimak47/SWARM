"""The SWARM dashboard and algorithm reference workspaces."""

from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dataset.catalog import DATASET_ROOT, SCENARIO_FAMILIES, WAREHOUSE_NAMES, map_path, scenario_numbers
from views.dashboard_data import (
    collision_summary, filter_trials, fleet_scaling, matched_quality, planner_summary, prepare_trials,
    recent_trials, totals,
)
from views.ui import section_header
from visualizations.theme import BLUE, BORDER, CHART_COLORS, INK, style_chart

RESULTS_PATH = Path(__file__).resolve().parents[1] / 'results' / 'mapf_trials.csv'
RESULT_FILES = (RESULTS_PATH, RESULTS_PATH.with_name('cbs_trials.csv'))
COLORS = CHART_COLORS
QUALITY_MEASURES = {'Sum of costs': 'sum_of_costs', 'Makespan': 'makespan', 'Travel distance': 'distance'}
QUALITY_UNITS = {'Sum of costs': 'Robot ticks', 'Makespan': 'Ticks', 'Travel distance': 'Grid moves'}

_COUNTERS = Path(__file__).resolve().parents[1] / 'assets' / 'dashboard-metrics.js'


def _result_versions() -> tuple[tuple[Path, int, int], ...]:
    files = []
    for path in RESULT_FILES:
        try:
            metadata = path.stat()
        except FileNotFoundError:
            continue
        files.append((path, metadata.st_mtime_ns, metadata.st_size))
    return tuple(files)


@st.cache_data(max_entries=8, show_spinner=False)
def _recorded_trials(versions: tuple[tuple[Path, int, int], ...]) -> tuple[pd.DataFrame, tuple[str, ...]]:
    tables, unreadable = [], []
    for path, _, _ in versions:
        try:
            table = pd.read_csv(path)
        except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeError):
            unreadable.append(path.name)
            continue
        if not {'planner', 'status'}.issubset(table.columns):
            unreadable.append(path.name)
            continue
        tables.append((path.stem, table))
    return prepare_trials(tables), tuple(unreadable)


@st.cache_data(max_entries=24, show_spinner=False)
def _analytics(
    versions: tuple[tuple[Path, int, int], ...], warehouses: tuple[str, ...], planners: tuple[str, ...],
    families: tuple[str, ...], population: tuple[int, int] | None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frame, _ = _recorded_trials(versions)
    filtered = filter_trials(frame, warehouses, planners, families, population)
    return filtered, planner_summary(filtered), fleet_scaling(filtered), collision_summary(filtered)


def _percentage(value: float | None) -> str:
    return '—' if value is None else f'{value:.1f}%'


def _show_kpis(frame: pd.DataFrame, algorithm_count: int) -> None:
    available = [name for name in WAREHOUSE_NAMES if map_path(name).is_file()]
    custom = sum(path.is_file() and path.with_suffix('.scen').is_file() for path in (DATASET_ROOT / 'custom').glob('*.map'))
    scenarios = sum(len(scenario_numbers(name, family)) for name in available for family in SCENARIO_FAMILIES)
    recorded = totals(frame)
    datasets = f'{len(available):,} benchmark layouts and {custom:,} custom layouts with scenario files.'
    cards = (
        ('warehouse', 'Warehouse layouts', f'{len(available) + custom:,}', datasets),
        ('description', 'Benchmark scenarios', f'{scenarios:,}', 'Available Random and Even files for extracted warehouse layouts.'),
        ('account_tree', 'Searches and strategies', f'{algorithm_count:,}', 'Single-agent searches, coordination, and fleet planners in the registry.'),
        ('science', 'Recorded trials', f'{recorded.attempts:,}', 'Imported fleet benchmark attempts, including unsolved outcomes.'),
        ('task_alt', 'Successful plans', f'{recorded.successes:,}', 'Attempts with a validated solution and no recorded conflicts.'),
        ('query_stats', 'Planning success', _percentage(recorded.success_rate), 'Validated solutions divided by all imported fleet trials.'),
        ('health_and_safety', 'Collision-free checks', _percentage(recorded.collision_free_rate),
         f'{recorded.collision_free:,} of {recorded.checked:,} trajectories with both conflict counts recorded.'),
        ('precision_manufacturing', 'Assignments evaluated', '—' if recorded.assignments is None else f'{recorded.assignments:,}',
         'Sum of recorded robot populations across attempts, including repetitions.'),
    )
    with st.container(key='dashboard_kpis'):
        for first in range(0, len(cards), 4):
            for position, (column, card) in enumerate(zip(st.columns(4), cards[first:first + 4], strict=True), first):
                icon, label, value, help_text = card
                with column.container(key=f'kpi_card_{position}'):
                    st.metric(f':material/{icon}: {label}', value)
                    st.html('<span class="swarm-kpi-arrow" aria-hidden="true">↗</span>')
                    if position in (5, 6) and value != '—':
                        st.html(f'<span class="swarm-kpi-ring" style="--progress:{value}" aria-hidden="true"></span>')
                    st.button(f'Inspect {label.lower()}', key=f'kpi_open_{position}', help=help_text,
                              on_click=_toggle_kpi, args=(position,), width='stretch')
    st.html(f'<script>{_COUNTERS.read_text(encoding="utf-8")}</script>', unsafe_allow_javascript=True)
    if (active := st.session_state.get('active_dashboard_kpi')) is not None:
        _show_kpi_detail(active, cards[active], frame, available)


def _toggle_kpi(position: int) -> None:
    active = st.session_state.get('active_dashboard_kpi')
    st.session_state.active_dashboard_kpi = None if active == position else position


def _show_kpi_detail(position: int, card, frame: pd.DataFrame, layouts: list[str]) -> None:
    from views.branding import navigate
    from views.algorithm_registry import ALGORITHMS
    from views.dataset_gallery import warehouse_catalog

    with st.container(border=True, key='dashboard_kpi_detail'):
        header, close = st.columns((6, 1))
        header.subheader(card[1], anchor=False)
        close.button('Close', key='close_dashboard_kpi', icon=':material/close:',
                     on_click=_toggle_kpi, args=(position,))
        st.caption(card[3])
        if position in (0, 1):
            entries = warehouse_catalog()
            for name, metadata in entries.items():
                if position == 0 or name in layouts:
                    st.caption(f'{name} · {metadata.width} × {metadata.height} · {metadata.scenarios} scenario files')
            target, label = 'Dataset explorer', 'Open warehouse gallery'
        elif position == 2:
            st.write(' · '.join(algorithm.name for algorithm in ALGORITHMS))
            target, label = 'About the algorithms', 'Open algorithm library'
        else:
            if position == 6:
                details = collision_summary(frame)[['planner', 'checked', 'vertex', 'edge', 'rate']]
                details = details.rename(columns={'planner':'Planner', 'checked':'Checked', 'vertex':'Vertex',
                                                   'edge':'Edge', 'rate':'Collision-free (%)'})
            elif position == 7:
                details = frame.groupby('warehouse', as_index=False)['robots'].sum(min_count=1)
                details = details.rename(columns={'warehouse':'Warehouse', 'robots':'Assignments'})
            else:
                details = planner_summary(frame)[['planner', 'attempts', 'successes', 'timeouts', 'success_rate']]
                details = details.rename(columns={'planner':'Planner', 'attempts':'Attempts', 'successes':'Solved',
                                                  'timeouts':'Timed out', 'success_rate':'Success (%)'})
            st.dataframe(details, hide_index=True)
            target, label = 'Experimental analysis', 'Inspect trial records'
        st.button(label, key='dashboard_kpi_target', icon=':material/arrow_forward:', on_click=navigate, args=(target,))


def _outcomes(frame: pd.DataFrame) -> None:
    from views.branding import navigate

    with st.container(border=True, key='planning_outcomes'):
        section_header('Planning outcomes', 'Recorded benchmark attempts')
        if frame.empty:
            st.info('No recorded outcomes are available.')
            return
        with st.expander('Filter outcomes', icon=':material/filter_list:'):
            planner = st.selectbox('Planner', (None, *sorted(frame['planner'].unique())),
                                   format_func=lambda x: x or 'All planners', key='outcomes_planner')
            warehouse = st.selectbox('Warehouse', (None, *sorted(frame['warehouse'].dropna().unique())),
                                      format_func=lambda x: x or 'All warehouses', key='outcomes_warehouse')
        filtered = filter_trials(frame, (warehouse,) if warehouse else (), (planner,) if planner else (), (), None)
        count = totals(filtered)
        if not count.attempts:
            st.info('This planner and warehouse have no attempts in common.')
            return
        figure = go.Figure(go.Pie(
            labels=['Successful plans', 'Unsuccessful attempts'],
            values=[count.successes, count.attempts - count.successes], hole=.72, sort=False,
            marker={'colors': [BLUE, '#d6e1f0'], 'line': {'color': '#ffffff', 'width': 1}},
            textinfo='none', hovertemplate='%{label}<br>%{value:,} of ' + f'{count.attempts:,}' + ' (%{percent})<extra></extra>',
        ))
        style_chart(figure, height=193)
        figure.update_layout(
            showlegend=False, margin={'l': 2, 'r': 2, 't': 5, 'b': 5},
            annotations=[{'text': f'<b>{_percentage(count.success_rate)}</b><br><span style="font-size:11px">solve rate</span>',
                          'showarrow': False, 'x': .5, 'y': .5, 'font': {'size': 23, 'color': INK}}],
        )
        chart, counts = st.columns((1.28, 1), vertical_alignment='center')
        chart.plotly_chart(figure, key='planning_donut', config={'displayModeBar': False}, theme=None, width='stretch')
        counts.markdown(f'**{count.successes:,} successful**\n\n{count.attempts - count.successes:,} unsuccessful\n\n**{count.attempts:,} total**')
        with st.expander('Outcome breakdown'):
            breakdown = filtered.assign(Outcome=filtered['status'].fillna('Unreported')).groupby('Outcome').size()
            st.dataframe(breakdown.rename('Attempts').reset_index(), hide_index=True)
            st.caption('Timeouts and search limits are recorded outcomes. A timeout does not establish infeasibility.')
        st.button('View trial records', key='outcomes_records', icon=':material/arrow_forward:',
                  on_click=navigate, args=('Experimental analysis',))


def _chart(figure: go.Figure, key: str, *, legend: bool = False) -> None:
    style_chart(figure, height=245)
    figure.update_layout(
        margin={'l': 2, 'r': 26, 't': 12, 'b': 2},
        showlegend=legend,
        legend={'orientation': 'h', 'font': {'size': 10}, 'x': 0, 'y': -.25} if legend else None,
    )
    figure.update_xaxes(gridcolor=BORDER, fixedrange=True)
    figure.update_yaxes(gridcolor=BORDER, fixedrange=True)
    st.plotly_chart(figure, key=key, config={'displayModeBar': False}, theme=None, width='stretch')


def _bars(
    summary: pd.DataFrame, measure: str, axis: str, key: str, colors: dict[str, str], *,
    percent: bool = False, note: str | None = None, note_column: str | None = None,
) -> None:
    if summary[measure].notna().sum() == 0:
        st.info('This measure was unavailable for the selected trials.')
        return
    ordered = summary.dropna(subset=[measure]).sort_values(measure, kind='stable', ascending=not percent)
    bars = go.Bar(
        x=ordered[measure].tolist(), y=ordered['planner'].tolist(), orientation='h',
        marker_color=[colors[name] for name in ordered['planner']],
        customdata=ordered[note_column].tolist() if note_column else None,
        hovertemplate=f'%{{y}}<br>{escape(axis)} · %{{x:,.2f}}{"%" if percent else ""}'
                      + (f'<br>%{{customdata:,}} {escape(note)}' if note else '') + '<extra></extra>',
    )
    figure = go.Figure(bars)
    figure.update_yaxes(autorange='reversed', showgrid=False, type='category')
    figure.update_xaxes(title_text=axis, rangemode='tozero')
    if percent:
        figure.update_xaxes(range=[0, 103], ticksuffix='%')
    _chart(figure, key)


def _scalability(frame: pd.DataFrame, colors: dict[str, str]) -> None:
    if frame.empty:
        st.info('Fleet size and elapsed time were unavailable for the selected trials.')
        return
    figure = go.Figure()
    populations = sorted(frame['robots'].unique())
    for planner, group in frame.groupby('planner', sort=False):
        ordered = group.sort_values('robots').set_index('robots').reindex(populations)
        figure.add_scatter(
            x=populations, y=ordered['runtime'].tolist(), name=planner, mode='lines+markers',
            line={'color': colors[planner], 'width': 2}, marker={'size': 6}, customdata=ordered['attempts'].tolist(),
            hovertemplate='%{fullData.name}<br>%{x} robots · %{y:,.2f} ms<br>%{customdata:,} attempts<extra></extra>',
        )
    figure.update_xaxes(type='category', title_text='Robots', categoryorder='array', categoryarray=populations)
    figure.update_yaxes(title_text='Median ms', rangemode='tozero')
    _chart(figure, 'dash_scaling_chart', legend=True)


def _quality_panel(frame: pd.DataFrame, colors: dict[str, str]) -> None:
    metric = st.selectbox('Quality measure', tuple(QUALITY_MEASURES), key='dash_quality_measure')
    measure = QUALITY_MEASURES[metric]
    paired = matched_quality(frame, measure)
    if paired.empty:
        st.info('The selected planners share no validated trials with this measurement.')
        return
    summary = paired.groupby('planner', as_index=False).agg(quality=(measure, 'median'), paired=('planner', 'size'))
    _bars(summary, 'quality', QUALITY_UNITS[metric], 'dash_quality_chart', colors,
          note='matched trials', note_column='paired')
    matches = int(summary['paired'].iat[0])
    st.caption(f'Median across {matches:,} shared trials with a valid solution from each planner.')


def _collision_panel(frame: pd.DataFrame, planner_count: int) -> None:
    if frame.empty:
        st.info('Vertex and edge conflict counts were unavailable for these attempts.')
        return
    renamed = frame.rename(columns={'planner': 'Planner', 'checked': 'Checked', 'vertex': 'Vertex',
                                    'edge': 'Edge', 'rate': 'Collision-free'})
    st.dataframe(
        renamed[['Planner', 'Checked', 'Vertex', 'Edge', 'Collision-free']], hide_index=True, height=225,
        column_config={
            'Checked': st.column_config.NumberColumn(help='Trials with both conflict counts recorded.', format='%d'),
            'Vertex': st.column_config.NumberColumn(help='Total vertex conflicts in checked trials.', format='%d'),
            'Edge': st.column_config.NumberColumn(help='Total edge conflicts in checked trials.', format='%d'),
            'Collision-free': st.column_config.ProgressColumn(min_value=0, max_value=100, format='%.0f%%'),
        },
    )
    st.caption(f'Rate uses trajectories with both counts recorded. {len(frame):,} of {planner_count:,} planners have measurements.')


def _search_panel(summary: pd.DataFrame, colors: dict[str, str]) -> None:
    metric = st.segmented_control('Efficiency measure', ('Expanded nodes', 'Peak memory'), default='Expanded nodes',
                                  key='dash_efficiency_measure', label_visibility='collapsed')
    if metric == 'Peak memory':
        _bars(summary, 'memory', 'Median KiB', 'dash_memory_chart', colors, note='measured runs', note_column='allocations')
        st.caption('Median across separate memory measurements. Unmeasured executions are excluded.')
    else:
        _bars(summary, 'nodes', 'Median nodes', 'dash_expanded_chart', colors)
        st.caption('Median nodes expanded across attempts with a recorded count.')


def _show_analytics(versions: tuple[tuple[Path, int, int], ...], frame: pd.DataFrame) -> None:
    st.subheader('Fleet performance', anchor=False)
    if frame.empty:
        st.info('Run or import a fleet benchmark to populate the analytics.')
        return

    planners = sorted(frame['planner'].dropna().unique())
    colors = {name: COLORS[index % len(COLORS)] for index, name in enumerate(planners)}
    with st.container(border=True):
        warehouse, algorithm, scenario, size = st.columns((1.2, 1, 1, 1))
        warehouses = warehouse.multiselect('Warehouse', sorted(frame['warehouse'].dropna().unique()),
                                            placeholder='All warehouses', key='dash_warehouses')
        selected = algorithm.multiselect('Planner', planners, placeholder='All planners', key='dash_planners')
        families = scenario.multiselect('Scenario type', sorted(frame['family'].dropna().unique()),
                                        placeholder='All scenarios', key='dash_families', format_func=str.title)
        sizes = sorted(map(int, frame['robots'].dropna().unique()))
        population = None
        if len(sizes) > 1:
            bounds = (sizes[0], sizes[-1])
            active = size.select_slider('Fleet size', sizes, value=bounds, key='dash_population')
            if active != bounds:
                population = active
        elif sizes:
            size.caption(f'Fleet size · {sizes[0]} robots')

    filtered, summary, scaling, collision = _analytics(
        versions, tuple(warehouses), tuple(selected), tuple(families), population,
    )
    if filtered.empty:
        st.info('No recorded trials match these filters.')
        return

    summary_count = totals(filtered)
    st.caption(f'{summary_count.attempts:,} fleet trials · {summary_count.successes:,} solved · {summary_count.timeouts:,} timed out. '
               'Runtime medians include attempts that reached a search limit. Fleet sizes and scenarios can vary by planner.')
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown('#### Execution time')
        _bars(summary, 'runtime', 'Median ms', 'dash_runtime_chart', colors, note='attempts', note_column='attempts')
    with right.container(border=True):
        st.markdown('#### Planning success')
        _bars(summary, 'success_rate', 'Solve rate', 'dash_success_chart', colors, percent=True,
              note='attempts', note_column='attempts')
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown('#### Fleet scalability')
        _scalability(scaling, colors)
    with right.container(border=True):
        st.markdown('#### Solution quality')
        _quality_panel(filtered, colors)
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown('#### Collision analysis')
        _collision_panel(collision, len(summary))
    with right.container(border=True):
        st.markdown('#### Search efficiency')
        _search_panel(summary, colors)


def _show_algorithms(algorithms) -> None:
    from views.branding import navigate

    heading, button = st.columns((3, 1), vertical_alignment='center')
    heading.subheader('Algorithm library', anchor=False)
    button.button('Algorithm notes', icon=':material/menu_book:', key='dashboard_about',
                  on_click=navigate, args=('About the algorithms',), width='stretch')
    cards = []
    for algorithm in algorithms:
        cards.append(f'''
            <article class="dashboard-algorithm-card" role="listitem">
              <div class="dashboard-algorithm-type">{escape(algorithm.scope)}</div>
              <h4>{escape(algorithm.name)}</h4>
              <div class="dashboard-algorithm-paradigm">{escape(algorithm.paradigm)}</div>
              <p>{escape(algorithm.description)}</p>
              <p class="dashboard-algorithm-guarantee">{escape(algorithm.guarantee)}</p>
            </article>
        ''')
    st.html(f'<div class="dashboard-algorithm-grid" role="list">{"".join(cards)}</div>')


def _show_recent(frame: pd.DataFrame) -> None:
    from views.branding import navigate

    heading, button = st.columns((3, 1), vertical_alignment='center')
    heading.subheader('Recent recorded trials', anchor=False)
    button.button('Experimental analysis', icon=':material/monitoring:', key='dashboard_experiments',
                  on_click=navigate, args=('Experimental analysis',), width='stretch')
    if frame.empty:
        st.info('No recorded experiments are available.')
        return
    recent = recent_trials(frame).rename(columns={'status': 'Planning status', 'robots': 'Robots', 'planner': 'Planner',
                                                 'warehouse': 'Warehouse', 'runtime_ms': 'Elapsed time', 'makespan': 'Makespan'})
    if not frame['recorded_at'].notna().any():
        st.caption('Latest rows in benchmark import order.')
    st.dataframe(
        recent[['Planner', 'Warehouse', 'Robots', 'Elapsed time', 'Makespan', 'Planning status']], hide_index=True,
        column_config={'Elapsed time': st.column_config.NumberColumn(format='%.2f ms'),
                       'Makespan': st.column_config.NumberColumn(format='%d ticks')},
    )


def show_overview() -> None:
    from views.algorithm_registry import ALGORITHMS
    from views.branding import show_hero
    from views.dashboard_preview import show_preview

    show_hero()
    versions = _result_versions()
    frame, unreadable = _recorded_trials(versions)
    if unreadable:
        st.warning(f'Unable to import recorded fleet trials from {", ".join(unreadable)}.')
    _show_kpis(frame, len(ALGORITHMS))
    with st.container(key='dashboard_primary'):
        traffic, outcomes = st.columns((1.53, 1))
        with traffic:
            show_preview()
        with outcomes:
            _outcomes(frame)
    _show_analytics(versions, frame)
    _show_algorithms(ALGORITHMS)
    _show_recent(frame)
    st.html('<footer class="dashboard-credit">Group 14 | Chaudhry Ibrahim Asad Khan (242879)</footer>')


def show_about() -> None:
    from views.learning import show_learning

    show_learning()
