
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.data.loaders import load_all_data
from src.pages import analytics, bracket, brazil_path, groups, matches, players
from src.ui.components import load_css, render_app_header, render_data_status

st.set_page_config(
    page_title="Trilha do Hexa",
    page_icon="BR",
    layout="wide",
)

load_css()

PAGES = {
    "Brasil": brazil_path.render,
    "Análises": analytics.render,
    "Grupos": groups.render,
    "Chaveamento": bracket.render,
    "Histórico Jogos": matches.render,
    "Jogadores": players.render,
}


def _load_status() -> dict | None:
    for path in (Path("data/raw/scraping/metadata/scraping_status.json"), Path("data/metadata/scraping_status.json")):
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return None
    return None


selected_page = st.sidebar.radio("Navegação", list(PAGES.keys()), index=0)

render_app_header()
render_data_status(_load_status())

data = load_all_data()

try:
    PAGES[selected_page](data)
except Exception:
    st.error("Não foi possível renderizar esta página. Verifique os dados disponíveis.")
