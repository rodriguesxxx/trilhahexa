
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from src.data.transformers import team_pt

STAGE_LABELS = {
    "Group stage": "Fase de grupos",
    "Round of 32": "16 avos de final",
    "Round of 16": "Oitavas de final",
    "Quarterfinals": "Quartas de final",
    "Semi-finals": "Semifinais",
    "Semifinals": "Semifinais",
    "Third-place match": "Disputa do 3º lugar",
    "Third place match": "Disputa do 3º lugar",
    "Final": "Final",
}

SECTOR_ORDER = ["Goleiros", "Defesa", "Meio-campo", "Ataque", "Sem posição"]


def _safe(value) -> str:
    if pd.isna(value):
        return ""
    return escape(str(value))


def _render_html(html: str) -> None:
    if hasattr(st, "html"):
        st.html(html)
        return
    st.markdown(html, unsafe_allow_html=True)


def _flag_html(flag_url: str | None, team_name: str) -> str:
    if flag_url:
        return f"<img class='team-flag' src='{_safe(flag_url)}' alt='Bandeira de {_safe(team_name)}'>"
    return "<span class='team-flag team-flag-fallback' aria-hidden='true'></span>"


def render_flag(team_or_row) -> str:
    if isinstance(team_or_row, pd.Series):
        team_name = team_or_row.get("team_pt") or team_or_row.get("team") or ""
        return _flag_html(team_or_row.get("flag_url", ""), str(team_name))
    return "<span class='team-flag team-flag-fallback'>•</span>"


def render_team_badge(team_or_row) -> str:
    if isinstance(team_or_row, pd.Series):
        team_name = team_or_row.get("team_pt") or team_pt(team_or_row.get("team", ""))
        return f"<span class='team-badge'>{render_flag(team_or_row)}<span>{_safe(team_name)}</span></span>"
    return f"<span class='team-badge'><span>{_safe(team_or_row)}</span></span>"


def render_brazil_highlight() -> str:
    return "<span class='brazil-pill'>Brasil</span>"


def render_status_chip(status: str) -> str:
    label = {"finished": "Finalizado", "scheduled": "Agendado"}.get(str(status), "Indefinido")
    return f"<span class='status-chip status-{_safe(status)}'>{_safe(label)}</span>"


def render_phase_chip(stage: str, group: str | None = None) -> str:
    phase = STAGE_LABELS.get(str(stage), str(stage or ""))
    group_value = "" if group is None or pd.isna(group) else str(group).strip()
    prefix = f"Grupo {group_value} · " if group_value else ""
    return f"<span class='phase-chip'>{_safe(prefix + phase)}</span>"


def render_compact_stat(label: str, value) -> str:
    return f"<span class='compact-stat'><span>{_safe(label)}</span><strong>{_safe(value)}</strong></span>"


