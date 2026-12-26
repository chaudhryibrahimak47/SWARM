"""Compact Plotly rendering for synchronized warehouse playback."""

from collections.abc import Sequence

import numpy as np
import plotly.graph_objects as go

from core.conflict_detection import Conflict, Path
from core.robot import Robot
from core.scenario import ScenarioEntry
from core.simulator import cell_visits, frame_at
from core.warehouse import Warehouse
from visualizations.warehouse import PANEL_COLOR, endpoint_trace, robot_color, warehouse_figure
from visualizations.theme import RED


def fleet_figure(
    warehouse: Warehouse, robots: Sequence[Robot], paths: dict[int, Path], tick: int, *,
    show_paths: bool = False, show_congestion: bool = False, show_labels: bool = False,
    collisions: Sequence[Conflict] = (), webgl: bool = True, focused_robot: int | None = None,
    show_intersections: bool = False,
) -> go.Figure:
    entries = tuple(ScenarioEntry(robot, 0, 0.0) for robot in robots)
    figure = warehouse_figure(warehouse, ())
    if show_intersections:
        floor = warehouse.grid
        junction = np.zeros(floor.shape, dtype=bool)
        junction[1:-1, 1:-1] = floor[1:-1, 1:-1] & floor[:-2, 1:-1] & floor[2:, 1:-1] & floor[1:-1, :-2] & floor[1:-1, 2:]
        y, x = np.nonzero(junction)
        if len(x):
            figure.add_trace(go.Scattergl(
                x=x, y=y, mode='markers', name='Four-way intersections', marker={'size': 4, 'color': '#7496bf'},
                hovertemplate='Four-way intersection (%{x}, %{y})<extra></extra>',
            ))
    if show_congestion and paths:
        visits = np.zeros(warehouse.grid.shape, dtype=np.float32)
        visits[:] = np.nan
        for (x, y), count in cell_visits(paths, tick).items():
            visits[y, x] = count
        figure.add_trace(go.Heatmap(
            z=visits, colorscale=[[0, 'rgba(15,105,143,0.25)'], [1, 'rgba(255,180,72,0.8)']],
            zmin=1, zmax=max(2, int(np.nanmax(visits))), showscale=False, name='Visits',
            hovertemplate='Cell (%{x}, %{y})<br>%{z:.0f} route visits<extra></extra>',
        ))
    if show_paths or focused_robot is not None:
        for robot, path in paths.items():
            if len(path) < 2 or (not show_paths and robot != focused_robot):
                continue
            x, y = zip(*path)
            figure.add_trace(go.Scatter(
                x=x, y=y, mode='lines', line={'color': robot_color(robot), 'width': 3 if robot == focused_robot else 2},
                opacity=.85 if robot == focused_robot else .56 if focused_robot is None else .24,
                hoverinfo='skip', showlegend=False,
            ))
    figure.add_trace(endpoint_trace(entries, is_goal=False, show_labels=False, focused_robot=focused_robot))
    figure.add_trace(endpoint_trace(entries, is_goal=True, show_labels=False, focused_robot=focused_robot))
    if paths:
        frames = frame_at(paths, tick)
        robot_trace = go.Scattergl if webgl else go.Scatter
        trace_options = {} if webgl else {'cliponaxis': False}
        figure.add_trace(robot_trace(
            x=[frame.position[0] for frame in frames], y=[frame.position[1] for frame in frames],
            text=[f'R{frame.robot:02d}' for frame in frames],
            customdata=[frame.state for frame in frames],
            mode='markers+text' if show_labels else 'markers', textposition='top center', name='Robot',
            marker={'size': [17 if frame.robot == focused_robot else 12 for frame in frames],
                    'color': [robot_color(frame.robot) for frame in frames],
                    'opacity': [1 if focused_robot is None or frame.robot == focused_robot else .43 for frame in frames],
                    'line': {'color': PANEL_COLOR, 'width': 2}},
            hovertemplate='%{text} · %{customdata}<br>Cell (%{x}, %{y})<extra></extra>',
            **trace_options,
        ))
    active = {cell for collision in collisions if collision.tick == tick
              for cell in (collision.cell, collision.previous) if cell is not None}
    if active:
        x, y = zip(*sorted(active))
        figure.add_trace(go.Scatter(
            x=x, y=y, mode='markers', name='Conflict', marker={'size': 25, 'symbol': 'x', 'color': RED},
            hovertemplate='Conflict at (%{x}, %{y})<extra></extra>',
        ))
    return figure
