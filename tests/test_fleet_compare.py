"""Exercise fleet comparison validation, metrics and synchronized playback."""

import json

from streamlit.testing.v1 import AppTest

from algorithms.congestion_aware import Weights
from algorithms.prioritized_planning import Strategy
from core.planning import Plan, SearchLimits, Status
from core.robot import Robot
from dataset.generated import synthetic_floor
from experiments.measurement import MeasuredPlan
from experiments.metrics import motion_metrics
from views import fleet_results
from views.fleet_playback import ComparisonClock
from views.fleet_results import FleetResult, compare_fleets, result_row, summaries
from visualizations.fleet import fleet_figure


def test_real_planners_keep_conflicting_baseline_and_horizon_limit_distinct():
    floor = synthetic_floor(5, 2, {(x, 1) for x in (0, 1, 3, 4)}, 'gate')
    robots = Robot(1, (2, 1), (2, 0)), Robot(2, (0, 0), (4, 0))
    rows = compare_fleets(floor, robots, (Strategy.FIXED, Strategy.INDEPENDENT, Strategy.CBS), SearchLimits(8, 1), Weights())
    fixed, baseline, cbs = map(result_row, rows)

    assert fixed['Outcome'] == 'Horizon exhausted' and fixed['Makespan'] is None
    assert baseline['Solution validity'] == 'Invalid'
    assert baseline['Vertex conflicts'] == 1 and baseline['Edge conflicts'] == 0
    assert baseline['Sum of costs'] is None and not baseline['Planning success']
    assert cbs['Planning success'] and cbs['Robots reaching goal'] == 2
    assert cbs['Sum of costs'] == 7 and cbs['Travel distance'] == 5 and cbs['Waiting time'] == 2
    assert cbs['Vertex conflicts'] == cbs['Edge conflicts'] == 0


def test_all_planners_receive_identical_arguments_and_summary_excludes_timeout(monkeypatch):
    floor = synthetic_floor(3, 1, set(), 'floor')
    robots = (Robot(1, (0, 0), (2, 0)),)
    paths = {1: ((0, 0), (1, 0), (2, 0))}
    limits = SearchLimits(6, 1)
    weights = Weights(2, 1, 3, 4)
    strategies = (Strategy.FIXED, Strategy.SHORTEST, Strategy.CONGESTION)
    calls = []

    def measure(map_, robots_, limits_, strategy, weights_):
        assert map_ is floor and robots_ is robots and limits_ is limits and weights_ is weights
        calls.append(strategy)
        if strategy == Strategy.SHORTEST:
            return MeasuredPlan(Plan(Status.TIMEOUT, {}), .1, None, None)
        return MeasuredPlan(Plan(Status.SOLVED, paths), 1.0 if strategy == Strategy.FIXED else 2.0,
                            2048 if strategy == Strategy.FIXED else 1024, motion_metrics(paths))

    monkeypatch.setattr(fleet_results, 'measure_plan', measure)
    rows = compare_fleets(floor, robots, strategies, limits, weights)
    metrics, note = summaries(rows)

    assert tuple(calls) == strategies
    assert result_row(rows[1])['Timed out'] and result_row(rows[1])['Peak Python (KiB)'] is None
    assert metrics[0][2] == 'Fixed order'
    assert metrics[1][2] == 'Congestion-aware, Fixed order'
    assert metrics[3][2] == 'Congestion-aware'
    assert 'matched' in note


def test_comparison_checks_a_reported_success_again_for_illegal_moves(monkeypatch):
    map_ = synthetic_floor(2, 2, set(), 'floor')
    robots = (Robot(1, (0, 0), (1, 1)),)
    diagonal = {1: ((0, 0), (1, 1))}
    monkeypatch.setattr(fleet_results, 'measure_plan', lambda *_: MeasuredPlan(
        Plan(Status.SOLVED, diagonal), 2.0, 512, motion_metrics(diagonal),
    ))
    (run,) = compare_fleets(map_, robots, (Strategy.FIXED,), SearchLimits(6, 1), Weights())

    assert run.outcome == 'Invalid trajectories'
    assert not run.valid and run.conflicts is None
    assert result_row(run)['Travel distance'] is None


