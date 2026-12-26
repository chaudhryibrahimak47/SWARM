"""Presentation helpers shared across the Streamlit workspaces."""

from html import escape

import streamlit as st


def page_header(title: str, description: str | None = None) -> None:
    with st.container(key='workspace_title'):
        st.title(title, anchor=False)
        if description:
            st.write(description)


def section_header(title: str, description: str | None = None) -> None:
    st.subheader(title, anchor=False)
    if description:
        st.caption(description)


def coordinate(position: tuple[int, int]) -> str:
    return f'({position[0]}, {position[1]})'


def robot_details(robot, frame, path, tick: int) -> None:
    """Describe progress from the route prefix through the current discrete tick."""
    from itertools import pairwise

    elapsed = min(tick, len(path) - 1)
    waits = sum(a == b for a, b in pairwise(path[:elapsed + 1]))
    st.markdown(f'**R{robot.id:02d} · {frame.state}**')
    st.caption(f'Start {coordinate(robot.start)} · Current {coordinate(frame.position)} · Goal {coordinate(robot.goal)}')
    st.caption(f'Moves {elapsed - waits} · Wait ticks {waits} · Arrival tick {len(path) - 1}')
    st.progress(elapsed / max(1, len(path) - 1) if len(path) > 1 else 1.0,
                text=f'{elapsed} of {len(path) - 1} route ticks')


def panel_note(text: str) -> None:
    st.html(f'<p class="swarm-panel-note">{escape(text)}</p>')
