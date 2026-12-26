"""Create publication-ready figures from the raw SWARM trial CSVs."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use('Agg')

import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import pandas as pd

COLORS = {'Fixed order': '#2764AA', 'Shortest first': '#DD7300', 'Longest first': '#598A2B',
          'Congestion-aware': '#8338A8', 'Conflict-Based Search': '#222222'}
MARKERS = ('o', 's', '^', 'D', 'P')


def _lines(axis, frame: pd.DataFrame, x: str, y: str) -> None:
    for marker, (name, color) in zip(MARKERS, COLORS.items(), strict=True):
        values = frame[frame['planner'] == name]
        if not values.empty:
            axis.plot(values[x], values[y], label=name, color=color, marker=marker, linewidth=1.45, markersize=4)


def _finish(figure, axes, path: Path) -> None:
    for axis in axes:
        axis.grid(axis='y', color='#c9d0d7', alpha=.7, linewidth=.6)
        axis.spines[['top', 'right']].set_visible(False)
        axis.set_axisbelow(True)
    handles, labels = axes[0].get_legend_handles_labels()
    if handles:
        figure.legend(handles, labels, loc='outside upper center', ncols=min(5, len(handles)), frameon=False)
    figure.savefig(path.with_suffix('.png'), dpi=320, bbox_inches='tight')
    figure.savefig(path.with_suffix('.svg'), bbox_inches='tight')
    plt.close(figure)


def generate_charts(source: Path, output: Path, cbs: Path | None = None) -> None:
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size': 9, 'font.family': 'DejaVu Sans', 'svg.fonttype': 'none'})
    data = pd.read_csv(source)
    fleet = data[data['workload'] == 'warehouse']
    main = fleet[fleet['warehouse'].isin(['warehouse-10-20-10-2-1', 'warehouse-20-40-10-2-2'])]
    aggregate = main.groupby(['robots', 'planner'], as_index=False).agg(
        success=('solved', 'mean'), runtime=('runtime_ms', 'median'), memory=('peak_python_bytes', 'median'),
    )
    aggregate['success'] *= 100
    aggregate['memory'] /= 1024
    figure, axes = plt.subplots(1, 3, figsize=(9, 3.2), layout='constrained')
    for axis, key, label in zip(axes, ('success', 'runtime', 'memory'),
                                ('Solved trials (%)', 'Median elapsed time (ms)', 'Median traced peak (KiB)'), strict=True):
        _lines(axis, aggregate, 'robots', key)
        axis.set_xlabel('Robots')
        populations = sorted(aggregate['robots'].unique())
        axis.set_xscale('log')
        axis.set_xticks(populations, labels=[str(population) for population in populations])
        axis.xaxis.set_minor_locator(NullLocator())
        axis.set_ylabel(label)
        if key != 'success':
            axis.set_yscale('log')
        else:
            axis.set_ylim(-3, 105)
    _finish(figure, axes, output / 'warehouse_scalability')

    figure, axes = plt.subplots(1, 2, figsize=(7.8, 3.1), layout='constrained')
    for axis, workload, x, label in zip(axes, ('obstacle-density', 'congestion'),
                                        ('obstacle_density', 'condition'), ('Blocked cells (%)', 'Obstacle arrangement'), strict=True):
        subset = data[data['workload'] == workload]
        summary = subset.groupby([x, 'planner'], as_index=False).agg(runtime=('runtime_ms', 'median'))
        if x == 'obstacle_density':
            summary[x] *= 100
        _lines(axis, summary, x, 'runtime')
        axis.set_xlabel(label)
        axis.set_ylabel('Median elapsed time (ms)')
    _finish(figure, axes, output / 'controlled_layouts')

    if cbs is not None and cbs.is_file():
        rows = pd.read_csv(cbs)
        solved = rows[rows['solved'] == 1]
        keys = ['case_id', 'trial']
        reference = solved[solved['planner'] == 'Conflict-Based Search'][keys + ['sum_of_costs']]
        paired = solved.merge(reference.rename(columns={'sum_of_costs': 'cbs_cost'}), on=keys)
        paired['gap'] = 100 * (paired['sum_of_costs'] - paired['cbs_cost']) / paired['cbs_cost'].clip(lower=1)
        elapsed = rows.groupby(['robots', 'planner'], as_index=False).agg(runtime=('runtime_ms', 'median'))
        quality = paired.groupby(['robots', 'planner'], as_index=False).agg(gap=('gap', 'median'))
        figure, axes = plt.subplots(1, 2, figsize=(7.8, 3.1), layout='constrained')
        _lines(axes[0], elapsed, 'robots', 'runtime')
        _lines(axes[1], quality, 'robots', 'gap')
        axes[0].set_yscale('log')
        axes[0].set_ylabel('Median elapsed time (ms)')
        axes[1].set_ylabel('Median cost above CBS (%)')
        for axis in axes:
            axis.set_xlabel('Robots')
            axis.set_xticks(sorted(rows['robots'].unique()))
        _finish(figure, axes, output / 'small_cbs')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('results/mapf_trials.csv'))
    parser.add_argument('--cbs', type=Path, default=Path('results/cbs_trials.csv'))
    parser.add_argument('--output', type=Path, default=Path('results/figures'))
    options = parser.parse_args()
    generate_charts(options.source, options.output, options.cbs)


if __name__ == '__main__':
    main()
