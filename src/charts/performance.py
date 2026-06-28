
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.charts.theme import BRAZIL_GREEN, PALETTE, empty_figure, apply_default_layout
from src.data.transformers import team_pt


def _prepare(standings: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return standings
    df = standings.copy()
    df["Seleção"] = df["team"].map(team_pt)
    df["Grupo"] = "Grupo " + df["group"].astype(str)
    df["Gols marcados"] = pd.to_numeric(df["goals_for"], errors="coerce").fillna(0)
    df["Gols sofridos"] = pd.to_numeric(df["goals_against"], errors="coerce").fillna(0)
    df["Pontos"] = pd.to_numeric(df["points"], errors="coerce").fillna(0)
    df["Vitórias"] = pd.to_numeric(df["wins"], errors="coerce").fillna(0)
    df["Destaque"] = df["team"].eq("Brazil").map({True: "Brasil", False: "Demais seleções"})
    return df


def attack_defense_scatter(standings: pd.DataFrame) -> go.Figure:
    title = "Ataque x defesa"
    df = _prepare(standings)
    if df.empty:
        return empty_figure(title)
    size = df["Pontos"].clip(lower=1)
    fig = px.scatter(
        df,
        x="Gols marcados",
        y="Gols sofridos",
        size=size,
        color="Destaque",
        color_discrete_map={"Brasil": BRAZIL_GREEN, "Demais seleções": "#2563EB"},
        hover_name="Seleção",
        hover_data={"Grupo": True, "Pontos": True, "Vitórias": True, "Destaque": False},
        labels={"Gols marcados": "Gols marcados", "Gols sofridos": "Gols sofridos"},
    )
    fig.update_traces(marker=dict(line=dict(width=1, color="#FFFFFF")), selector=dict(mode="markers"))
    return apply_default_layout(fig, title)


def result_distribution_donut(standings: pd.DataFrame) -> go.Figure:
    title = "Distribuição de resultados"
    if standings.empty:
        return empty_figure(title)
    values = {
        "Vitórias": pd.to_numeric(standings["wins"], errors="coerce").fillna(0).sum(),
        "Empates": pd.to_numeric(standings["draws"], errors="coerce").fillna(0).sum(),
        "Derrotas": pd.to_numeric(standings["losses"], errors="coerce").fillna(0).sum(),
    }
    if sum(values.values()) == 0:
        return empty_figure(title)
    df = pd.DataFrame({"Resultado": list(values.keys()), "Total": list(values.values())})
    fig = px.pie(
        df,
        names="Resultado",
        values="Total",
        hole=0.48,
        color="Resultado",
        color_discrete_map={"Vitórias": BRAZIL_GREEN, "Empates": "#F59E0B", "Derrotas": "#EF4444"},
    )
    fig.update_traces(textposition="inside", textinfo="percent+label", hovertemplate="%{label}: %{value}<extra></extra>")
    return apply_default_layout(fig, title)
