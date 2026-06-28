
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.loaders import available_groups, parse_group_filter
from src.ui.components import display_standings_table, render_empty_state, render_section_title
from src.ui.sports_cards import prepare_standings_cards, render_group_card


def render(data: dict[str, pd.DataFrame]) -> None:
    standings = data["standings"]
    group_summary = data["group_summary"]
    teams = data["teams"]
    if standings.empty:
        render_empty_state("Dados não disponíveis.", "A classificação será exibida quando houver dados processados.")
        return

    group_label = st.selectbox("Grupo", available_groups(standings), index=0)
    group = parse_group_filter(group_label)
    filtered = standings[standings["group"].eq(group)] if group else standings
    card_data = prepare_standings_cards(filtered, teams)

    render_section_title("Classificação por grupo", "Cards compactos com pontos, campanha e saldo.")
    groups = sorted(card_data["group"].dropna().unique())
    for row_start in range(0, len(groups), 2):
        columns = st.columns(2)
        for offset, group_name in enumerate(groups[row_start : row_start + 2]):
            with columns[offset]:
                render_group_card(card_data[card_data["group"].eq(group_name)], f"Grupo {group_name}")

    with st.expander("Ver tabela detalhada"):
        st.dataframe(display_standings_table(filtered), width="stretch", hide_index=True)

    if not group_summary.empty:
        summary = group_summary.copy()
        summary["Grupo"] = "Grupo " + summary["group"].astype(str)
        summary = summary.rename(
            columns={
                "teams_count": "Seleções",
                "matches_count": "Jogos",
                "finished_matches": "Jogos finalizados",
                "total_goals": "Total de gols",
                "average_goals": "Média de gols",
            }
        )
        if group:
            summary = summary[summary["group"].eq(group)]
        with st.expander("Resumo estatístico dos grupos"):
            st.dataframe(
                summary[["Grupo", "Seleções", "Jogos", "Jogos finalizados", "Total de gols", "Média de gols"]],
                width="stretch",
                hide_index=True,
            )
