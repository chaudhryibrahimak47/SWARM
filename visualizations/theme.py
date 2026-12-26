"""Shared Plotly presentation for SWARM dashboards and floor plans."""

import plotly.graph_objects as go

BLUE = '#005BFF'
CYAN = '#007D97'
GREEN = '#087F60'
AMBER = '#A45D08'
RED = '#CE234B'
INK = '#0B1739'
MUTED = '#526782'
BORDER = '#DCE5F0'
PAPER = '#FFFFFF'
CHART_COLORS = (BLUE, CYAN, '#7056BA', AMBER, '#B02E70', GREEN)

CHART_CONFIG = {'displaylogo': False, 'modeBarButtonsToRemove': ['lasso2d', 'select2d']}


def style_chart(figure: go.Figure, *, height: int | None = None) -> go.Figure:
    """Apply the same legible surface, axes and hover styles to each chart."""
    figure.update_layout(
        template='plotly_white', paper_bgcolor=PAPER, plot_bgcolor=PAPER,
        font={'family': 'Inter, Segoe UI, sans-serif', 'color': MUTED, 'size': 12},
        hoverlabel={'bgcolor': PAPER, 'bordercolor': BORDER, 'font_color': INK},
        colorway=CHART_COLORS,
    )
    if height is not None:
        figure.update_layout(height=height)
    figure.update_xaxes(gridcolor=BORDER, zeroline=False, automargin=True)
    figure.update_yaxes(gridcolor=BORDER, zeroline=False, automargin=True)
    return figure
