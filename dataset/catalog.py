"""Discover extracted maps and numbered Moving AI scenarios."""

from pathlib import Path
import re

DATASET_ROOT = Path(__file__).resolve().parent
WAREHOUSE_NAMES = (
    "warehouse-10-20-10-2-1",
    "warehouse-10-20-10-2-2",
    "warehouse-20-40-10-2-1",
    "warehouse-20-40-10-2-2",
)
SCENARIO_FAMILIES = ("random", "even")


def map_path(name: str, *, root: Path = DATASET_ROOT) -> Path:
    """Return the expected location of an extracted map by filename stem."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError(f"Invalid map name: {name!r}")
    return root / "maps" / f"{name}.map"


def scenario_path(
    name: str, family: str, number: int, *, root: Path = DATASET_ROOT
) -> Path:
    """Return the expected location of a numbered benchmark scenario."""
    name = map_path(name, root=root).stem
    if family not in SCENARIO_FAMILIES:
        raise ValueError(f"Unknown scenario family: {family!r}")
    if type(number) is not int or number < 1:
        raise ValueError("Scenario number must be a positive integer")
    return root / f"scenarios_{family}" / f"{name}-{family}-{number}.scen"


def scenario_numbers(
    name: str, family: str, *, root: Path = DATASET_ROOT
) -> tuple[int, ...]:
    """Return available scenario numbers in numeric order."""
    directory = scenario_path(name, family, 1, root=root).parent
    prefix = f"{name}-{family}-"
    numbers = []
    for path in directory.glob(f"{prefix}*.scen"):
        if not path.stem.startswith(prefix) or path.suffix != ".scen":
            continue
        number = path.stem[len(prefix):]
        if path.is_file() and re.fullmatch(r"[1-9][0-9]*", number):
            numbers.append(int(number))
    return tuple(sorted(numbers))
