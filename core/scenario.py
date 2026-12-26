"""Read and validate Moving AI scenario rows against a warehouse grid."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from core.robot import Robot
from core.warehouse import Warehouse


@dataclass(frozen=True, slots=True)
class ScenarioEntry:
    robot: Robot
    bucket: int
    reference_distance: float


@dataclass(frozen=True, slots=True)
class Scenario:
    entries: tuple[ScenarioEntry, ...]

    def select(self, count: int) -> tuple[ScenarioEntry, ...]:
        """Select the first `count` rows with distinct starts and distinct goals."""
        if not 1 <= count <= len(self.entries):
            raise ValueError(f"Robot count must be between 1 and {len(self.entries)}")
        selected = self.entries[:count]
        if len({entry.robot.start for entry in selected}) != count:
            raise ValueError("Selected robots have duplicate starts")
        if len({entry.robot.goal for entry in selected}) != count:
            raise ValueError("Selected robots have duplicate goals")
        return selected


def parse_scenario(text: str, warehouse: Warehouse) -> Scenario:
    """Parse version 1 rows and check map identity, dimensions, and endpoints."""
    lines = text.splitlines()
    if not lines or lines[0].split() not in (["version", "1"], ["version", "1.0"]):
        raise ValueError("Expected a Moving AI scenario version 1 header")

    entries: list[ScenarioEntry] = []
    expected_map = f"{warehouse.name}.map"
    for line_number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 9:
            raise ValueError(f"Line {line_number}: expected 9 scenario fields")
        map_file = fields[1].replace("\\", "/").rsplit("/", 1)[-1]
        if map_file != expected_map:
            raise ValueError(f"Line {line_number}: expected map {expected_map}, found {map_file}")

        try:
            bucket = int(fields[0])
            width, height, x_start, y_start, x_goal, y_goal = map(int, fields[2:8])
            reference_distance = float(fields[8])
        except ValueError as exc:
            raise ValueError(f"Line {line_number}: invalid numeric scenario field") from exc

        if (width, height) != (warehouse.width, warehouse.height):
            raise ValueError(f"Line {line_number}: dimensions do not match {expected_map}")
        if bucket < 0 or reference_distance < 0 or not isfinite(reference_distance):
            raise ValueError(f"Line {line_number}: expected a nonnegative bucket and finite distance")

        start, goal = (x_start, y_start), (x_goal, y_goal)
        for label, position in (("start", start), ("goal", goal)):
            if not warehouse.is_traversable(position):
                raise ValueError(f"Line {line_number}: {label} {position} is outside the floor grid")
        entries.append(ScenarioEntry(Robot(len(entries) + 1, start, goal), bucket, reference_distance))

    if not entries:
        raise ValueError("Scenario contains no robot assignments")
    return Scenario(tuple(entries))


def read_scenario(path: Path, warehouse: Warehouse) -> Scenario:
    """Read a `.scen` file and preserve the original row order."""
    try:
        return parse_scenario(path.read_text(encoding="ascii"), warehouse)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc
