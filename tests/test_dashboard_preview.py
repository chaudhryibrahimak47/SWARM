from collections import Counter

import streamlit as st

from core.validator import validate_plan
from views.dashboard_preview import _STYLE, _demonstration_html, _keyframes, _show_demonstration, demonstration


def test_demonstration_uses_valid_shared_aisle_trajectories():
    warehouse, robots, paths = demonstration()

    assert len(robots) > 2
    assert not validate_plan(warehouse, robots, paths)
    assert any(total > 1 for total in Counter(cell for path in paths.values() for cell in set(path)).values())
    assert any(before == after for path in paths.values() for before, after in zip(path, path[1:]))


def test_animation_holds_waits_and_parked_goals_on_a_shared_timeline():
    css = _keyframes(1, ((0, 0), (0, 0), (1, 0)), makespan=4)

    assert '24.0000% { transform: translate(12px, 12px)' in css
    assert '44.0000% { transform: translate(36px, 12px)' in css
    assert '84.0000% { transform: translate(36px, 12px)' in css
    assert '96.01% { transform: translate(12px, 12px); opacity: 0;' in css


def test_preview_embeds_the_full_svg_in_an_accessible_document(monkeypatch):
    calls = []

    def embed(document, *, height, alt):
        calls.append((document, {'height': height, 'alt': alt}))

    monkeypatch.setattr(st, 'iframe', embed, raising=False)

    _show_demonstration(_demonstration_html(_STYLE.read_text(encoding='utf-8')))

    (document, options), = calls
    assert '<svg class="swarm-demo__board"' in document
    assert 'Pause animation' in document and 'prefers-reduced-motion' in document
    assert '<script' not in document
    assert options == {'height': 'content', 'alt': 'Animated warehouse fleet demonstration'}
