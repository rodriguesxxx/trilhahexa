
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.charts.brazil import brazil_progress_line
from src.ui.components import render_chart, render_empty_state, render_section_title
from src.ui.sports_cards import prepare_match_cards, render_match_date_section


def render(data: dict[str, pd.DataFrame]) -> None:
    brazil_matches = data["brazil_matches"]
    matches = data["matches"]
    standings = data["standings"]
    teams = data["teams"]
    if brazil_matches.empty:
        render_empty_state(
            "Sem partidas do Brasil neste conjunto.",
            "O resumo será exibido quando houver jogos registrados.",
        )
        return

    render_section_title("Brasil", "Resumo visual da campanha brasileira.")
    brazil_row = standings[standings["team"].eq("Brazil")] if not standings.empty else pd.DataFrame()
    if not brazil_row.empty:
        row = brazil_row.iloc[0]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Pontos", int(row["points"]))
        col2.metric("Vitórias", int(row["wins"]))
        col3.metric("Saldo", int(row["goal_difference"]))
        col4.metric("Gols marcados", int(row["goals_for"]))

    render_chart(brazil_progress_line(brazil_matches))

    render_section_title("Jogos do Brasil")
    brazil_full_matches = matches[(matches["home_team"].eq("Brazil")) | (matches["away_team"].eq("Brazil"))]
    if brazil_full_matches.empty:
        render_empty_state("Não há jogos disponíveis para esta seleção.")
        return
    card_data = prepare_match_cards(brazil_full_matches, teams).sort_values(["date_sort", "match_id"], ascending=[False, True])
    for date_label, date_matches in card_data.groupby("date_display", sort=False):
        render_match_date_section(str(date_label), date_matches)
