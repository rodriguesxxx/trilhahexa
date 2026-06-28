
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.loaders import available_groups, available_teams, parse_group_filter
from src.ui.components import display_matches_table, format_team_option, render_empty_state, render_section_title
from src.ui.sports_cards import prepare_match_cards, render_match_date_section


def render(data: dict[str, pd.DataFrame]) -> None:
    matches = data["matches"]
    standings = data["standings"]
    teams = data["teams"]
    if matches.empty:
        render_empty_state("Dados não disponíveis.", "A lista de jogos será exibida quando houver partidas registradas.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        group_label = st.selectbox("Grupo", available_groups(standings), index=0)
    with col2:
        team = st.selectbox("Seleção", available_teams(standings), index=0, format_func=format_team_option)
    with col3:
        statuses = ["Todos", "Finalizado", "Agendado"]
        status_label = st.selectbox("Status", statuses, index=0)

    filtered = matches.copy()
    group = parse_group_filter(group_label)
    if group:
        filtered = filtered[filtered["group"].eq(group)]
    if team != "Todas":
        filtered = filtered[(filtered["home_team"].eq(team)) | (filtered["away_team"].eq(team))]
    if status_label != "Todos":
        status_value = {"Finalizado": "finished", "Agendado": "scheduled"}[status_label]
        filtered = filtered[filtered["status"].eq(status_value)]

    render_section_title("Jogos", "Resultados agrupados por data, do mais recente ao mais antigo.")
    if filtered.empty:
        render_empty_state("Sem jogos para este recorte.", "Ajuste os filtros para visualizar outras partidas.")
    else:
        card_data = prepare_match_cards(filtered, teams)
        card_data = card_data.sort_values(["date_sort", "match_id"], ascending=[False, True])
        for date_label, date_matches in card_data.groupby("date_display", sort=False):
            render_match_date_section(str(date_label), date_matches)

        with st.expander("Ver tabela detalhada"):
            st.dataframe(display_matches_table(filtered), width="stretch", hide_index=True)
