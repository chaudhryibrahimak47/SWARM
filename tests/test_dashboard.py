import pandas as pd

from views.dashboard_data import (
    collision_summary, filter_trials, matched_quality, planner_summary, prepare_trials, recent_trials, totals,
)


def _attempt(planner, case, **updates):
    row = {
        'case_id': case, 'planner': planner, 'status': 'Solved', 'solved': 1, 'trial': 1,
        'robots': 10, 'warehouse': 'north', 'family': 'random', 'runtime_ms': 4,
        'peak_python_bytes': 2048, 'expanded': 12, 'sum_of_costs': 50, 'makespan': 8,
        'vertex_conflicts': 0, 'edge_conflicts': 0, 'horizon': 20, 'timeout_seconds': 1,
    }
    return {**row, **updates}


def _prepare(*attempts):
    return prepare_trials([('reference', pd.DataFrame(attempts))])


def test_attempts_keep_failures_and_missing_measurements_distinct():
    frame = _prepare(
        _attempt('Fixed order', 'a'),
        _attempt('Fixed order', 'b', status='Timed out', solved=0, runtime_ms=40,
                 peak_python_bytes=None, vertex_conflicts=None, edge_conflicts=None),
        _attempt('Independent A*', 'a', status='Conflicting independent paths', solved=0, edge_conflicts=2),
    )
    aggregate = totals(frame)
    assert (aggregate.attempts, aggregate.successes, aggregate.timeouts, aggregate.assignments) == (3, 1, 1, 30)
    assert (aggregate.checked, aggregate.collision_free, aggregate.collision_free_rate) == (2, 1, 50)
    planner = planner_summary(frame).set_index('planner').loc['Fixed order']
    assert planner['runtime'] == 22
    assert planner['memory'] == 2
    assert planner['allocations'] == 1
    assert planner['success_rate'] == 50
    collisions = collision_summary(frame).set_index('planner')
    assert collisions.loc['Fixed order', 'checked'] == 1
    assert collisions.loc['Independent A*', 'edge'] == 2
    assert collisions.loc['Independent A*', 'rate'] == 0


def test_solution_quality_requires_same_case_limits_and_valid_solutions():
    frame = _prepare(
        _attempt('Fixed order', 'paired'),
        _attempt('Shortest first', 'paired', sum_of_costs=45),
        _attempt('Fixed order', 'invalid', sum_of_costs=400),
        _attempt('Shortest first', 'invalid', vertex_conflicts=1),
        _attempt('Fixed order', 'different-budget', sum_of_costs=60),
        _attempt('Shortest first', 'different-budget', horizon=50),
        _attempt('Fixed order', 'duplicate'),
        _attempt('Fixed order', 'duplicate'),
        _attempt('Shortest first', 'duplicate'),
        _attempt('Fixed order', 'different-trial'),
        _attempt('Shortest first', 'different-trial', trial=2),
        _attempt('Fixed order', 'missing-measure', sum_of_costs=45),
        _attempt('Shortest first', 'missing-measure', sum_of_costs=None),
    )
    paired = matched_quality(frame, 'sum_of_costs')
    assert paired['case_id'].tolist() == ['paired', 'paired']
    assert paired['sum_of_costs'].tolist() == [50, 45]


def test_filters_intersect_and_recent_rows_follow_import_order_without_dates():
    frame = _prepare(
        _attempt('Fixed order', 'a'), _attempt('Shortest first', 'b', family='even'),
        _attempt('Fixed order', 'c', robots=50), _attempt('Fixed order', 'd', warehouse='south'),
    )
    filtered = filter_trials(frame, ('north',), ('Fixed order',), ('random',), (5, 20))
    assert filtered['case_id'].tolist() == ['a']
    assert recent_trials(frame, 2)['case_id'].tolist() == ['d', 'c']


def test_empty_measurements_are_not_fabricated():
    frame = prepare_trials([])
    aggregate = totals(frame)
    assert aggregate.attempts == 0
    assert aggregate.success_rate is None
    assert aggregate.collision_free_rate is None
    assert aggregate.assignments is None
    assert matched_quality(frame, 'makespan').empty
    assert collision_summary(frame).empty
