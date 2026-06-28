
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.ui.components import display_matches_table, render_empty_state, render_section_title
from src.ui.sports_cards import STAGE_LABELS, prepare_match_cards, render_match_card

STAGE_GROUPS = [
    ("16 avos de final", {"Round of 32"}),
    ("Oitavas de final", {"Round of 16"}),
    ("Quartas de final", {"Quarterfinals"}),
    ("Semifinais", {"Semifinals", "Semi-finals"}),
    ("Disputa do 3º lugar", {"Third-place match", "Third place match"}),
    ("Final", {"Final"}),
]


def _stage_matches(matches: pd.DataFrame, stages: set[str]) -> pd.DataFrame:
    return matches[matches["stage"].isin(stages)]


def _render_stage_cards(matches: pd.DataFrame) -> None:
    if matches.empty:
        render_empty_state("Sem jogos nesta etapa.", "Os confrontos aparecerão aqui quando forem registrados.")
        return

    columns = st.columns(2)
    for index, (_, match) in enumerate(matches.iterrows()):
        with columns[index % 2]:
            st.markdown(render_match_card(match), unsafe_allow_html=True)


def render(data: dict[str, pd.DataFrame]) -> None:
    knockout_matches = data.get("knockout_matches", pd.DataFrame())
    teams = data.get("teams", pd.DataFrame())

    render_section_title(
        "Chaveamento",
        "Fases eliminatórias organizadas por etapa.",
    )

    if knockout_matches.empty:
        render_empty_state(
            "Chaveamento sem jogos registrados.",
            "As fases eliminatórias serão exibidas quando os confrontos estiverem disponíveis.",
        )
        return

    card_data = prepare_match_cards(knockout_matches, teams)
    card_data = card_data.sort_values(["date_sort", "match_id"], ascending=[True, True])

    if card_data["status"].eq("finished").sum() == 0:
        st.caption("Jogos sem placar aparecem como agendados.")

    for label, stages in STAGE_GROUPS:
        stage_data = _stage_matches(card_data, stages)
        count = len(stage_data)
        expander_label = f"{label} ({count} jogo{'s' if count != 1 else ''})"
        with st.expander(expander_label, expanded=False):
            _render_stage_cards(stage_data)

    extra_stages = sorted(set(card_data["stage"]) - set().union(*(stages for _, stages in STAGE_GROUPS)))
    for stage in extra_stages:
        stage_data = card_data[card_data["stage"].eq(stage)]
        with st.expander(f"{STAGE_LABELS.get(stage, stage)} ({len(stage_data)} jogos)", expanded=False):
            _render_stage_cards(stage_data)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(display_matches_table(knockout_matches), width="stretch", hide_index=True)
