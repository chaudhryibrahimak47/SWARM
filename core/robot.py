"""A robot's assigned start and goal on the warehouse grid."""

from dataclasses import dataclass

type Position = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Robot:
    id: int
    start: Position
    goal: Position
