
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.charts.theme import BRAZIL_GREEN, BRAZIL_YELLOW, empty_figure, apply_default_layout
from src.data.transformers import team_pt


def _prepare(standings: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return standings
    df = standings.copy()
    df["Seleção"] = df["team"].map(team_pt)
    df["Grupo"] = "Grupo " + df["group"].astype(str)
    df["Pontos"] = pd.to_numeric(df["points"], errors="coerce").fillna(0)
    df["Jogos"] = pd.to_numeric(df["played"], errors="coerce").fillna(0)
    df["Saldo de gols"] = pd.to_numeric(df["goal_difference"], errors="coerce").fillna(0)
    df["Gols marcados"] = pd.to_numeric(df["goals_for"], errors="coerce").fillna(0)
    df["Gols sofridos"] = pd.to_numeric(df["goals_against"], errors="coerce").fillna(0)
    return df


def heatmap_classification(standings: pd.DataFrame) -> go.Figure:
    title = "Mapa de calor da classificação"
    df = _prepare(standings)
    if df.empty:
        return empty_figure(title)

    metrics = ["Pontos", "Saldo de gols", "Gols marcados", "Gols sofridos"]
    matrix = df.set_index("Seleção")[metrics]
    fig = px.imshow(
        matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=["#F8FAFC", "#BFDBFE", BRAZIL_GREEN],
        labels=dict(x="Indicador", y="Seleção", color="Valor"),
    )
    for idx, team in enumerate(matrix.index):
        if team == "Brasil":
            fig.add_shape(
                type="rect",
                x0=-0.5,
                x1=len(metrics) - 0.5,
                y0=idx - 0.5,
                y1=idx + 0.5,
                line=dict(color=BRAZIL_YELLOW, width=3),
            )
    fig.update_traces(hovertemplate="Seleção: %{y}<br>Indicador: %{x}<br>Valor: %{z}<extra></extra>")
    return apply_default_layout(fig, title)


def goal_difference_bar(standings: pd.DataFrame) -> go.Figure:
    title = "Saldo de gols por seleção"
    df = _prepare(standings)
    if df.empty:
        return empty_figure(title)
    df = df.sort_values("Saldo de gols", ascending=False).head(18)
    colors = [BRAZIL_GREEN if team == "Brasil" else "#2563EB" for team in df["Seleção"]]
    fig = px.bar(
        df,
        x="Seleção",
        y="Saldo de gols",
        color="Seleção",
        color_discrete_sequence=colors,
        labels={"Seleção": "Seleção", "Saldo de gols": "Saldo de gols"},
        hover_data={"Grupo": True, "Pontos": True, "Seleção": True},
    )
    fig.update_traces(marker_color=colors, hovertemplate="Seleção: %{x}<br>Saldo: %{y}<extra></extra>")
    fig.update_layout(showlegend=False)
    fig.update_xaxes(tickangle=-35)
    return apply_default_layout(fig, title)
