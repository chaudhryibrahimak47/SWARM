"""Contract tests for the warehouse graph and Moving AI readers."""

from pathlib import Path

import numpy as np
import pytest

from core.scenario import parse_scenario, read_scenario
from core.warehouse import Warehouse, parse_map, read_map

MAP_TEXT = "type octile\nheight 3\nwidth 5\nmap\n.T..G\n@...O\n.....\n"
FIRST_ROW = "19\tmaps/demo.map\t5\t3\t4\t0\t3\t2\t3.41421356"
SECOND_ROW = "2\tdemo.map\t5\t3\t3\t2\t4\t0\t3.41421356"


@pytest.fixture
def warehouse() -> Warehouse:
    return parse_map(MAP_TEXT, name="demo")


def test_map_loads_a_rectangular_read_only_grid(tmp_path: Path) -> None:
    source = tmp_path / "demo.map"
    source.write_bytes(MAP_TEXT.replace("\n", "\r\n").encode("ascii"))
    warehouse = read_map(source)

    assert warehouse.name == "demo"
    assert (warehouse.width, warehouse.height) == (5, 3)
    assert warehouse.grid.dtype == np.bool_
    np.testing.assert_array_equal(
        warehouse.grid,
        [
            [True, False, True, True, True],
            [False, True, True, True, False],
            [True, True, True, True, True],
        ],
    )
    assert warehouse.is_traversable((4, 0))
    assert not warehouse.is_traversable((0, 1))
    assert not warehouse.grid.flags.writeable
    with pytest.raises(ValueError):
        warehouse.grid[0, 1] = True


def test_neighbors_follow_cardinal_edges_and_respect_shelves(warehouse: Warehouse) -> None:
    assert set(warehouse.neighbors((2, 1))) == {(2, 0), (1, 1), (3, 1), (2, 2)}
    assert set(warehouse.neighbors((4, 0))) == {(3, 0)}
    assert set(warehouse.neighbors((0, 0))) == set()
    assert set(warehouse.neighbors((1, 0))) == set()


@pytest.mark.parametrize("outside", [(-1, 0), (0, -1), (5, 0), (0, 3)])
def test_outside_coordinates_have_no_edges(
    warehouse: Warehouse, outside: tuple[int, int]
) -> None:
    assert not warehouse.is_traversable(outside)
    assert set(warehouse.neighbors(outside)) == set()


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        ("type octile", "type unknown"),
        ("height 3", "height -3"),
        ("height 3", "height 2"),
        ("width 5", "width 6"),
        ("width 5", "width five"),
        ("\nmap\n", "\ngrid\n"),
        (".T..G", ".X..G"),
        (".T..G", ".S..G"),
        (".T..G", ".W..G"),
        ("@...O", "@..O"),
    ],
)
def test_rejects_malformed_or_unsupported_maps(original: str, replacement: str) -> None:
    with pytest.raises(ValueError):
        parse_map(MAP_TEXT.replace(original, replacement), name="demo")


@pytest.mark.parametrize("version", ["version 1", "version 1.0"])
def test_scenario_preserves_robot_order_and_reference_metadata(
    tmp_path: Path, warehouse: Warehouse, version: str
) -> None:
    source = tmp_path / "demo-random-1.scen"
    source.write_bytes(f"{version}\r\n{FIRST_ROW}\r\n{SECOND_ROW}\r\n".encode("ascii"))
    scenario = read_scenario(source, warehouse)

    assert scenario.select(1) == scenario.entries[:1]
    assert scenario.select(2) == scenario.entries
    assert len(scenario.entries) == 2
    first, second = scenario.entries
    assert (first.robot.id, second.robot.id) == (1, 2)
    assert first.robot.start == (4, 0)
    assert first.robot.goal == (3, 2)
    assert first.bucket == 19
    assert first.reference_distance == pytest.approx(3.41421356)
    assert second.robot.start == first.robot.goal
    assert second.robot.goal == first.robot.start


def test_scenario_accepts_a_robot_already_at_its_goal(warehouse: Warehouse) -> None:
    scenario = parse_scenario("version 1\n0 demo.map 5 3 4 0 4 0 0\n", warehouse)
    (entry,) = scenario.select(1)

    assert entry.robot.start == entry.robot.goal == (4, 0)
    assert entry.reference_distance == 0


@pytest.mark.parametrize("count", [-1, 0, 3])
def test_rejects_counts_outside_scenario_size(warehouse: Warehouse, count: int) -> None:
    scenario = parse_scenario(f"version 1\n{FIRST_ROW}\n{SECOND_ROW}\n", warehouse)

    with pytest.raises(ValueError):
        scenario.select(count)


@pytest.mark.parametrize(
    "duplicate_row", ["2 demo.map 5 3 4 0 0 2 6", "2 demo.map 5 3 0 2 3 2 3"]
)
def test_rejects_duplicate_positions_only_within_selected_prefix(
    warehouse: Warehouse, duplicate_row: str
) -> None:
    scenario = parse_scenario(f"version 1\n{FIRST_ROW}\n{duplicate_row}\n", warehouse)

    assert len(scenario.select(1)) == 1
    with pytest.raises(ValueError):
        scenario.select(2)


@pytest.mark.parametrize(
    "text", ["", "version 2\n", "version 1\n", FIRST_ROW, f"version 2\n{FIRST_ROW}\n"]
)
def test_rejects_missing_or_unsupported_scenario_headers_and_empty_scenarios(
    warehouse: Warehouse, text: str
) -> None:
    with pytest.raises(ValueError):
        parse_scenario(text, warehouse)


@pytest.mark.parametrize(
    "row",
    [
        "0 other.map 5 3 4 0 3 2 3",
        "0 demo.map 3 5 4 0 3 2 3",
        "0 demo.map 5 3 5 0 3 2 3",
        "0 demo.map 5 3 4 0 -1 2 3",
        "0 demo.map 5 3 1 0 3 2 3",
        "0 demo.map 5 3 4 0 4 1 3",
        "0 demo.map 5 3 4 0.5 3 2 3",
        "0 demo.map 5 3 4 0 3 2",
        "0 demo.map 5 3 4 0 3 2 3 extra",
        "0 demo.map 5 3 4 0 3 2 nan",
        "0 demo.map 5 3 4 0 3 2 inf",
        "0 demo.map 5 3 4 0 3 2 -1",
    ],
)
def test_rejects_invalid_scenario_rows(warehouse: Warehouse, row: str) -> None:
    with pytest.raises(ValueError):
        parse_scenario(f"version 1\n{row}\n", warehouse)
