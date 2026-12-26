"""Seeded fleet assignments and controlled synthetic warehouse layouts."""

from collections.abc import Sequence
from random import Random

from core.robot import Position, Robot
from core.warehouse import Warehouse, parse_map


def largest_floor(warehouse: Warehouse) -> list[Position]:
    visited: set[Position] = set()
    largest: list[Position] = []
    for y in range(warehouse.height):
        for x in range(warehouse.width):
            seed = (x, y)
            if seed in visited or not warehouse.is_traversable(seed):
                continue
            visited.add(seed)
            component = [seed]
            for cell in component:
                for neighbor in warehouse.neighbors(cell):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        component.append(neighbor)
            if len(component) > len(largest):
                largest = component
    return sorted(largest)


def random_robots(warehouse: Warehouse, count: int, seed: int) -> tuple[Robot, ...]:
    floor = largest_floor(warehouse)
    return paired_robots(floor, floor, count, seed)


def paired_robots(
    starts: Sequence[Position], goals: Sequence[Position], count: int, seed: int
) -> tuple[Robot, ...]:
    if not 1 <= count <= min(len(starts), len(goals)):
        raise ValueError('Requested population exceeds available start or goal cells')
    rng = Random(seed)
    return tuple(Robot(i, start, goal) for i, (start, goal) in enumerate(
        zip(rng.sample(starts, count), rng.sample(goals, count), strict=True), 1
    ))


def synthetic_floor(width: int, height: int, blocked: set[Position], name: str) -> Warehouse:
    rows = [''.join('T' if (x, y) in blocked else '.' for x in range(width)) for y in range(height)]
    text = f'type octile\nheight {height}\nwidth {width}\nmap\n' + '\n'.join(rows)
    return parse_map(text, name=name)
