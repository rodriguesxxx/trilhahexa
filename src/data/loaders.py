
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

PROCESSED_DIR = Path("data/processed")


@st.cache_data(ttl=300)
def load_dataset(name: str) -> pd.DataFrame:
    parquet_path = PROCESSED_DIR / f"{name}.parquet"
    csv_path = PROCESSED_DIR / f"{name}.csv"

    if parquet_path.exists():
        return pd.read_parquet(parquet_path)

    if csv_path.exists():
        return pd.read_csv(csv_path)

    return pd.DataFrame()


@st.cache_data(ttl=300)
def load_all_data() -> dict[str, pd.DataFrame]:
    return {
        "standings": load_dataset("standings"),
        "matches": load_dataset("matches"),
        "knockout_matches": load_dataset("knockout_matches"),
        "players": load_dataset("players"),
        "teams": load_dataset("teams"),
        "brazil_matches": load_dataset("brazil_matches"),
        "chart_metrics": load_dataset("chart_metrics"),
        "group_summary": load_dataset("group_summary"),
        "team_matches": load_dataset("team_matches"),
        "team_result_summary": load_dataset("team_result_summary"),
    }


def available_groups(standings: pd.DataFrame) -> list[str]:
    if standings.empty or "group" not in standings:
        return ["Todos"]
    groups = sorted(str(group) for group in standings["group"].dropna().unique())
    return ["Todos", *[f"Grupo {group}" for group in groups]]


def available_teams(standings: pd.DataFrame) -> list[str]:
    if standings.empty or "team" not in standings:
        return ["Todas"]
    teams = sorted(str(team) for team in standings["team"].dropna().unique())
    ordered = ["Brazil"] if "Brazil" in teams else []
    ordered.extend(team for team in teams if team != "Brazil")
    return ["Todas", *ordered]


def parse_group_filter(label: str) -> str | None:
    if label == "Todos":
        return None
    return label.replace("Grupo ", "").strip()
