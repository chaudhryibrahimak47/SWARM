"""Smoke-test the Streamlit entry point against extracted and custom inputs."""

import json
from base64 import b64decode
from pathlib import Path
from xml.etree import ElementTree

from streamlit.testing.v1 import AppTest

from algorithms.prioritized_planning import Strategy
from dataset.catalog import WAREHOUSE_NAMES

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_benchmark_map_and_controls() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_dataset').click().run()

    assert not app.exception
    assert not app.error
    assert [metric.value for metric in app.metric] == ["161 × 63", "5,699", "4,444", "12"]
    assert list(app.dataframe[0].value["Robot"]) == [f"R{id_:02d}" for id_ in range(1, 13)]

    app.selectbox(key="benchmark_layout").select(WAREHOUSE_NAMES[-1])
    app.radio(key="family").set_value("even").run()
    app.selectbox(key="scenario_number").select(25).run()
    app.number_input(key="robot_count").set_value(100)
    app.toggle(key="show_starts").set_value(False)
    app.toggle(key="show_labels").set_value(True).run()

    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "340 × 164"
    assert app.metric[-1].value == "100"
    heatmap, goals = _plot(app)["data"]
    assert heatmap["type"] == "heatmap"
    assert goals["name"] == "Goal"
    assert len(goals["x"]) == 100
    assert goals["mode"] == "markers+text"


def test_custom_layout() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_dataset').click().run()
    app.radio(key="data_source").set_value("Custom").run()
    app.number_input(key="robot_count").set_value(3).run()

    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "24 × 14"
    assert app.metric[-1].value == "3"
    assert list(app.dataframe[0].value["Start (x, y)"]) == ["(1, 1)", "(21, 2)", "(2, 5)"]
    layout = _plot(app)["layout"]
    assert layout["yaxis"]["range"] == [13.5, -0.5]
    assert layout["yaxis"]["scaleanchor"] == "x"


def test_compare_routes_and_clear_stale_results() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_comparison').click().run()
    app.button(key="run_comparison").click().run()

    assert not app.exception
    assert not app.error
    table = app.dataframe[0].value
    assert list(table["Algorithm"]) == ["BFS", "Dijkstra", "A*"]
    assert list(table["Outcome"]) == ["Solved"] * 3
    assert list(table["Route length (moves)"]) == [174] * 3
    assert len(app.get("plotly_chart")) == 4
    assert [trace["name"] for trace in _plot(app)["data"][1:]] == ["Route", "Start", "Goal"]

    app.toggle(key="comparison_explored").set_value(False).run()
    assert app.dataframe[0].value.equals(table)

    app.radio(key="data_source").set_value("Custom").run()
    assert not app.dataframe
    app.selectbox(key="comparison_assignment").select(7).run()
    app.button(key="run_comparison").click().run()
    assert not app.exception
    assert list(app.dataframe[0].value["Route length (moves)"]) == [0] * 3


def _plot(app: AppTest) -> dict:
    return json.loads(app.get("plotly_chart")[0].proto.spec)


def test_fleet_plan_step_seek_and_reset() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_live').click().run()
    app.radio(key='data_source').set_value('Custom').run()
    app.number_input(key='fleet_count').set_value(3).run()
    app.button(key='plan_fleet').click().run()
    assert not app.exception
    assert app.success and 'collision-free' in app.success[0].value
    app.button(key='fleet_step').click().run()
    assert not app.exception
    assert app.slider(key='fleet_timeline').value == 1
    app.slider(key='fleet_timeline').set_value(6).run()
    assert app.slider(key='fleet_timeline').value == 6
    planned = app.session_state.fleet_run
    app.button(key='nav_overview').click().run()
    app.button(key='nav_live').click().run()
    assert app.session_state.fleet_run == planned
    assert app.number_input(key='fleet_count').value == 3
    assert app.slider(key='fleet_timeline').value == 6
    app.button(key='fleet_reset').click().run()
    assert app.slider(key='fleet_timeline').value == 0


def test_edited_floor_distinguishes_uncoordinated_edge_swap() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_live').click().run()
    app.selectbox(key='fleet_strategy').select(Strategy.INDEPENDENT)
    app.toggle(key='fleet_edit').set_value(True)
    app.text_area(key='fleet_floor_text').set_value('...')
    app.text_area(key='fleet_assignment_text').set_value('0,0,1,0\n1,0,0,0').run()
    app.button(key='plan_fleet').click().run()
    assert not app.exception
    assert 'Conflicting independent paths' in app.warning[0].value
    app.button(key='fleet_step').click().run()
    assert any('1 conflict event at this tick' in error.value for error in app.error)
    assert any(trace.get('name') == 'Conflict' for trace in _plot(app)['data'])


def test_overview_and_experimental_workspaces() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    assert not app.exception and app.session_state.workspace == 'Overview dashboard'
    assert app.button(key='nav_overview').proto.type == 'primary'
    app.button(key='nav_analysis').click().run()
    assert not app.exception and app.title[0].value == 'Experimental analysis'
    app.run()
    assert app.button(key='nav_analysis').proto.type == 'primary'
    assert app.button(key='nav_overview').proto.type == 'secondary'
    app.button(key='nav_about').click().run()
    assert app.title[0].value == 'About the algorithms'
    app.button(key='nav_overview').click().run()
    app.button(key='hero_comparison').click().run()
    assert app.title[0].value == 'Algorithm comparison'
    app.button(key='nav_overview').click().run()
    app.button(key='hero_simulation').click().run()
    assert app.title[0].value == 'Live warehouse simulation'


def test_dark_logo_embeds_the_original_png() -> None:
    asset = ElementTree.parse(APP_PATH.parent / 'static' / 'swarm-dark.svg').getroot()
    original = asset.find('.//{http://www.w3.org/2000/svg}image').attrib['href']
    assert b64decode(original.split(',', 1)[1]) == (APP_PATH.parent / 'SWARM Logo.png').read_bytes()


def test_compact_sidebar_preserves_live_plan_and_selection() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='nav_live').click().run()
    app.button(key='plan_fleet').click().run()
    app.button(key='fleet_step').click().run()
    app.selectbox(key='live_robot').select(2).run()
    plan = app.session_state.fleet_run
    app.button(key='sidebar_density').click().run()
    assert app.session_state.compact_sidebar
    assert app.slider(key='fleet_timeline').value == 1
    assert app.selectbox(key='live_robot').value == 2
    app.button(key='brand_home').click().run()
    assert app.session_state.workspace == 'Overview dashboard'
    assert app.session_state.compact_sidebar
    app.button(key='nav_live').click().run()
    app.button(key='fleet_back').click().run()
    assert not app.exception
    assert app.session_state.fleet_run == plan
    assert app.slider(key='fleet_timeline').value == 0


def test_gallery_switch_and_learning_use_existing_inputs() -> None:
    app = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    app.button(key='kpi_open_0').click().run()
    app.button(key='dashboard_kpi_target').click().run()
    app.button(key='gallery_training-floor').click().run()
    assert app.radio(key='data_source').value == 'Custom'
    assert app.metric[0].value == '24 × 14'
    app.selectbox(key='focused_assignment').select(2).run()
    assert any('R02 · Start (21, 2)' in caption.value for caption in app.caption)
    app.button(key='nav_about').click().run()
    app.button(key='learn_step_0_next').click().run()
    assert app.slider(key='learn_step_0').value == 1
    assert not app.exception
