"""Read a Moving AI map as a binary grid and an implicit graph."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from core.robot import Position

_FLOOR = b".G"
_OBSTACLES = b"@OT"
_CARDINAL_MOVES = ((0, -1), (0, 1), (-1, 0), (1, 0))


@dataclass(frozen=True, slots=True, eq=False)
class Warehouse:
    """A warehouse whose cells use (x, y) and are stored as grid[y, x]."""

    name: str
    grid: NDArray[np.bool_]

    @property
    def width(self) -> int:
        return self.grid.shape[1]

    @property
    def height(self) -> int:
        return self.grid.shape[0]

    def is_traversable(self, position: Position) -> bool:
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height and bool(self.grid[y, x])

    def neighbors(self, position: Position) -> Iterator[Position]:
        """Yield legal cardinal moves from a traversable cell."""
        if not self.is_traversable(position):
            return
        x, y = position
        for dx, dy in _CARDINAL_MOVES:
            neighbor = (x + dx, y + dy)
            if self.is_traversable(neighbor):
                yield neighbor


def parse_map(text: str, *, name: str) -> Warehouse:
    """Parse a `type octile` file under SWARM's binary terrain model."""
    lines = text.splitlines()
    if len(lines) < 4 or lines[0].split() != ["type", "octile"] or lines[3].strip() != "map":
        raise ValueError(f"{name}: expected a Moving AI octile map header")

    height = _read_dimension(lines[1], "height", name)
    width = _read_dimension(lines[2], "width", name)
    rows = lines[4:]
    if len(rows) != height:
        raise ValueError(f"{name}: expected {height} map rows, found {len(rows)}")
    for y, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"{name}: row {y} has {len(row)} cells, expected {width}")

    cells = "".join(rows).encode("ascii")
    unsupported = set(cells).difference(_FLOOR + _OBSTACLES)
    if unsupported:
        symbols = ", ".join(repr(chr(symbol)) for symbol in sorted(unsupported))
        raise ValueError(f"{name}: unsupported terrain {symbols}")

    # The immutable bytes backing the array prevent callers from changing the parsed map.
    mask = cells.translate(bytes.maketrans(_FLOOR + _OBSTACLES, b"\x01\x01\x00\x00\x00"))
    grid = np.frombuffer(mask, dtype=np.bool_).reshape(height, width)
    return Warehouse(name=name, grid=grid)


def _read_dimension(line: str, key: str, name: str) -> int:
    parts = line.split()
    if len(parts) != 2 or parts[0] != key or not parts[1].isascii() or not parts[1].isdigit():
        raise ValueError(f"{name}: expected a positive integer {key}")
    size = int(parts[1])
    if size < 1:
        raise ValueError(f"{name}: expected a positive integer {key}")
    return size


def read_map(path: Path) -> Warehouse:
    """Read an ASCII Moving AI `.map` file."""
    return parse_map(path.read_text(encoding="ascii"), name=path.stem)
