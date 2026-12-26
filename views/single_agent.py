"""Interactive unit-cost route and performance comparison."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.scenario import ScenarioEntry
from core.warehouse import Warehouse
from experiments.single_agent import DEFAULT_TRIALS, Measurement, compare_single_agent
from visualizations.theme import AMBER, BLUE, CYAN, style_chart
from visualizations.warehouse import PLOT_CONFIG, warehouse_figure

_COLORS = {"BFS": AMBER, "Dijkstra": BLUE, "A*": CYAN}
_METRICS = {
    "Search effort": ("Nodes expanded", ".0f"),
    "Runtime": ("Median runtime (ms)", ".3f"),
    "Memory": ("Peak Python allocation (KiB)", ".2f"),
}
_ROUTE_PLOT_CONFIG = {
    **PLOT_CONFIG,
    "modeBarButtonsToRemove": [
        *PLOT_CONFIG["modeBarButtonsToRemove"], "toImage", "autoScale2d", "zoom2d", "pan2d", "zoomIn2d", "zoomOut2d",
    ],
}


def _results_table(measurements: tuple[Measurement, ...]) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "Algorithm": item.algorithm,
            "Outcome": item.status,
            "Route length (moves)": item.result.cost,
            "Nodes expanded": item.result.nodes_expanded,
            "Median runtime (ms)": item.median_runtime_ns / 1_000_000,
            "Peak Python allocation (KiB)": item.peak_python_bytes / 1024,
        }
        for item in measurements
    ])


def _metric_chart(table: pd.DataFrame, column: str, number_format: str, focused: str | None) -> go.Figure:
    names = table["Algorithm"].tolist()
    figure = go.Figure(go.Bar(
        x=table[column], y=names, orientation="h", marker_color=[_COLORS[name] for name in names],
        marker_opacity=[1 if focused in (None, name) else .42 for name in names],
        hovertemplate=f"%{{y}}<br>{column} %{{x:{number_format}}}<extra></extra>",
    ))
    style_chart(figure, height=220)
    figure.update_layout(
        margin={"l": 72, "r": 20, "t": 10, "b": 52}, clickmode="event+select",
        xaxis={"title": column, "rangemode": "tozero", "fixedrange": True},
        yaxis={"autorange": "reversed", "fixedrange": True},
    )
    return figure


def show_single_agent_comparison(
    warehouse: Warehouse,
    entries: tuple[ScenarioEntry, ...],
    scenario_name: str,
    input_version: tuple[Path, int, Path, int],
) -> None:
    st.write("Run BFS, Dijkstra, and A* on the same assignment with four-directional, unit-cost moves.")

    def assignment_label(index: int) -> str:
        robot = entries[index].robot
        return f"R{robot.id:02d} · {robot.start} → {robot.goal}"

    with st.container(border=True, key='surface_single_setup'):
        st.caption(f"`{scenario_name}` · {warehouse.width} × {warehouse.height} grid")
        selection, action = st.columns((3, 1), vertical_alignment="bottom")
        row = selection.selectbox(
            "Robot assignment", range(len(entries)), key="comparison_assignment",
            format_func=assignment_label, persist_state="session",
        )
        case = (*input_version, row)
        if action.button("Run comparison", type="primary", key="run_comparison"):
            with st.spinner("Running and validating the three searches…"):
                try:
                    measurements = compare_single_agent(warehouse, entries[row].robot)
                except (RuntimeError, ValueError) as error:
                    st.error(str(error))
                    return
            st.session_state.single_agent_run = case, measurements

    active_case, measurements = st.session_state.get("single_agent_run", (None, ()))
    if active_case != case:
        return

    result = measurements[0].result
    if result.path is None:
        st.info("The searches exhausted all reachable cells. This goal is unreachable from the selected start.")
    else:
        suffix = "move" if result.cost == 1 else "moves"
        st.success(f"All three searches returned valid routes of {result.cost} {suffix}.")

    st.subheader("Routes", anchor=False)
    overlay, focus = st.columns((1, 1))
    show_explored = overlay.toggle("Show explored cells", value=True, key="comparison_explored", persist_state="session")
    focused = focus.selectbox('Focus on an algorithm', (None, *_COLORS), key='single_route_focus',
                              format_func=lambda name: name or 'All algorithms', persist_state='session')
    legend = "Circles mark starts and diamonds mark goals."
    st.caption(f"{legend} Tinted cells show search coverage." if show_explored else legend)
    visible = tuple(item for item in measurements if focused is None or focused == item.algorithm)
    for column, measurement in zip(st.columns(len(visible)), visible, strict=True):
        with column.container(border=True, key=f'surface_single_{measurement.algorithm}'):
            st.markdown(f"**{measurement.algorithm}**")
            st.caption(f"{measurement.result.nodes_expanded:,} nodes expanded")
            figure = warehouse_figure(
                warehouse, (entries[row],), path=measurement.result.path or (),
                explored=measurement.result.explored if show_explored else (),
                route_color=_COLORS[measurement.algorithm],
            )
            figure.update_layout(
                height=308 if focused else 192, showlegend=False, margin={"l": 8, "r": 8, "t": 8, "b": 8},
                xaxis_showticklabels=False, yaxis_showticklabels=False,
            )
            st.plotly_chart(figure, theme=None, config=_ROUTE_PLOT_CONFIG, key=f"route_{measurement.algorithm}")

    st.subheader("Search measurements", anchor=False)
    st.caption(f"Runtime is the median of {DEFAULT_TRIALS} trials. Peak Python allocation uses a separate run.")
    table = _results_table(measurements)
    with st.container(border=True, key='surface_single_measurements'):
        metric = st.segmented_control("Measure", tuple(_METRICS), default="Search effort", key="comparison_metric",
                                      persist_state="session")
        column, number_format = _METRICS[metric or "Search effort"]
        def focus_algorithm() -> None:
            points = st.session_state.search_measurements.selection.points
            if points and points[0].get('y') in _COLORS:
                st.session_state.single_route_focus = points[0]['y']

        st.plotly_chart(
            _metric_chart(table, column, number_format, focused), theme=None,
            config={"displayModeBar": False}, key="search_measurements", on_select=focus_algorithm,
            selection_mode='points',
        )
    st.dataframe(
        table, hide_index=True, column_config={
            "Median runtime (ms)": st.column_config.NumberColumn(format="%.3f"),
            "Peak Python allocation (KiB)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.download_button('Download search CSV', table.to_csv(index=False), 'swarm-search-comparison.csv', 'text/csv',
                       key='single_comparison_download', on_click='ignore', icon=':material/download:')
