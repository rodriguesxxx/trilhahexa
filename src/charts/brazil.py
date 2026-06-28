
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.charts.theme import BRAZIL_BLUE, BRAZIL_GREEN, empty_figure, apply_default_layout


def brazil_progress_line(brazil_matches: pd.DataFrame) -> go.Figure:
    title = "Evolução do Brasil"
    if brazil_matches.empty:
        return empty_figure(title, "Não há jogos do Brasil disponíveis neste conjunto.")
    df = brazil_matches.copy()
    df["Jogo"] = range(1, len(df) + 1)
    df["Pontos acumulados"] = pd.to_numeric(df["cumulative_points"], errors="coerce").fillna(0)
    df["Saldo acumulado"] = pd.to_numeric(df["cumulative_goal_difference"], errors="coerce").fillna(0)
    long_df = df.melt(
        id_vars=["Jogo", "opponent"],
        value_vars=["Pontos acumulados", "Saldo acumulado"],
        var_name="Indicador",
        value_name="Valor",
    )
    fig = px.line(
        long_df,
        x="Jogo",
        y="Valor",
        color="Indicador",
        markers=True,
        color_discrete_map={"Pontos acumulados": BRAZIL_GREEN, "Saldo acumulado": BRAZIL_BLUE},
        hover_data={"opponent": True},
        labels={"Jogo": "Jogo", "Valor": "Valor", "opponent": "Adversário"},
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=8))
    return apply_default_layout(fig, title)
