"""Render a warehouse's cells and selected scenario endpoints."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
import plotly.graph_objects as go
from visualizations.theme import BLUE, BORDER, INK, MUTED, style_chart

if TYPE_CHECKING:
    from core.robot import Position
    from core.scenario import ScenarioEntry
    from core.warehouse import Warehouse


PANEL_COLOR = "#ffffff"
AISLE_COLOR = "#edf5ff"
OBSTACLE_COLOR = "#8fc0ee"
AXIS_COLOR = MUTED
EXPLORED_COLOR = "#c4dcff"
PLOT_CONFIG = {"displaylogo": False, "scrollZoom": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def robot_color(robot_id: int) -> str:
    first = ('#0065CE', '#9B28A8', '#168044', '#A75406', '#CC234B')
    if 1 <= robot_id <= len(first):
        return first[robot_id - 1]
    return f"hsl({(205 + 137.508 * (robot_id - 1)) % 360:.1f}, 72%, 36%)"


def endpoint_trace(
    entries: Sequence[ScenarioEntry], *, is_goal: bool, show_labels: bool, focused_robot: int | None = None,
) -> go.Scatter:
    role = "Goal" if is_goal else "Start"
    positions = [entry.robot.goal if is_goal else entry.robot.start for entry in entries]
    labels = [f"R{entry.robot.id:02d}" for entry in entries]
    # A fixed hue progression keeps each robot's color consistent between views.
    colors = [robot_color(entry.robot.id) for entry in entries]
    return go.Scatter(
        name=role,
        x=[position[0] for position in positions],
        y=[position[1] for position in positions],
        mode="markers+text" if show_labels else "markers",
        text=labels,
        customdata=[entry.robot.id for entry in entries],
        textposition="bottom center" if is_goal else "top center",
        textfont={"color": INK, "size": 12},
        marker={
            "color": colors,
            "symbol": "diamond-open" if is_goal else "circle",
            "size": [(17 if is_goal else 13) if entry.robot.id == focused_robot else (13 if is_goal else 8)
                     for entry in entries],
            "opacity": [1 if focused_robot is None or entry.robot.id == focused_robot else .35 for entry in entries],
            "line": {"color": PANEL_COLOR, "width": 1.5 if is_goal else 1},
        },
        hovertemplate=f"<b>%{{text}} · {role}</b><br>Cell (%{{x}}, %{{y}})<extra></extra>",
    )


def warehouse_figure(
    warehouse: Warehouse,
    entries: Sequence[ScenarioEntry],
    *,
    show_starts: bool = True,
    show_goals: bool = True,
    show_labels: bool = False,
    path: Sequence[Position] = (),
    explored: Sequence[Position] = (),
    route_color: str = BLUE,
    focused_robot: int | None = None,
) -> go.Figure:
    """Draw the warehouse, optional explored cells, route, and endpoint markers."""
    cell_gap = 1 if max(warehouse.width, warehouse.height) <= 32 else 0
    cells = warehouse.grid.astype(np.uint8)
    if explored:
        x, y = np.asarray(explored, dtype=np.intp).T
        cells[y, x] = 2
    figure = go.Figure(
        go.Heatmap(
            z=cells,
            x0=0,
            dx=1,
            y0=0,
            dy=1,
            zmin=0,
            zmax=2,
            colorscale=[(0, OBSTACLE_COLOR), (0.5, AISLE_COLOR), (1, EXPLORED_COLOR)],
            showscale=False,
            xgap=cell_gap,
            ygap=cell_gap,
            hovertemplate="Cell (%{x}, %{y})<extra></extra>",
        )
    )
    if len(path) > 1:
        figure.add_trace(go.Scatter(
            x=[x for x, _ in path], y=[y for _, y in path], mode="lines", name="Route",
            line={"color": route_color, "width": 3}, hoverinfo="skip",
        ))
    if entries and show_starts:
        figure.add_trace(endpoint_trace(entries, is_goal=False, show_labels=show_labels, focused_robot=focused_robot))
    if entries and show_goals:
        figure.add_trace(endpoint_trace(entries, is_goal=True, show_labels=show_labels, focused_robot=focused_robot))

    style_chart(figure)
    figure.update_layout(
        margin={"l": 31, "r": 12, "t": 12, "b": 48},
        paper_bgcolor=PANEL_COLOR,
        plot_bgcolor=PANEL_COLOR,
        legend={"orientation": "h", "x": 0, "y": -0.12, "yanchor": "top"},
        dragmode="pan",
        hovermode="closest",
        clickmode="event+select",
        uirevision=f"{warehouse.name}:{warehouse.width}x{warehouse.height}",
    )
    axis_style = {
        "constrain": "domain",
        "showgrid": False,
        "zeroline": False,
        "tickformat": "d",
        "tickfont": {"color": AXIS_COLOR},
        "gridcolor": BORDER,
    }
    figure.update_xaxes(range=[-0.5, warehouse.width - 0.5], nticks=10, **axis_style)
    figure.update_yaxes(
        range=[warehouse.height - 0.5, -0.5],
        nticks=7,
        scaleanchor="x",
        scaleratio=1,
        **axis_style,
    )
    return figure
