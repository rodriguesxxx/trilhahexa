
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data.transformers import team_pt
from src.ui.sports_cards import STAGE_LABELS


def load_css(path: str = "assets/styles/main.css") -> None:
    css_path = Path(path)
    if not css_path.exists():
        return

    css = css_path.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_page_title(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"<div class='dashboard-title'>{title}</div>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<div class='dashboard-subtitle'>{subtitle}</div>", unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str | None = None, accent: str | None = None) -> None:
    accent_html = f"<span>{accent}</span>" if accent else ""
    subtitle_html = f"<div class='page-header-subtitle'>{subtitle}</div>" if subtitle else ""
    st.markdown(
        f"""
        <section class='page-header'>
          <div>
            <div class='page-header-kicker'>{accent_html}</div>
            <h1>{title}</h1>
            {subtitle_html}
          </div>
          <div class='page-header-mark'>⚽</div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_app_header() -> None:
    html = """
    <header class='app-hero'>
      <div class='app-mark'>⚽</div>
      <div>
        <div class='dashboard-title'>Trilha do Hexa</div>
        <div class='dashboard-subtitle'>Dashboard analítico da Copa 2026</div>
      </div>
    </header>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_section_header(title: str, subtitle: str | None = None) -> None:
    render_section_title(title, subtitle)


def render_empty_state(title: str, message: str | None = None) -> None:
    message_html = f"<div class='empty-message'>{message}</div>" if message else ""
    st.markdown(
        f"<div class='empty-state'><strong>{title}</strong>{message_html}</div>",
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str | int | float, help_text: str | None = None) -> None:
    help_html = f"<div class='small-muted'>{help_text}</div>" if help_text else ""
    html = f"""
    <div class='kpi-card'>
        <div class='kpi-label'>{label}</div>
        <div class='kpi-value'>{value}</div>
        {help_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_section_title(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"<div class='section-title'>{title}</div>", unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<div class='section-subtitle'>{subtitle}</div>", unsafe_allow_html=True)


def render_chart(fig) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def render_data_status(status: dict | None) -> None:
    if not status:
        st.caption("Dados: atualização não informada.")
        return
    updated = status.get("last_successful_sync") or status.get("updated_at") or "Não informado"
    source = "Wikipedia" if "Wikipedia" in str(status.get("primary_source", "")) else status.get("primary_source", "Wikipedia")
    state = status.get("status") or "Não informado"
    state_label = {"ok": "atualizados", "warning": "parciais"}.get(str(state), str(state))
    st.caption(f"Última atualização: {updated} | Fonte: {source} | Dados: {state_label}")


def format_team_option(team: str) -> str:
    if team == "Todas":
        return "Todas"
    return team_pt(team)


def display_standings_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    result = df.copy()
    result["Seleção"] = result["team"].map(team_pt)
    result["Grupo"] = "Grupo " + result["group"].astype(str)
    columns = {
        "Grupo": "Grupo",
        "Seleção": "Seleção",
        "played": "Jogos",
        "wins": "Vitórias",
        "draws": "Empates",
        "losses": "Derrotas",
        "goals_for": "Gols marcados",
        "goals_against": "Gols sofridos",
        "goal_difference": "Saldo",
        "points": "Pontos",
    }
    return result[list(columns.keys())].rename(columns=columns)


def display_matches_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    result = df.copy()
    result["Mandante"] = result["home_team"].map(team_pt)
    result["Visitante"] = result["away_team"].map(team_pt)
    result["Grupo"] = result["group"].map(lambda value: f"Grupo {value}" if str(value) else "")
    result["Placar"] = result.apply(
        lambda row: "A disputar"
        if pd.isna(row.get("home_goals")) or pd.isna(row.get("away_goals"))
        else f"{int(row['home_goals'])} x {int(row['away_goals'])}",
        axis=1,
    )
    result["Status"] = result["status"].map({"finished": "Finalizado", "scheduled": "Agendado"}).fillna("Indefinido")
    result["Fase"] = result["stage"].map(STAGE_LABELS).fillna(result["stage"])
    columns = {
        "date": "Data",
        "Grupo": "Grupo",
        "Fase": "Fase",
        "Mandante": "Mandante",
        "Placar": "Placar",
        "Visitante": "Visitante",
        "venue": "Estádio",
        "city": "Cidade",
        "Status": "Status",
    }
    return result[list(columns.keys())].rename(columns=columns)
