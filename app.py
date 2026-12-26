"""SWARM's warehouse robotics workspace."""

from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
import streamlit as st

from core.scenario import Scenario, ScenarioEntry, read_scenario
from core.warehouse import Warehouse, read_map
from dataset.archives import extract_archives
from dataset.catalog import (
    DATASET_ROOT,
    SCENARIO_FAMILIES,
    WAREHOUSE_NAMES,
    map_path,
    scenario_numbers,
    scenario_path,
)
from views.single_agent import show_single_agent_comparison
from views.branding import pause_comparison, show_navigation
from views.dataset_gallery import show_gallery
from views.fleet_compare import show_fleet_comparison
from views.live import show_live
from views.project import show_about, show_overview
from views.ui import page_header
from visualizations.warehouse import PLOT_CONFIG, warehouse_figure


@st.cache_resource(show_spinner="Preparing the warehouse dataset…")
def _prepare_benchmark_dataset() -> None:
    """Extract the bundled benchmarks on the first run of a fresh checkout."""
    if all(
        map_path(layout).is_file() and all(scenario_numbers(layout, family) for family in SCENARIO_FAMILIES)
        for layout in WAREHOUSE_NAMES
    ):
        return
    extract_archives()


@st.cache_resource(max_entries=12)
def _load_warehouse(path: Path, modified_ns: int) -> Warehouse:
    """Cache immutable input by path and modification time."""
    return read_map(path)


@st.cache_resource(max_entries=32)
def _load_scenario(path: Path, modified_ns: int, layout: Path, layout_modified_ns: int) -> Scenario:
    return read_scenario(path, _load_warehouse(layout, layout_modified_ns))


def _benchmark_files() -> tuple[Path, Path]:
    layout = st.sidebar.selectbox("Warehouse layout", WAREHOUSE_NAMES, key="benchmark_layout", persist_state="session")
    family = st.sidebar.radio(
        "Scenario family", SCENARIO_FAMILIES, format_func=str.title, horizontal=True, key="family", persist_state="session"
    )
    numbers = scenario_numbers(layout, family)
    if not numbers:
        raise FileNotFoundError(f"No {family} scenarios found for {layout}.")
    number = st.sidebar.selectbox("Scenario number", numbers, key="scenario_number", persist_state="session")
    return map_path(layout), scenario_path(layout, family, number)


def _custom_files() -> tuple[Path, Path]:
    maps = sorted(
        path for path in (DATASET_ROOT / "custom").glob("*.map")
        if path.is_file() and path.with_suffix(".scen").is_file()
    )
    if not maps:
        raise FileNotFoundError("Add a matching .map and .scen pair to dataset/custom.")
    selected = st.sidebar.selectbox("Custom layout", maps, format_func=lambda path: path.stem,
                                    key="custom_layout", persist_state="session")
    return selected, selected.with_suffix(".scen")


def _assignment_table(entries: tuple[ScenarioEntry, ...]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Robot": [f"R{entry.robot.id:02d}" for entry in entries],
            "Start (x, y)": [str(entry.robot.start) for entry in entries],
            "Goal (x, y)": [str(entry.robot.goal) for entry in entries],
            "Bucket": [entry.bucket for entry in entries],
            "Source distance": [entry.reference_distance for entry in entries],
        }
    )


