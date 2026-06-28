
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.charts.theme import BRAZIL_BLUE, BRAZIL_GREEN, empty_figure, apply_default_layout
from src.data.transformers import team_pt


def _selected_team_matches(team_matches: pd.DataFrame, team: str) -> pd.DataFrame:
    if team_matches.empty or "team" not in team_matches:
        return pd.DataFrame()
    df = team_matches[team_matches["team"].eq(team)].copy()
    if df.empty:
        return df
    df["Seleção"] = df["team"].map(team_pt)
    df["Adversário"] = df["opponent"].map(team_pt)
    df["Fase"] = df["phase"].map({"Group stage": "Fase de grupos"}).fillna(df["phase"])
    df["Jogo"] = df["match_order"].map(lambda value: f"Jogo {int(value)}")
    df["Partida"] = df["Jogo"] + " - " + df["Adversário"]
    df["Gols marcados"] = pd.to_numeric(df["goals_for"], errors="coerce").fillna(0)
    df["Gols sofridos"] = pd.to_numeric(df["goals_against"], errors="coerce").fillna(0)
    df["Saldo"] = pd.to_numeric(df["goal_difference"], errors="coerce").fillna(0)
    df["Pontos"] = pd.to_numeric(df["points_earned"], errors="coerce").fillna(0)
    df["Pontos acumulados"] = pd.to_numeric(df["accumulated_points"], errors="coerce").fillna(0)
    df["Saldo acumulado"] = pd.to_numeric(df["accumulated_goal_difference"], errors="coerce").fillna(0)
    df["Resultado"] = df["result"]
    df["Placar"] = df["score_label"]
    return df.sort_values("match_order")


def team_xray_heatmap(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Raio-X da seleção"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")

    metrics = ["Gols marcados", "Gols sofridos", "Saldo", "Pontos"]
    matrix = df.set_index("Partida")[metrics]
    fig = px.imshow(
        matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=["#F8FAFC", "#BFDBFE", BRAZIL_GREEN],
        labels=dict(x="Indicador", y="Partida", color="Valor"),
    )
    fig.update_traces(hovertemplate="Partida: %{y}<br>Indicador: %{x}<br>Valor: %{z}<extra></extra>")
    return apply_default_layout(fig, title)


def team_goal_difference_bar(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Saldo por jogo"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")
    colors = [BRAZIL_GREEN if value >= 0 else "#EF4444" for value in df["Saldo"]]
    fig = px.bar(
        df,
        x="Partida",
        y="Saldo",
        labels={"Partida": "Partida", "Saldo": "Saldo de gols"},
        hover_data={"Adversário": True, "Placar": True, "Resultado": True},
    )
    fig.update_traces(marker_color=colors, hovertemplate="Partida: %{x}<br>Saldo: %{y}<extra></extra>")
    fig.update_layout(showlegend=False)
    fig.update_xaxes(tickangle=-25)
    return apply_default_layout(fig, title)


def team_attack_defense_profile(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Perfil ataque-defesa"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")
    size = df["Pontos"].clip(lower=1)
    fig = px.scatter(
        df,
        x="Gols marcados",
        y="Gols sofridos",
        size=size,
        color="Resultado",
        color_discrete_map={"Vitória": BRAZIL_GREEN, "Empate": "#F59E0B", "Derrota": "#EF4444"},
        hover_name="Adversário",
        hover_data={"Placar": True, "Fase": True, "Resultado": True, "Pontos": True},
        labels={"Gols marcados": "Gols marcados", "Gols sofridos": "Gols sofridos"},
    )
    fig.update_traces(marker=dict(line=dict(width=1, color="#FFFFFF")))
    return apply_default_layout(fig, title)


def team_progress_line(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Evolução da seleção"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")
    long_df = df.melt(
        id_vars=["match_order", "Adversário"],
        value_vars=["Pontos acumulados", "Saldo acumulado"],
        var_name="Indicador",
        value_name="Valor",
    )
    fig = px.line(
        long_df,
        x="match_order",
        y="Valor",
        color="Indicador",
        markers=True,
        color_discrete_map={"Pontos acumulados": BRAZIL_GREEN, "Saldo acumulado": BRAZIL_BLUE},
        hover_data={"Adversário": True},
        labels={"match_order": "Jogo", "Valor": "Valor", "Adversário": "Adversário"},
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=8))
    return apply_default_layout(fig, title)


def team_result_distribution_donut(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Distribuição de resultados da seleção"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")
    values = df["Resultado"].value_counts().reindex(["Vitória", "Empate", "Derrota"], fill_value=0)
    if values.sum() == 0:
        return empty_figure(title, "Não há resultados disponíveis para esta seleção.")
    chart_df = pd.DataFrame({"Resultado": values.index, "Total": values.values})
    fig = px.pie(
        chart_df,
        names="Resultado",
        values="Total",
        hole=0.48,
        color="Resultado",
        color_discrete_map={"Vitória": BRAZIL_GREEN, "Empate": "#F59E0B", "Derrota": "#EF4444"},
    )
    fig.update_traces(textposition="inside", textinfo="percent+label", hovertemplate="%{label}: %{value}<extra></extra>")
    return apply_default_layout(fig, title)


def team_goals_treemap(team_matches: pd.DataFrame, team: str) -> go.Figure:
    title = "Gols da seleção por partida"
    df = _selected_team_matches(team_matches, team)
    if df.empty:
        return empty_figure(title, "Não há jogos disponíveis para esta seleção.")
    if df["Gols marcados"].sum() == 0:
        return empty_figure(title, "Não há gols marcados por esta seleção neste conjunto.")
    fig = px.treemap(
        df,
        path=["Fase", "Adversário"],
        values="Gols marcados",
        color="Gols marcados",
        color_continuous_scale=["#E0F2FE", "#60A5FA", BRAZIL_GREEN],
        hover_data={"Placar": True, "Resultado": True},
    )
    fig.update_traces(hovertemplate="%{label}<br>Gols marcados: %{value}<extra></extra>")
    return apply_default_layout(fig, title)
