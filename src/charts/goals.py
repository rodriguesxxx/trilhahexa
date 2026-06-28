
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.charts.theme import empty_figure, apply_default_layout
from src.data.transformers import team_pt


def goals_treemap(standings: pd.DataFrame) -> go.Figure:
    title = "Gols por grupo e seleção"
    if standings.empty:
        return empty_figure(title)
    df = standings.copy()
    df["Grupo"] = "Grupo " + df["group"].astype(str)
    df["Seleção"] = df["team"].map(team_pt)
    df["Gols marcados"] = pd.to_numeric(df["goals_for"], errors="coerce").fillna(0)
    if df["Gols marcados"].sum() == 0:
        return empty_figure(title)
    fig = px.treemap(
        df,
        path=["Grupo", "Seleção"],
        values="Gols marcados",
        color="Gols marcados",
        color_continuous_scale=["#E0F2FE", "#60A5FA", "#009739"],
        hover_data={"Gols marcados": True},
    )
    fig.update_traces(hovertemplate="%{label}<br>Gols marcados: %{value}<extra></extra>")
    return apply_default_layout(fig, title)