def main() -> None:
    st.set_page_config(page_title="SWARM | Warehouse Robotics", layout="wide")
    view = show_navigation()
    try:
        _prepare_benchmark_dataset()
    except (OSError, BadZipFile, ValueError) as error:
        st.warning(f"Unable to prepare the Moving AI dataset. {error}")
    if view == "Overview dashboard":
        show_overview()
        return
    if view == "About the algorithms":
        show_about()
        return
    if view == "Experimental analysis":
        from views.analysis import show_analysis

        show_analysis()
        return
    if view == "Dataset explorer":
        page_header("Warehouse explorer", "Browse the Moving AI layouts and inspect individual robot assignments.")
    if view == "Algorithm comparison":
        page_header("Algorithm comparison", "Measure searches and fleet planners on the same warehouse assignments.")
        mode = st.segmented_control(
            "Comparison mode", ("Single-Agent Comparison", "Multi-Agent Comparison"),
            default="Single-Agent Comparison", required=True, key="comparison_mode", width="stretch",
            on_change=pause_comparison, persist_state="session",
        )

    st.sidebar.divider()
    st.sidebar.header("Scenario setup", anchor=False)
    source = st.sidebar.radio("Data source", ("Moving AI", "Custom"), horizontal=True,
                              key="data_source", persist_state="session")
    try:
        layout_file, scenario_file = _benchmark_files() if source == "Moving AI" else _custom_files()
        layout_modified_ns = layout_file.stat().st_mtime_ns
        scenario_modified_ns = scenario_file.stat().st_mtime_ns
        warehouse = _load_warehouse(layout_file, layout_modified_ns)
        scenario = _load_scenario(scenario_file, scenario_modified_ns, layout_file, layout_modified_ns)
    except FileNotFoundError as error:
        st.error(str(error))
        if source == "Moving AI":
            st.code("python -m dataset.archives", language="powershell")
        return
    except (OSError, ValueError) as error:
        st.error(f"Unable to load this dataset. {error}")
        return

    input_version = (layout_file, layout_modified_ns, scenario_file, scenario_modified_ns)
    if view == "Algorithm comparison":
        if mode == "Single-Agent Comparison":
            show_single_agent_comparison(warehouse, scenario.entries, scenario_file.stem, input_version)
        else:
            show_fleet_comparison(warehouse, scenario, input_version)
        return
    if view == "Live simulation":
        show_live(warehouse, scenario, input_version)
        return

    show_gallery(warehouse.name)
    available = len(scenario.entries)
    count = st.sidebar.number_input(
        "Robots", min_value=1, max_value=available, value=min(12, available), step=1, key="robot_count",
        help="Selects the first N rows in the original scenario order.",
        persist_state="session",
    )
    st.sidebar.caption(f"{available:,} assignments in this scenario")
    st.sidebar.divider()
    st.sidebar.subheader("Map overlays", anchor=False)
    show_starts = st.sidebar.toggle("Start markers", value=True, key="show_starts", persist_state="session")
    show_goals = st.sidebar.toggle("Goal markers", value=True, key="show_goals", persist_state="session")
    show_labels = st.sidebar.toggle("Robot IDs", key="show_labels", persist_state="session")
    try:
        entries = scenario.select(count)
    except ValueError as error:
        st.error(str(error))
        return

    floor_count = int(warehouse.grid.sum())
    grid, floor, blocked, robots = st.container(key="warehouse_summary").columns(4)
    grid.metric("Grid size", f"{warehouse.width} × {warehouse.height}", border=True)
    floor.metric("Traversable cells", f"{floor_count:,}", border=True)
    blocked.metric("Blocked cells", f"{warehouse.grid.size - floor_count:,}", border=True)
    robots.metric("Selected robots", f"{len(entries):,}", border=True)

    with st.container(border=True, key='surface_dataset_floor'):
        st.subheader("Warehouse floor", anchor=False)
        st.caption(f"`{scenario_file.stem}` · Drag to pan, scroll to zoom, and hover to inspect coordinates.")
        assignments = {entry.robot.id: entry.robot for entry in entries}
        if st.session_state.get('focused_assignment') not in assignments:
            st.session_state.focused_assignment = None
        focus = st.selectbox('Inspect assignment', (None, *assignments), key='focused_assignment',
                             placeholder='All selected assignments',
                             format_func=lambda robot: f'R{robot:02d}' if robot else 'All selected assignments')
        if focus is not None:
            robot = assignments[focus]
            st.caption(f'R{focus:02d} · Start {robot.start} · Goal {robot.goal}')
        figure = warehouse_figure(
            warehouse, entries, show_starts=show_starts, show_goals=show_goals, show_labels=show_labels,
            focused_robot=focus,
        )

        def inspect_endpoint() -> None:
            points = st.session_state.warehouse_plot.selection.points
            if points and points[0].get('customdata') in assignments:
                st.session_state.focused_assignment = points[0]['customdata']

        st.container(height=470, border=False, key="warehouse_canvas").plotly_chart(
            figure, theme=None, width="stretch", height="stretch", key="warehouse_plot",
            config=PLOT_CONFIG, on_select=inspect_endpoint, selection_mode='points',
        )

    st.subheader("Robot assignments", anchor=False)
    source_note = (
        "Source distances use the Moving AI movement model with diagonal steps."
        if source == "Moving AI"
        else "Source distances come from the paired custom scenario file."
    )
    st.caption(f"Coordinates start at (0, 0) in the top-left. {source_note}")
    st.dataframe(
        _assignment_table(entries),
        hide_index=True,
        column_config={"Source distance": st.column_config.NumberColumn(format="%.2f")},
    )
    if source == "Moving AI":
        st.caption("[Moving AI MAPF benchmark](https://movingai.com/benchmarks/mapf/index.html)")


if __name__ == "__main__":
    main()
