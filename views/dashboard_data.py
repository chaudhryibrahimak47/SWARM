"""Prepare recorded warehouse trials for the Overview Dashboard."""

from collections.abc import Iterable
from dataclasses import dataclass

import pandas as pd

from core.planning import Status

_LABELS = ('case_id', 'warehouse', 'family', 'planner', 'status', 'recorded_at')
_NUMERIC = (
    'trial', 'robots', 'horizon', 'timeout_seconds', 'runtime_ms', 'solved', 'timed_out',
    'peak_python_bytes', 'expanded', 'distance', 'sum_of_costs', 'makespan',
    'vertex_conflicts', 'edge_conflicts',
)
_PAIR = ['source', 'case_id', 'trial', 'horizon', 'timeout_seconds']


@dataclass(frozen=True, slots=True)
class TrialTotals:
    attempts: int
    successes: int
    timeouts: int
    assignments: int | None
    checked: int
    collision_free: int

    @property
    def success_rate(self) -> float | None:
        return 100 * self.successes / self.attempts if self.attempts else None

    @property
    def collision_free_rate(self) -> float | None:
        return 100 * self.collision_free / self.checked if self.checked else None


def prepare_trials(tables: Iterable[tuple[str, pd.DataFrame]]) -> pd.DataFrame:
    """Keep source order and mark validity without substituting missing measurements."""
    selected = [table.reindex(columns=[*_LABELS, *_NUMERIC]).assign(source=source) for source, table in tables]
    if not selected:
        selected = [pd.DataFrame(columns=[*_LABELS, *_NUMERIC, 'source'])]
    frame = pd.concat(selected, ignore_index=True).dropna(subset=['planner']).copy()
    for column in _NUMERIC:
        values = pd.to_numeric(frame[column], errors='coerce')
        frame[column] = values.where(values.ge(0) & values.lt(float('inf')))
    vertex, edge = frame['vertex_conflicts'], frame['edge_conflicts']
    frame['checked'] = vertex.notna() & edge.notna()
    frame['collision_free'] = vertex.eq(0) & edge.eq(0)
    frame['timeout'] = frame['timed_out'].eq(1) | frame['status'].eq(Status.TIMEOUT)
    # The runner records Solved only for independently validated plans. A positive
    # conflict count contradicts that result even when one conflict metric is missing.
    frame['valid'] = frame['solved'].eq(1) & frame['status'].eq(Status.SOLVED) & ~frame['timeout'] & ~(vertex.gt(0) | edge.gt(0))
    return frame


def totals(frame: pd.DataFrame) -> TrialTotals:
    assignments = frame['robots'].sum(min_count=1)
    return TrialTotals(
        len(frame), int(frame['valid'].sum()), int(frame['timeout'].sum()),
        None if pd.isna(assignments) else int(assignments),
        int(frame['checked'].sum()), int(frame['collision_free'].sum()),
    )


def filter_trials(
    frame: pd.DataFrame, warehouses: tuple[str, ...], planners: tuple[str, ...],
    families: tuple[str, ...], population: tuple[int, int] | None,
) -> pd.DataFrame:
    """Apply the intersection of the active dashboard filters."""
    matches = pd.Series(True, index=frame.index)
    for column, selection in (('warehouse', warehouses), ('planner', planners), ('family', families)):
        if selection:
            matches &= frame[column].isin(selection)
    if population is not None:
        matches &= frame['robots'].between(*population)
    return frame.loc[matches]


def planner_summary(frame: pd.DataFrame) -> pd.DataFrame:
    """Compare performance across attempts and allocations where measured."""
    summary = frame.groupby('planner').agg(
        attempts=('planner', 'size'), successes=('valid', 'sum'), timeouts=('timeout', 'sum'),
        runtime=('runtime_ms', 'median'), nodes=('expanded', 'median'), memory=('peak_python_bytes', 'median'),
        allocations=('peak_python_bytes', 'count'),
    )
    summary['success_rate'] = 100 * summary['successes'] / summary['attempts']
    summary['memory'] /= 1024
    return summary.reset_index()


def fleet_scaling(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.groupby(['robots', 'planner'], as_index=False).agg(
        runtime=('runtime_ms', 'median'), attempts=('runtime_ms', 'count'),
    ).dropna(subset=['runtime'])


def matched_quality(frame: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Select valid, complete pairs with exactly one trial from each included planner."""
    planners = frame['planner'].nunique()
    candidates = frame.loc[frame['valid'] & frame[measure].notna()].dropna(subset=['case_id', 'trial'])
    pairs = candidates.groupby(_PAIR, dropna=False)['planner']
    full = pairs.transform('size').eq(planners) & pairs.transform('nunique').eq(planners)
    return candidates.loc[full]


def collision_summary(frame: pd.DataFrame) -> pd.DataFrame:
    """Summarize only trajectories with both recorded conflict counts."""
    inspected = frame.loc[frame['checked']]
    summary = inspected.groupby('planner', as_index=False).agg(
        checked=('checked', 'size'), collision_free=('collision_free', 'sum'),
        vertex=('vertex_conflicts', 'sum'), edge=('edge_conflicts', 'sum'),
    )
    summary['rate'] = 100 * summary['collision_free'] / summary['checked']
    return summary


def recent_trials(frame: pd.DataFrame, count: int = 6) -> pd.DataFrame:
    """Show newest timestamps when available, otherwise the end of import order."""
    dates = pd.to_datetime(frame['recorded_at'], format='mixed', errors='coerce', utc=True)
    if dates.notna().any():
        timed = frame.assign(recorded_at=dates).sort_values('recorded_at', ascending=False, na_position='last', kind='stable')
        return timed.head(count)
    return frame.tail(count).iloc[::-1]
