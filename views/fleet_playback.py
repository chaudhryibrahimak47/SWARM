"""A single Streamlit playback clock for every measured fleet plan."""

from dataclasses import dataclass
from time import perf_counter

import streamlit as st

from core.robot import Robot
from core.simulator import frame_at
from core.warehouse import Warehouse
from views.fleet_results import FleetResult
from visualizations.fleet import fleet_figure
from visualizations.warehouse import PLOT_CONFIG


@dataclass(slots=True)
class ComparisonClock:
    tick: int = 0
    playing: bool = False
    last_update: float = 0.0

    def pause(self) -> None:
        self.playing = False

    def seek(self, tick: int, last: int) -> None:
        self.tick = min(last, max(0, tick))
        self.pause()

    def play(self, last: int, now: float) -> None:
        if last:
            if self.tick == last:
                self.tick = 0
            self.playing = True
            self.last_update = now

    def advance(self, last: int, interval: float, now: float) -> None:
        if self.playing and now - self.last_update >= 0.9 * interval:
            self.tick = min(last, self.tick + 1)
            self.last_update = now
            if self.tick == last:
                self.pause()


def show_playback(warehouse: Warehouse, robots: tuple[Robot, ...], rows: tuple[FleetResult, ...], clock: ComparisonClock) -> None:
    st.subheader('Synchronized playback', anchor=False)
    st.caption('Small circles mark starts, diamonds mark goals, and red crosses mark conflicts. Robots stay at their goals after arrival.')
    last = max(row.makespan for row in rows)
    options = st.columns(4)
    speed = options[0].select_slider('Ticks per second', [1, 2, 4, 8], value=4, key='comparison_speed', persist_state='session')
    paths_visible = options[1].toggle('Planned paths', value=len(robots) <= 20, key='comparison_paths', persist_state='session')
    labels_visible = options[2].toggle('Robot IDs', value=len(robots) <= 12, key='comparison_robot_ids', persist_state='session')
    planners = tuple(str(row.strategy) for row in rows)
    if st.session_state.get('comparison_focus') not in planners:
        st.session_state.comparison_focus = None
    focused = options[3].selectbox('Focus on a planner', (None, *planners), key='comparison_focus',
                                   format_func=lambda planner: planner or 'All planners', persist_state='session')
    automatic = clock.playing

    @st.fragment(run_every=1 / speed if automatic else None)
    def replay() -> None:
        clock.advance(last, 1 / speed, perf_counter())
        if automatic and not clock.playing:
            st.rerun()

        play, behind, ahead, restart = st.columns(4)
        label = 'Pause' if clock.playing else 'Resume' if 0 < clock.tick < last else 'Play'
        if play.button(label, key='comparison_play', disabled=last == 0, width='stretch', type='primary',
                       icon=':material/pause:' if clock.playing else ':material/play_arrow:'):
            if clock.playing:
                clock.pause()
            else:
                clock.play(last, perf_counter())
            st.rerun()
        if behind.button('Step back', key='comparison_back', disabled=clock.tick == 0, width='stretch',
                         icon=':material/skip_previous:'):
            clock.seek(clock.tick - 1, last)
            st.rerun()
        if ahead.button('Step forward', key='comparison_step', disabled=clock.tick == last, width='stretch',
                        icon=':material/skip_next:'):
            clock.seek(clock.tick + 1, last)
            st.rerun()
        if restart.button('Restart', key='comparison_restart', disabled=last == 0, width='stretch',
                          icon=':material/restart_alt:'):
            clock.seek(0, last)
            st.rerun()

        if last:
            def seek() -> None:
                clock.seek(st.session_state.comparison_timeline, last)

            st.session_state.comparison_timeline = clock.tick
            st.slider('Shared timeline', 0, last, key='comparison_timeline', on_change=seek)
            st.progress(clock.tick / last, text=f'Tick {clock.tick:,} of {last:,}')
        else:
            st.caption('Tick 0')

        visible = tuple(row for row in rows if focused is None or str(row.strategy) == focused)
        for offset in range(0, len(visible), 2):
            batch = visible[offset:offset + 2]
            for column, result in zip(st.columns(len(batch)), batch, strict=True):
                with column.container(border=True, key=f'surface_replay_{result.strategy.name}'):
                    _show_tile(warehouse, robots, result, clock.tick, paths_visible, labels_visible, bool(focused))

    replay()


def _show_tile(
    warehouse: Warehouse, robots: tuple[Robot, ...], result: FleetResult, tick: int, show_paths: bool, show_ids: bool,
    expanded: bool,
) -> None:
    st.markdown(f'**{result.strategy}**')
    st.caption(f'Tick {tick:,} · {result.outcome}')
    paths = result.measured.plan.paths if result.conflicts is not None else {}
    if paths:
        arrived = sum(frame.state == 'At goal' for frame in frame_at(paths, tick))
        duration = f'makespan {result.makespan:,}' if result.valid else f'replay ends at tick {result.makespan:,}'
        st.caption(f'{arrived:,}/{len(robots):,} at goal · {duration}')
    else:
        detail = result.validation_error or result.measured.plan.detail
        st.caption(detail or 'No trajectory to replay')
    current = tuple(event for event in (result.conflicts or ()) if event.tick == tick)
    if current:
        vertex = sum(event.kind == 'vertex' for event in current)
        st.error(f'{vertex} vertex · {len(current) - vertex} edge conflicts at this tick')
    figure = fleet_figure(warehouse, robots, paths, tick, show_paths=show_paths, show_labels=show_ids, collisions=current, webgl=False)
    figure.update_layout(height=420 if expanded else 295, margin={'l': 10, 'r': 10, 't': 10, 'b': 10},
                         xaxis_showticklabels=False, yaxis_showticklabels=False, showlegend=False)
    st.plotly_chart(figure, key=f'comparison_map_{result.strategy.name}', theme=None, config=PLOT_CONFIG, width='stretch')
