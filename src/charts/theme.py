
from __future__ import annotations

import plotly.graph_objects as go

BRAZIL_GREEN = "#009739"
BRAZIL_YELLOW = "#FEDD00"
BRAZIL_BLUE = "#012169"
TEXT = "#111827"
MUTED = "#6B7280"
GRID = "#E5E7EB"
PALETTE = ["#009739", "#012169", "#FEDD00", "#4B5563", "#60A5FA", "#34D399", "#F59E0B", "#EF4444"]


def apply_default_layout(fig, title: str):
    fig.update_layout(
        title=title,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=60, b=30),
        font=dict(family="Arial", size=13),
        title_font=dict(size=20, color=TEXT),
        legend_title_text="",
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, title_font=dict(color=TEXT), tickfont=dict(color=TEXT))
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, title_font=dict(color=TEXT), tickfont=dict(color=TEXT))
    return fig


def empty_figure(title: str, message: str = "Sem dados para este recorte.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=16, color=MUTED),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=360)
    return apply_default_layout(fig, title)
