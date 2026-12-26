"""A cached, validated fleet demonstration rendered by browser-only animation."""

from inspect import signature
import json
from pathlib import Path as FilePath

import streamlit as st

from algorithms.dispatch import plan_fleet
from algorithms.prioritized_planning import Strategy
from core.conflict_detection import Path, position_at
from core.planning import SearchLimits, Status
from core.robot import Position, Robot
from core.validator import validate_plan
from core.warehouse import Warehouse
from dataset.generated import synthetic_floor
from visualizations.warehouse import robot_color

_STYLE = FilePath(__file__).resolve().parents[1] / 'assets' / 'warehouse-preview.css'
_PLAYBACK = _STYLE.with_name('warehouse-preview.js')
_CELL = 24
_MOVE_START = 4
_MOVE_END = 84


def demonstration() -> tuple[Warehouse, tuple[Robot, ...], dict[int, Path]]:
    """Generate and validate routes for a compact floor with shared aisles."""
    width, height = 25, 11
    walls = {(x, y) for x in range(width) for y in range(height) if x in (0, width - 1) or y in (0, height - 1)}
    shelves = {(x, y) for left in (4, 10, 16) for top in (2, 6)
               for x in range(left, left + 4) for y in range(top, top + 3)}
    warehouse = synthetic_floor(width, height, walls | shelves, 'shared-aisles-demo')
    robots = (
        Robot(1, (1, 3), (23, 7)), Robot(2, (23, 3), (1, 7)), Robot(3, (1, 8), (22, 2)),
        Robot(4, (22, 8), (2, 2)), Robot(5, (12, 1), (12, 9)),
    )
    plan = plan_fleet(warehouse, robots, SearchLimits(96, 2), Strategy.FIXED)
    if plan.status != Status.SOLVED or validate_plan(warehouse, robots, plan.paths):
        raise RuntimeError('The warehouse demonstration has no validated routes')
    return warehouse, robots, plan.paths


def _center(cell: Position) -> tuple[int, int]:
    x, y = cell
    return x * _CELL + _CELL // 2, y * _CELL + _CELL // 2


def _translate(cell: Position) -> str:
    x, y = _center(cell)
    return f'translate({x}px, {y}px)'


def _keyframes(robot: int, path: Path, makespan: int) -> str:
    """Use one global tick scale, including waits and time parked at a goal."""
    start, goal = _translate(path[0]), _translate(path[-1])
    frames = [f'0% {{ transform: {start}; opacity: 1; }}']
    for tick in range(makespan + 1):
        progress = _MOVE_START + (_MOVE_END - _MOVE_START) * tick / max(1, makespan)
        frames.append(f'{progress:.4f}% {{ transform: {_translate(position_at(path, tick))}; opacity: 1; }}')
    # Reset while invisible, so the loop never animates an illegal return journey.
    frames.extend((f'93% {{ transform: {goal}; opacity: 1; }}', f'96% {{ transform: {goal}; opacity: 0; }}',
                   f'96.01% {{ transform: {start}; opacity: 0; }}', f'100% {{ transform: {start}; opacity: 1; }}'))
    return f'@keyframes swarm-demo-robot-{robot} {{ {" ".join(frames)} }}'


def _board(warehouse: Warehouse, robots: tuple[Robot, ...], paths: dict[int, Path], interactive: bool) -> str:
    width, height = warehouse.width * _CELL, warehouse.height * _CELL
    shelf_cells = ''.join(
        f'M{x * _CELL + 1},{y * _CELL + 1}h{_CELL - 2}v{_CELL - 2}h-{_CELL - 2}z'
        for y in range(1, warehouse.height - 1) for x in range(1, warehouse.width - 1)
        if not warehouse.is_traversable((x, y))
    )
    routes = []
    markers = []
    vehicles = []
    for robot in robots:
        color = robot_color(robot.id)
        sx, sy = _center(robot.start)
        gx, gy = _center(robot.goal)
        shape = ' '.join(f'{x},{y}' for x, y in map(_center, paths[robot.id]))
        routes.append(f'<polyline class="swarm-demo__route" data-route="{robot.id}" points="{shape}" stroke="{color}"/>')
        markers.append(f'<circle cx="{sx}" cy="{sy}" r="5" stroke="{color}" opacity=".65" fill="none"/>')
        markers.append(f'<path d="M{gx},{gy - 7}l7 7l-7 7l-7 -7z" stroke="{color}" fill="#f3f8ff" stroke-width="1.7"/>')
        access = f'tabindex="0" role="button" aria-label="Inspect robot {robot.id}" aria-pressed="false"' if interactive else ''
        motion = '' if interactive else 'swarm-demo__motion'
        vehicles.append(f'''<g class="{motion} swarm-demo__robot" data-robot="{robot.id}" {access}
            style="transform:{_translate(robot.start)};animation-name:swarm-demo-robot-{robot.id}">
            <rect x="-8" y="-8" width="16" height="16" rx="5" fill="{color}" stroke="#fff" stroke-width="1.8"/>
            <text x="0" y="0" fill="#fff" text-anchor="middle" dominant-baseline="central">{robot.id}</text>
        </g>''')

    return f'''<svg class="swarm-demo__board" viewBox="0 0 {width} {height}" role="{'group' if interactive else 'img'}" aria-labelledby="swarm-demo-map-title swarm-demo-map-desc">
        <title id="swarm-demo-map-title">Warehouse demonstration with {len(robots)} color-coded robots</title>
        <desc id="swarm-demo-map-desc">Robots follow validated dashed trajectories through shared aisles. Circles mark starts and diamonds mark destinations.</desc>
        <defs>
            <pattern id="swarm-demo-grid" width="{_CELL}" height="{_CELL}" patternUnits="userSpaceOnUse">
                <path d="M{_CELL},0H0V{_CELL}" fill="none" stroke="#a9c7e6" stroke-width="1" opacity=".63"/>
            </pattern>
        </defs>
        <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="9" fill="#eff6ff" stroke="#c1d7ec"/>
        <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="9" fill="url(#swarm-demo-grid)"/>
        <path d="{shelf_cells}" fill="#b7d7ff" stroke="#4387d7" stroke-width="1.1"/>
        {''.join(routes)}{''.join(markers)}{''.join(vehicles)}
    </svg>'''