def test_memory_summary_reports_measured_failures_with_outcome():
    failed = FleetResult(Strategy.FIXED, MeasuredPlan(Plan(Status.HORIZON, {}), 0.1, 1024, None))
    metrics, _ = summaries((failed,))
    assert metrics[0][1] == '—'
    assert metrics[3][1:] == ('1.0 KiB', 'Fixed order (Horizon exhausted)')


def test_clock_and_render_keep_an_early_arrival_at_its_goal():
    clock = ComparisonClock()
    clock.play(4, 10.0)
    clock.advance(4, .25, 10.01)
    assert clock.tick == 0
    clock.advance(4, .25, 10.25)
    assert clock.tick == 1 and clock.playing
    clock.seek(3, 4)
    assert clock.tick == 3 and not clock.playing
    clock.play(4, 11.0)
    clock.advance(4, .25, 11.25)
    assert clock.tick == 4 and not clock.playing
    clock.play(4, 11.50)
    assert clock.tick == 0 and clock.playing

    floor = synthetic_floor(5, 2, set(), 'floor')
    robots = Robot(1, (0, 0), (1, 0)), Robot(2, (0, 1), (4, 1))
    paths = {1: ((0, 0), (1, 0)), 2: tuple((x, 1) for x in range(5))}
    figure = fleet_figure(floor, robots, paths, tick=3, webgl=False)
    markers = next(trace for trace in figure.data if trace.name == 'Robot')
    assert markers.x == (1, 3) and markers.customdata == ('At goal', 'Moving')
    assert markers.cliponaxis is False


def _comparison_app() -> AppTest:
    return AppTest.from_string('''
from pathlib import Path
from core.scenario import read_scenario
from core.warehouse import read_map
from views.fleet_compare import show_fleet_comparison
layout = Path('dataset/custom/training-floor.map')
assignments = Path('dataset/custom/training-floor.scen')
floor = read_map(layout)
show_fleet_comparison(floor, read_scenario(assignments, floor), (layout, 0, assignments, 0))
''', default_timeout=20).run()


def test_comparison_controls_share_a_clock_and_hide_stale_measurements():
    app = _comparison_app()
    assert not app.exception
    app.number_input(key='comparison_fleet_count').set_value(2)
    app.button(key='run_fleet_comparison').click().run()
    assert not app.exception and not app.error
    assert app.session_state.comparison_fleet_run.setup.count == 2
    assert len(app.get('plotly_chart')) == 3
    assert app.get('download_button')[0].proto.label == 'Download comparison CSV'
    start_x = []
    for chart in app.get('plotly_chart')[:2]:
        traces = json.loads(chart.proto.spec)['data']
        markers = next(trace for trace in traces if trace.get('name') == 'Robot')
        start_x.append(dict(zip(markers['text'], markers['x'], strict=True)))
    assert start_x[0] == start_x[1] == {'R01': 1, 'R02': 21}

    app.button(key='comparison_step').click().run()
    assert app.slider(key='comparison_timeline').value == 1
    app.slider(key='comparison_timeline').set_value(4).run()
    app.button(key='comparison_back').click().run()
    assert app.slider(key='comparison_timeline').value == 3
    app.toggle(key='comparison_paths').set_value(False).run()
    assert app.slider(key='comparison_timeline').value == 3
    app.button(key='comparison_restart').click().run()
    assert app.slider(key='comparison_timeline').value == 0

    app.number_input(key='comparison_fleet_count').set_value(3).run()
    assert not app.get('plotly_chart')
    app.button(key='run_fleet_comparison').click().run()
    assert not app.exception and app.session_state.comparison_fleet_run.setup.count == 3


def test_seeded_placements_reproduce_one_shared_assignment_set():
    app = _comparison_app()
    app.button_group(key='comparison_fleet_assignment_source').set_value('Seeded placements').run()
    assert not app.exception
    app.number_input(key='comparison_fleet_count').set_value(4)
    app.number_input(key='comparison_fleet_seed').set_value(17)
    app.button(key='run_fleet_comparison').click().run()
    assert not app.exception and not app.error
    first = app.session_state.comparison_fleet_run
    assert first.setup.seed == 17 and len(first.robots) == 4
    for result in first.results:
        assert result.valid
        assert all(result.measured.plan.paths[robot.id][0] == robot.start for robot in first.robots)
    app.button(key='run_fleet_comparison').click().run()
    assert app.session_state.comparison_fleet_run.robots == first.robots
