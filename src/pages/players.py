
from __future__ import annotations

import pandas as pd
import streamlit as st

from src.ui.components import format_team_option, render_empty_state, render_kpi_card, render_section_title
from src.ui.sports_cards import SECTOR_ORDER, prepare_player_cards, render_player_grid


def _team_options(players: pd.DataFrame) -> list[str]:
    if players.empty or "team" not in players:
        return ["Todas"]
    teams = sorted(str(team) for team in players["team"].dropna().unique())
    ordered = ["Brazil"] if "Brazil" in teams else []
    ordered.extend(team for team in teams if team != "Brazil")
    return ["Todas", *ordered]


def _display_players_table(players: pd.DataFrame) -> pd.DataFrame:
    if players.empty:
        return players
    result = players.copy()
    result["Seleção"] = result["team_pt"]
    result["Grupo"] = result["group"].map(lambda value: f"Grupo {value}" if str(value) else "")
    result["Camisa"] = result["squad_number"]
    result["Posição"] = result["position_pt"]
    result["Jogador"] = result["player"]
    result["Idade"] = result["age"]
    result["Jogos"] = result["caps"]
    result["Gols"] = result["goals"]
    result["Clube"] = result["club"]
    result["Técnico"] = result["coach"]
    return result[["Grupo", "Seleção", "Camisa", "Posição", "Jogador", "Idade", "Jogos", "Gols", "Clube", "Técnico"]]


def _render_team_squad(team_df: pd.DataFrame) -> None:
    if team_df.empty:
        render_empty_state("Sem jogadores para este recorte.", "Ajuste os filtros para visualizar outros elencos.")
        return

    coach = str(team_df["coach"].dropna().iloc[0]) if "coach" in team_df and not team_df["coach"].dropna().empty else ""
    group = str(team_df["group"].dropna().iloc[0]) if "group" in team_df and not team_df["group"].dropna().empty else ""
    if coach or group:
        context = " · ".join(part for part in [f"Grupo {group}" if group else "", f"Técnico: {coach}" if coach else ""] if part)
        st.caption(context)

    for sector in SECTOR_ORDER:
        sector_df = team_df[team_df["sector"].eq(sector)]
        if sector_df.empty:
            continue
        render_section_title(sector)
        render_player_grid(sector_df.sort_values(["squad_number", "player"], na_position="last"))


def render(data: dict[str, pd.DataFrame]) -> None:
    players = data.get("players", pd.DataFrame())
    teams = data.get("teams", pd.DataFrame())
    standings = data.get("standings", pd.DataFrame())

    render_section_title("Jogadores", "Elencos por seleção e posição.")

    if players.empty:
        render_empty_state(
            "Elencos não disponíveis.",
            "Os jogadores serão exibidos quando houver dados processados.",
        )
        return

    card_data = prepare_player_cards(players, teams)

    col1, col2 = st.columns(2)
    team_options = _team_options(card_data)
    default_team_index = team_options.index("Brazil") if "Brazil" in team_options else 0
    with col1:
        team_filter = st.selectbox("Seleção", team_options, index=default_team_index, format_func=format_team_option)
    with col2:
        sector_options = ["Todas", *[sector for sector in SECTOR_ORDER if sector in set(card_data["sector"])]]
        sector_filter = st.selectbox("Posição", sector_options, index=0)

    filtered = card_data.copy()
    if team_filter != "Todas":
        filtered = filtered[filtered["team"].eq(team_filter)]
    if sector_filter != "Todas":
        filtered = filtered[filtered["sector"].eq(sector_filter)]

    col1, col2, col3 = st.columns(3)
    with col1:
        render_kpi_card("Jogadores", len(filtered))
    with col2:
        render_kpi_card("Seleções", filtered["team"].nunique())
    with col3:
        render_kpi_card("Clubes", filtered["club"].nunique())

    if team_filter != "Todas":
        render_section_title(f"Elenco: {format_team_option(team_filter)}")
        _render_team_squad(filtered)
    else:
        render_section_title("Elencos por seleção")
        order_columns = ["group", "team", "squad_number", "player"]
        filtered = filtered.sort_values(order_columns, na_position="last")
        for team, team_df in filtered.groupby("team", sort=False):
            team_name = format_team_option(team)
            group = str(team_df["group"].dropna().iloc[0]) if not team_df["group"].dropna().empty else ""
            label = f"{team_name} · Grupo {group} · {len(team_df)} jogadores" if group else f"{team_name} · {len(team_df)} jogadores"
            with st.expander(label, expanded=team == "Brazil"):
                _render_team_squad(team_df)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(_display_players_table(filtered), width="stretch", hide_index=True)
