"""Verify the four warehouse layouts and their benchmark scenario sets."""

from dataclasses import dataclass
from pathlib import Path
import sys

from core.robot import Position
from core.scenario import read_scenario
from core.warehouse import Warehouse, read_map
from dataset.catalog import (
    DATASET_ROOT,
    SCENARIO_FAMILIES,
    WAREHOUSE_NAMES,
    map_path,
    scenario_numbers,
    scenario_path,
)


@dataclass(frozen=True, slots=True)
class ScenarioAudit:
    warehouse: str
    family: str
    files: int
    rows: int
    minimum_rows: int
    maximum_rows: int


def _component_index(warehouse: Warehouse) -> dict[Position, int]:
    """Label four-connected floor components with a stack-based flood fill."""
    components = {}
    component = 0
    for y in range(warehouse.height):
        for x in range(warehouse.width):
            position = (x, y)
            if not warehouse.grid[y, x] or position in components:
                continue
            component += 1
            components[position] = component
            pending = [position]
            while pending:
                for neighbor in warehouse.neighbors(pending.pop()):
                    if neighbor not in components:
                        components[neighbor] = component
                        pending.append(neighbor)
    return components


def audit_warehouses(root: Path = DATASET_ROOT) -> tuple[ScenarioAudit, ...]:
    """Check structure, unique endpoints per role, and individual reachability."""
    reports = []
    expected_numbers = tuple(range(1, 26))
    for name in WAREHOUSE_NAMES:
        warehouse = read_map(map_path(name, root=root))
        components = _component_index(warehouse)
        for family in SCENARIO_FAMILIES:
            available = scenario_numbers(name, family, root=root)
            if available != expected_numbers:
                raise ValueError(f"{name} {family}: expected scenarios 1 through 25, found {available}")
            counts = []
            for number in available:
                path = scenario_path(name, family, number, root=root)
                entries = read_scenario(path, warehouse).entries
                starts, goals = set(), set()
                for entry in entries:
                    robot = entry.robot
                    if robot.start in starts or robot.goal in goals:
                        raise ValueError(f"{path.name}: repeated start or goal for robot {robot.id}")
                    if components[robot.start] != components[robot.goal]:
                        raise ValueError(f"{path.name}: unreachable goal for robot {robot.id}")
                    starts.add(robot.start)
                    goals.add(robot.goal)
                counts.append(len(entries))
            reports.append(ScenarioAudit(name, family, len(counts), sum(counts), min(counts), max(counts)))
    return tuple(reports)


def main() -> int:
    try:
        reports = audit_warehouses()
    except (OSError, ValueError) as error:
        print(f"Dataset audit failed: {error}", file=sys.stderr)
        return 1
    for report in reports:
        print(
            f"{report.warehouse} {report.family}: {report.files} scenarios, "
            f"{report.rows:,} rows ({report.minimum_rows:,} to {report.maximum_rows:,} per scenario)"
        )
    files = sum(report.files for report in reports)
    rows = sum(report.rows for report in reports)
    print(f"Validated {len(WAREHOUSE_NAMES)} warehouses, {files} scenario files, {rows:,} endpoint pairs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