@st.cache_data(show_spinner=False)
def _demonstration_html(style: str, playback: str = '', reduced: bool = False) -> str:
    warehouse, robots, paths = demonstration()
    makespan = max(len(path) - 1 for path in paths.values())
    keyframes = '\n'.join(_keyframes(robot.id, paths[robot.id], makespan) for robot in robots)
    board = _board(warehouse, robots, paths, interactive=bool(playback))
    if playback:
        data = json.dumps({'cell': _CELL, 'makespan': makespan, 'paths': paths, 'reduced': reduced})
        content = f'''
        {board}
        <div class="swarm-demo__toolbar">
            <button id="demo-play" type="button">Play</button>
            <span id="demo-tick">0 / {makespan} ticks</span>
            <input id="demo-timeline" type="range" aria-label="Preview timeline" min="0" max="{makespan}" value="0">
            <select id="demo-speed" aria-label="Preview playback speed">
                <option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option>
            </select>
        </div>
        <div class="swarm-demo__inspector">
            <label>Robot <select id="demo-robot">
                <option value="">All robots</option>
                {''.join(f'<option value="{robot.id}">R{robot.id:02d}</option>' for robot in robots)}
            </select></label>
            <label><input type="checkbox" id="demo-paths" checked> Paths</label>
            <output id="demo-detail">Select a robot to inspect its route.</output>
        </div>
        <script type="application/json" id="demo-data">{data}</script>
        <script>{playback}</script>'''
    else:
        content = f'''
        <input type="checkbox" class="swarm-demo__pause-input" id="swarm-demo-pause" aria-label="Pause warehouse demonstration">
        <div class="swarm-demo__visual">
            {board}
            <div class="swarm-demo__controls">
                <label class="swarm-demo__pause" for="swarm-demo-pause">
                    <span class="swarm-demo__pause-label">Pause animation</span>
                    <span class="swarm-demo__resume-label">Resume animation</span>
                </label>
                <div class="swarm-demo__timeline" aria-hidden="true"><span class="swarm-demo__motion"></span></div>
                <span class="swarm-demo__length">{makespan} synchronized ticks</span>
            </div>
        </div>'''
    return f'''
    <!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Warehouse fleet demonstration</title>
    <style>{style}\n{keyframes}</style>
    </head><body>
    <div class="swarm-demo" style="--swarm-demo-duration:{max(8, makespan / 3):g}s">{content}</div>
    </body></html>'''


def _show_demonstration(html: str) -> None:
    # The iframe preserves the trusted generated SVG and keeps its CSS local.
    if embed := getattr(st, 'iframe', None):
        options = {'alt': 'Animated warehouse fleet demonstration'} if 'alt' in signature(embed).parameters else {}
        embed(html, height='content', **options)
    else:
        from streamlit.components.v1 import html as embed_html

        embed_html(html, height=306)


def show_preview() -> None:
    """Show the bounded demonstration independently of the live simulator."""
    from views.branding import navigate

    with st.container(border=True, key='warehouse_demo'):
        st.subheader('Coordinated aisle traffic', anchor=False)
        st.caption('Demo · Validated fixed-order routes through shared aisles')
        try:
            _show_demonstration(_demonstration_html(
                _STYLE.read_text(encoding='utf-8'), _PLAYBACK.read_text(encoding='utf-8'),
                st.session_state.get('reduce_motion', False),
            ))
        except (OSError, ValueError, RuntimeError):
            st.info('Validated demonstration routes are unavailable.')
        st.button('Open Live Simulation', icon=':material/play_circle:', key='dashboard_preview_launch',
                  on_click=navigate, args=('Live simulation',))
