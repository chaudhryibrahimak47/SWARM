"""SWARM workspace navigation and official logo presentation."""

from pathlib import Path

import streamlit as st

_STYLE = Path(__file__).resolve().parent / 'workspace.css'
_LOGO_URL = 'app/static/swarm-emblem.svg'
_SIGNALS_URL = 'app/static/swarm-signals.svg'
_HERO_URL = 'app/static/warehouse-hero.jpg'
_TRAFFIC_URL = 'app/static/warehouse-hero-traffic.svg'
_PAGES = (
    ('overview', 'Overview dashboard', 'Overview Dashboard', 'dashboard'),
    ('live', 'Live simulation', 'Live Simulation', 'smart_toy'),
    ('comparison', 'Algorithm comparison', 'Algorithm Comparison', 'compare_arrows'),
    ('analysis', 'Experimental analysis', 'Experimental Analysis', 'monitoring'),
    ('dataset', 'Dataset explorer', 'Dataset Explorer', 'database'),
    ('about', 'About the algorithms', 'About the Algorithms', 'account_tree'),
)


def navigate(page: str) -> None:
    """Switch views while retaining planned routes and the last viewed tick."""
    current = st.session_state.get('workspace')
    if current == 'Live simulation' and page != current:
        playback = st.session_state.get('fleet_playback')
        if playback is not None:
            playback['playing'] = False
    if current == 'Algorithm comparison' and page != current:
        pause_comparison()
    st.session_state.workspace = page


def pause_comparison() -> None:
    clock = st.session_state.get('comparison_fleet_clock')
    if clock is not None:
        clock.pause()


def _toggle_sidebar() -> None:
    st.session_state.compact_sidebar = not st.session_state.get('compact_sidebar', False)


def show_navigation() -> str:
    """Render accessible native buttons and return the active workspace."""
    st.html(_STYLE)
    active = st.session_state.setdefault('workspace', 'Overview dashboard')
    compact = st.session_state.get('compact_sidebar', False)
    motion = st.session_state.get('reduce_motion', False)
    if compact or motion:
        classes = ' '.join(flag for flag, enabled in (
            ('swarm-compact-flag', compact), ('swarm-reduced-flag', motion),
        ) if enabled)
        st.html(f'<span class="swarm-state {classes}" aria-hidden="true"></span>')
    active_slug = next(key for key, page, _, _ in _PAGES if page == active)
    st.html('<style>[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] '
            f'{{ animation-name: swarm-enter-{active_slug}; }}</style>')
    st.html(f'''<script>
        if (window.swarmWorkspace !== "{active_slug}") {{
            window.swarmWorkspace = "{active_slug}";
            if (window.swarmWorkspace !== "overview") window.swarmMetricObserver?.disconnect();
            document.querySelector('[data-testid="stMain"]')?.scrollTo({{top: 0, behavior: 'instant'}});
        }}
    </script>''', unsafe_allow_javascript=True)
    with st.sidebar.container(key='workspace_navigation'):
        st.button('SWARM Home', key='brand_home', width='stretch', help='Return to the Overview Dashboard',
                  on_click=navigate, args=('Overview dashboard',))
        for index, (key, page, label, icon) in enumerate(_PAGES):
            if index in (0, 3):
                group = 'Workspace' if index == 0 else 'Research'
                st.html(f'<p class="swarm-nav-group">{group}</p>')
            st.button(label, key=f'nav_{key}', icon=f':material/{icon}:', width='stretch',
                      help=label if compact else None, type='primary' if active == page else 'secondary',
                      on_click=navigate, args=(page,))
        st.button('Expand sidebar' if compact else 'Collapse sidebar', key='sidebar_density',
                  icon=f':material/{"chevron_right" if compact else "chevron_left"}:',
                  help='Expand sidebar' if compact else 'Collapse sidebar', width='stretch', on_click=_toggle_sidebar)
        st.toggle('Reduce motion', key='reduce_motion', help='Reduce decorative animations. Playback controls stay available.')
    return active


def show_hero() -> None:
    """Render the overview hero and its decorative route and signal animation."""
    st.html('<div class="swarm-topline">Overview Dashboard</div>')
    with st.container(key='overview_hero'):
        with st.container(key='hero_introduction'):
            st.html('''
              <div class="swarm-hero-copy">
                <h1>Intelligent warehouse<br> coordination</h1>
                <p class="swarm-hero-subtitle">Smart Warehouse Algorithm for Robot Mobility</p>
                <p class="swarm-hero-description">Plan coordinated robot routes, inspect warehouse traffic, and compare planning performance on reproducible benchmarks.</p>
              </div>
            ''')
            with st.container(horizontal=True, gap='small'):
                st.button('Launch Simulation', key='hero_simulation', type='primary', icon=':material/play_arrow:',
                          on_click=navigate, args=('Live simulation',))
                st.button('Compare Algorithms', key='hero_comparison', icon=':material/compare_arrows:',
                          on_click=navigate, args=('Algorithm comparison',))
        st.html(f'''
          <div class="swarm-hero-visual">
            <img class="swarm-hero-art" src="{_HERO_URL}" alt="Illustration of warehouse robots carrying cartons along illuminated aisles">
            <img class="swarm-hero-traffic" src="{_TRAFFIC_URL}" alt="" aria-hidden="true">
            <div class="swarm-hero-logo">
              <div class="swarm-emblem">
                <img src="{_LOGO_URL}" alt="" width="1162" height="690">
                <img class="swarm-logo-signals" src="{_SIGNALS_URL}" alt="" aria-hidden="true">
              </div>
              <strong>SWARM</strong>
            </div>
            <span class="swarm-scene-label">Warehouse illustration</span>
          </div>
        ''')
