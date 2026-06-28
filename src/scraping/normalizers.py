
from __future__ import annotations

import re

import pandas as pd

from src.scraping.cache import utc_now_iso

STANDINGS_COLUMNS = [
    "group",
    "team",
    "played",
    "wins",
    "draws",
    "losses",
    "goals_for",
    "goals_against",
    "goal_difference",
    "points",
    "qualification_status",
    "source_url",
    "scraped_at",
]

MATCH_COLUMNS = [
    "match_id",
    "group",
    "stage",
    "round_label",
    "date",
    "home_team",
    "away_team",
    "home_goals",
    "away_goals",
    "total_goals",
    "winner",
    "result",
    "venue",
    "city",
    "status",
    "source_url",
    "scraped_at",
]

PLAYER_COLUMNS = [
    "player_id",
    "team",
    "group",
    "squad_number",
    "position",
    "position_pt",
    "sector",
    "player",
    "birth_date",
    "age",
    "caps",
    "goals",
    "club",
    "coach",
    "is_captain",
    "source_url",
    "scraped_at",
]

POSITION_LABELS = {
    "GK": "Goleiro",
    "DF": "Defensor",
    "MF": "Meio-campista",
    "FW": "Atacante",
}

POSITION_SECTORS = {
    "GK": "Goleiros",
    "DF": "Defesa",
    "MF": "Meio-campo",
    "FW": "Ataque",
}

COLUMN_ALIASES = {
    "team": "team",
    "teams": "team",
    "teamvte": "team",
    "pld": "played",
    "played": "played",
    "w": "wins",
    "d": "draws",
    "l": "losses",
    "gf": "goals_for",
    "ga": "goals_against",
    "gd": "goal_difference",
    "pts": "points",
    "qualification": "qualification_status",
}


def clean_text(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value).replace("\xa0", " ")
    text = re.sub(r"\[[^\]]*\]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_team_name(value) -> str:
    text = clean_text(value)
    text = re.sub(r"\s*\([^)]*\)\s*$", "", text)
    text = re.sub(r"\s*(?:†|‡|\*)\s*$", "", text)
    return text.strip()


def parse_int(value) -> int:
    text = clean_text(value).replace("−", "-").replace("+", "")
    match = re.search(r"-?\d+", text)
    return int(match.group(0)) if match else 0


def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = {}
    for col in df.columns:
        key = re.sub(r"[^a-z0-9]+", "", str(col).lower())
        renamed[col] = COLUMN_ALIASES.get(key, str(col))
    return df.rename(columns=renamed)


def normalize_standings(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=STANDINGS_COLUMNS)
    result = _standardize_columns(df.copy())
    for column in STANDINGS_COLUMNS:
        if column not in result.columns:
            result[column] = ""

    result["team"] = result["team"].map(clean_team_name)
    result = result[result["team"].astype(bool)]

    for column in [
        "played",
        "wins",
        "draws",
        "losses",
        "goals_for",
        "goals_against",
        "goal_difference",
        "points",
    ]:
        result[column] = result[column].map(parse_int).astype(int)

    result["goal_difference"] = result["goals_for"] - result["goals_against"]
    result["qualification_status"] = result["qualification_status"].map(clean_text)
    result["group"] = result["group"].astype(str).str.upper()
    result["scraped_at"] = utc_now_iso()
    result = result[STANDINGS_COLUMNS]
    return result.drop_duplicates(subset=["group", "team"], keep="first").reset_index(drop=True)


def normalize_matches(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=MATCH_COLUMNS)
    result = df.copy()
    for column in MATCH_COLUMNS:
        if column not in result.columns:
            result[column] = ""

    result["group"] = result["group"].astype(str).str.upper()
    result["home_team"] = result["home_team"].map(clean_team_name)
    result["away_team"] = result["away_team"].map(clean_team_name)
    result["date"] = pd.to_datetime(result["date"], errors="coerce", format="mixed").dt.strftime("%Y-%m-%d")
    result["date"] = result["date"].fillna("")

    for column in ["home_goals", "away_goals", "total_goals"]:
        result[column] = pd.to_numeric(result[column], errors="coerce")

    def winner(row) -> str:
        if pd.isna(row["home_goals"]) or pd.isna(row["away_goals"]):
            return ""
        if row["home_goals"] > row["away_goals"]:
            return row["home_team"]
        if row["away_goals"] > row["home_goals"]:
            return row["away_team"]
        return "Draw"

    result["winner"] = result.apply(winner, axis=1)
    result["match_id"] = result.apply(
        lambda row: f"{row['group']}-{int(row.get('match_number', 0) or 0):02d}-{row['home_team']}-{row['away_team']}",
        axis=1,
    )
    result["scraped_at"] = utc_now_iso()
    result = result[MATCH_COLUMNS]
    return result.drop_duplicates(subset=["match_id"], keep="first").reset_index(drop=True)


def normalize_players(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=PLAYER_COLUMNS)

    result = df.copy()
    for column in PLAYER_COLUMNS:
        if column not in result.columns:
            result[column] = ""

    result["team"] = result["team"].map(clean_team_name)
    result["group"] = result["group"].astype(str).str.upper()
    result["position"] = result["position"].astype(str).str.upper()
    result["position_pt"] = result["position"].map(POSITION_LABELS).fillna(result["position"])
    result["sector"] = result["position"].map(POSITION_SECTORS).fillna("Sem posição")
    result["player"] = result["player"].map(clean_text)
    result["club"] = result["club"].map(clean_text)
    result["coach"] = result["coach"].map(clean_text)

    for column in ["squad_number", "age", "caps", "goals"]:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    result["is_captain"] = result["is_captain"].fillna(False).astype(bool)
    result["scraped_at"] = utc_now_iso()
    def player_id(row) -> str:
        number = 0 if pd.isna(row.get("squad_number")) else int(row.get("squad_number"))
        return f"{row['team']}-{number:02d}-{row['player']}"

    result["player_id"] = result.apply(player_id, axis=1)
    result = result[PLAYER_COLUMNS]
    return result.drop_duplicates(subset=["player_id"], keep="first").reset_index(drop=True)