def prepare_standings_cards(standings: pd.DataFrame, teams: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return standings
    result = standings.copy()
    metadata_columns = ["team", "team_pt", "flag_url", "country_code"]
    if not teams.empty:
        result = result.merge(teams[metadata_columns].drop_duplicates("team"), on="team", how="left")
    else:
        result["team_pt"] = result["team"].map(team_pt)
        result["flag_url"] = ""
        result["country_code"] = ""
    result["team_pt"] = result["team_pt"].fillna(result["team"].map(team_pt))
    result["flag_url"] = result["flag_url"].fillna("")
    return result


def render_team_row(team_row: pd.Series, rank: int) -> str:
    is_brazil = team_row.get("team") == "Brazil"
    qualification = str(team_row.get("qualification_status", ""))
    is_qualified = "Advance" in qualification
    classes = ["group-team-row"]
    if is_brazil:
        classes.append("is-brazil")
    if is_qualified:
        classes.append("is-qualified")
    team_name = team_row.get("team_pt") or team_pt(team_row.get("team", ""))
    row = pd.Series({"team": team_row.get("team"), "team_pt": team_name, "flag_url": team_row.get("flag_url", "")})
    return f"""
    <div class='{" ".join(classes)}'>
      <div class='team-main'>
        <span class='rank'>{rank}</span>
        {render_team_badge(row)}
      </div>
      <div class='team-stats'>
        {render_compact_stat("Pts", int(team_row.get("points", 0)))}
        {render_compact_stat("J", int(team_row.get("played", 0)))}
        {render_compact_stat("V", int(team_row.get("wins", 0)))}
        {render_compact_stat("E", int(team_row.get("draws", 0)))}
        {render_compact_stat("D", int(team_row.get("losses", 0)))}
        {render_compact_stat("SG", f"{int(team_row.get('goal_difference', 0)):+d}")}
      </div>
    </div>
    """


def render_group_card(group_df: pd.DataFrame, group_name: str) -> None:
    if group_df.empty:
        return
    sorted_group = group_df.sort_values(["points", "goal_difference", "goals_for"], ascending=False)
    rows = "\n".join(render_team_row(row, index + 1) for index, (_, row) in enumerate(sorted_group.iterrows()))
    _render_html(
        f"""
        <div class='group-card'>
          <div class='group-card-header'>
            <h3>{_safe(group_name)}</h3>
            <span>{len(sorted_group)} seleções</span>
          </div>
          <div class='group-card-rows'>{rows}</div>
        </div>
        """
    )


def prepare_match_cards(matches: pd.DataFrame, teams: pd.DataFrame) -> pd.DataFrame:
    if matches.empty:
        return matches
    result = matches.copy()
    team_meta = teams[["team", "team_pt", "flag_url"]].drop_duplicates("team") if not teams.empty else pd.DataFrame()
    if not team_meta.empty:
        home_meta = team_meta.rename(
            columns={"team": "home_team", "team_pt": "home_team_pt", "flag_url": "home_flag_url"}
        )
        away_meta = team_meta.rename(
            columns={"team": "away_team", "team_pt": "away_team_pt", "flag_url": "away_flag_url"}
        )
        result = result.merge(home_meta, on="home_team", how="left").merge(away_meta, on="away_team", how="left")
    else:
        result["home_team_pt"] = result["home_team"].map(team_pt)
        result["away_team_pt"] = result["away_team"].map(team_pt)
        result["home_flag_url"] = ""
        result["away_flag_url"] = ""
    result["home_team_pt"] = result["home_team_pt"].fillna(result["home_team"].map(team_pt))
    result["away_team_pt"] = result["away_team_pt"].fillna(result["away_team"].map(team_pt))
    result["home_flag_url"] = result["home_flag_url"].fillna("")
    result["away_flag_url"] = result["away_flag_url"].fillna("")
    result["date_display"] = result.get("date_display", "Data não informada")
    result["date_sort"] = result.get("date_sort", "")
    result["score_label"] = result.get("score_label", "A disputar")
    return result


def prepare_player_cards(players: pd.DataFrame, teams: pd.DataFrame) -> pd.DataFrame:
    if players.empty:
        return players
    result = players.copy()
    team_meta = teams[["team", "team_pt", "flag_url"]].drop_duplicates("team") if not teams.empty else pd.DataFrame()
    if not team_meta.empty:
        result = result.merge(team_meta, on="team", how="left")
    else:
        result["team_pt"] = result["team"].map(team_pt)
        result["flag_url"] = ""
    result["team_pt"] = result["team_pt"].fillna(result["team"].map(team_pt))
    result["flag_url"] = result["flag_url"].fillna("")
    return result


def _stat_text(value) -> str:
    return "-" if pd.isna(value) else str(int(value))


def render_player_card(player: pd.Series) -> str:
    is_brazil = player.get("team") == "Brazil"
    number = _stat_text(player.get("squad_number"))
    captain = "<span class='captain-chip'>Capitão</span>" if bool(player.get("is_captain")) else ""
    classes = "player-card is-brazil" if is_brazil else "player-card"
    return f"""
    <div class='{classes}'>
      <div class='player-card-top'>
        <span class='player-number'>{_safe(number)}</span>
        <span class='player-position'>{_safe(player.get("position_pt", ""))}</span>
      </div>
      <div class='player-name'>{_safe(player.get("player", ""))}</div>
      <div class='player-team-line'>
        {_flag_html(player.get("flag_url", ""), player.get("team_pt", ""))}
        <span>{_safe(player.get("team_pt", ""))}</span>
        {captain}
      </div>
      <div class='player-club'>{_safe(player.get("club", "") or "Clube não informado")}</div>
      <div class='player-stats'>
        {render_compact_stat("Idade", _stat_text(player.get("age")))}
        {render_compact_stat("Jogos", _stat_text(player.get("caps")))}
        {render_compact_stat("Gols", _stat_text(player.get("goals")))}
      </div>
    </div>
    """


def render_player_grid(players_df: pd.DataFrame) -> None:
    if players_df.empty:
        _render_html("<div class='empty-state'><strong>Sem jogadores para este recorte.</strong></div>")
        return
    cards = "\n".join(render_player_card(row) for _, row in players_df.iterrows())
    _render_html(f"<div class='player-grid'>{cards}</div>")


def _score_parts(match: pd.Series) -> tuple[str, str]:
    if pd.isna(match.get("home_goals")) or pd.isna(match.get("away_goals")):
        return "-", "-"
    return str(int(match["home_goals"])), str(int(match["away_goals"]))


def render_match_card(match: pd.Series) -> str:
    home_score, away_score = _score_parts(match)
    is_brazil = match.get("home_team") == "Brazil" or match.get("away_team") == "Brazil"
    classes = "match-card is-brazil" if is_brazil else "match-card"
    return f"""
    <div class='{classes}'>
      <div class='match-meta'>
        {render_phase_chip(match.get("stage", ""), match.get("group", ""))}
        {render_status_chip(match.get("status", ""))}
      </div>
      <div class='match-score-row'>
        <div class='match-team home'>
          {_flag_html(match.get("home_flag_url", ""), match.get("home_team_pt", ""))}
          <span>{_safe(match.get("home_team_pt", ""))}</span>
        </div>
        <div class='score-box'>
          <strong>{_safe(home_score)}</strong>
          <span>x</span>
          <strong>{_safe(away_score)}</strong>
        </div>
        <div class='match-team away'>
          <span>{_safe(match.get("away_team_pt", ""))}</span>
          {_flag_html(match.get("away_flag_url", ""), match.get("away_team_pt", ""))}
        </div>
      </div>
    </div>
    """


def render_match_date_section(date: str, matches_df: pd.DataFrame) -> None:
    cards = "\n".join(render_match_card(row) for _, row in matches_df.iterrows())
    _render_html(
        f"""
        <section class='match-date-section'>
          <div class='match-date-title'>{_safe(date)}</div>
          <div class='match-card-list'>{cards}</div>
        </section>
        """
    )
