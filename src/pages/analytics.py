
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.charts.brazil import brazil_progress_line
from src.charts.classification import goal_difference_bar, heatmap_classification
from src.charts.goals import goals_treemap
from src.charts.performance import attack_defense_scatter, result_distribution_donut
from src.charts.team_specific import (
    team_attack_defense_profile,
    team_goal_difference_bar,
    team_goals_treemap,
    team_progress_line,
    team_result_distribution_donut,
    team_xray_heatmap,
)
from src.data.loaders import available_groups, available_teams, parse_group_filter
from src.data.transformers import team_pt
from src.ui.chart_viewer import render_chart_card
from src.ui.components import (
    display_standings_table,
    format_team_option,
    render_empty_state,
    render_kpi_card,
    render_section_title,
)


def _filter_standings(standings: pd.DataFrame, group_label: str, team: str) -> pd.DataFrame:
    if standings.empty:
        return standings
    filtered = standings.copy()
    group = parse_group_filter(group_label)
    if group:
        filtered = filtered[filtered["group"].eq(group)]
    if team != "Todas":
        filtered = filtered[filtered["team"].eq(team)]
    return filtered


def _render_overview_kpis(standings: pd.DataFrame, matches: pd.DataFrame) -> None:
    total_teams = standings["team"].nunique() if not standings.empty else 0
    total_matches = len(matches) if not matches.empty else 0
    total_goals = int(matches["total_goals"].fillna(0).sum()) if not matches.empty and "total_goals" in matches else 0
    col1, col2, col3 = st.columns(3)
    with col1:
        render_kpi_card("Seleções analisadas", total_teams)
    with col2:
        render_kpi_card("Jogos registrados", total_matches)
    with col3:
        render_kpi_card("Total de gols", total_goals)


def _render_general_charts(filtered: pd.DataFrame, brazil_matches: pd.DataFrame) -> None:
    render_section_title("Análises da Copa 2026", "Os filtros afetam os gráficos quando aplicável.")
    col1, col2 = st.columns(2)
    with col1:
        render_chart_card(
            "Mapa de calor da classificação",
            heatmap_classification(filtered),
            "Compara pontos, saldo, gols marcados e gols sofridos por seleção.",
            key="analytics_heatmap_classification",
        )
    with col2:
        render_chart_card(
            "Saldo de gols por seleção",
            goal_difference_bar(filtered),
            "Ordena as seleções pelo equilíbrio entre ataque e defesa.",
            key="analytics_goal_difference",
        )

    col3, col4 = st.columns(2)
    with col3:
        render_chart_card(
            "Ataque x defesa",
            attack_defense_scatter(filtered),
            "Mostra quem marca mais, sofre menos e soma mais pontos.",
            key="analytics_attack_defense",
        )
    with col4:
        render_chart_card(
            "Distribuição de resultados",
            result_distribution_donut(filtered),
            "Resume a proporção de vitórias, empates e derrotas no recorte.",
            key="analytics_result_distribution",
        )

    col5, col6 = st.columns(2)
    with col5:
        render_chart_card(
            "Evolução do Brasil",
            brazil_progress_line(brazil_matches),
            "Acompanha pontos e saldo acumulados do Brasil jogo a jogo.",
            key="analytics_brazil_progress",
        )
    with col6:
        render_chart_card(
            "Gols por grupo e seleção",
            goals_treemap(filtered),
            "Distribui os gols marcados pela hierarquia grupo e seleção.",
            key="analytics_goals_treemap",
        )


def _render_team_kpis(standings: pd.DataFrame, team: str) -> None:
    if standings.empty:
        return
    row = standings[standings["team"].eq(team)]
    if row.empty:
        return
    item = row.iloc[0]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pontos", int(item["points"]))
    col2.metric("Vitórias", int(item["wins"]))
    col3.metric("Saldo", int(item["goal_difference"]))
    col4.metric("Gols marcados", int(item["goals_for"]))


def _render_team_charts(team_matches: pd.DataFrame, standings: pd.DataFrame, team: str) -> None:
    team_label = team_pt(team)
    render_section_title(f"Análise da Seleção: {team_label}", "Indicadores calculados a partir das partidas registradas.")
    _render_team_kpis(standings, team)

    selected_matches = team_matches[team_matches["team"].eq(team)] if not team_matches.empty else pd.DataFrame()
    if selected_matches.empty:
        render_empty_state("Sem partidas registradas para esta seleção.", "Os indicadores de classificação permanecem disponíveis quando houver dados.")

    col1, col2 = st.columns(2)
    with col1:
        render_chart_card(
            "Raio-X da seleção",
            team_xray_heatmap(team_matches, team),
            f"Desempenho jogo a jogo de {team_label}.",
            key=f"team_xray_{team}",
        )
    with col2:
        render_chart_card(
            "Saldo por jogo",
            team_goal_difference_bar(team_matches, team),
            f"Saldo de gols de {team_label} em cada partida.",
            key=f"team_goal_difference_{team}",
        )

    col3, col4 = st.columns(2)
    with col3:
        render_chart_card(
            "Perfil ataque-defesa",
            team_attack_defense_profile(team_matches, team),
            f"Gols marcados e sofridos por {team_label} em cada jogo.",
            key=f"team_attack_defense_{team}",
        )
    with col4:
        render_chart_card(
            "Evolução da seleção",
            team_progress_line(team_matches, team),
            f"Progressão acumulada de {team_label}.",
            key=f"team_progress_{team}",
        )

    col5, col6 = st.columns(2)
    with col5:
        render_chart_card(
            "Distribuição de resultados da seleção",
            team_result_distribution_donut(team_matches, team),
            f"Vitórias, empates e derrotas de {team_label}.",
            key=f"team_result_distribution_{team}",
        )
    with col6:
        render_chart_card(
            "Gols da seleção por partida",
            team_goals_treemap(team_matches, team),
            f"Distribuição dos gols de {team_label} por fase e adversário.",
            key=f"team_goals_treemap_{team}",
        )


def render(data: dict[str, pd.DataFrame]) -> None:
    standings = data["standings"]
    matches = data["matches"]
    brazil_matches = data["brazil_matches"]
    team_matches = data["team_matches"]

    if standings.empty:
        render_empty_state(
            "Dados não disponíveis.",
            "As análises serão exibidas quando houver dados processados.",
        )
        return

    _render_overview_kpis(standings, matches)

    f1, f2 = st.columns([1, 1])
    with f1:
        group_label = st.selectbox("Grupo", available_groups(standings), index=0)
    with f2:
        team = st.selectbox("Seleção", available_teams(standings), index=0, format_func=format_team_option)

    filtered = _filter_standings(standings, group_label, team)
    if filtered.empty and team == "Todas":
        render_empty_state("Sem dados para este recorte.", "Ajuste os filtros para visualizar as análises.")
        return

    if team == "Todas":
        _render_general_charts(filtered, brazil_matches)
    else:
        _render_team_charts(team_matches, standings, team)

    render_section_title("Dados do recorte")
    table_data = filtered if not filtered.empty else standings[standings["team"].eq(team)]
    st.dataframe(display_standings_table(table_data), width="stretch", hide_index=True)
