
from __future__ import annotations

from pathlib import Path

import pandas as pd

PROCESSED_DIR = Path("data/processed")

REQUIRED_DATASETS = {
    "standings": {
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
    },
    "matches": {
        "date",
        "date_display",
        "date_sort",
        "stage",
        "group",
        "home_team",
        "away_team",
        "home_goals",
        "away_goals",
        "total_goals",
        "score_label",
        "winner",
        "status",
    },
    "knockout_matches": {
        "date",
        "date_display",
        "date_sort",
        "stage",
        "group",
        "home_team",
        "away_team",
        "home_goals",
        "away_goals",
        "total_goals",
        "score_label",
        "winner",
        "status",
    },
    "teams": {"team", "team_pt", "group", "is_brazil", "team_slug", "country_code", "flag_url", "flag_source"},
    "players": {
        "player_id",
        "team",
        "group",
        "squad_number",
        "position",
        "position_pt",
        "sector",
        "player",
        "age",
        "caps",
        "goals",
        "club",
        "coach",
        "is_captain",
    },
    "brazil_matches": {"match_id", "opponent", "brazil_result", "cumulative_points"},
    "chart_metrics": {"team", "points", "goals_for", "goals_against", "goal_difference"},
    "team_matches": {
        "team",
        "match_order",
        "date",
        "phase",
        "group",
        "opponent",
        "goals_for",
        "goals_against",
        "goal_difference",
        "points_earned",
        "result",
        "accumulated_points",
        "accumulated_goal_difference",
        "score_label",
    },
    "team_result_summary": {
        "team",
        "wins",
        "draws",
        "losses",
        "played",
        "goals_for",
        "goals_against",
        "goal_difference",
        "points",
    },
}


def _read_processed(name: str) -> pd.DataFrame:
    parquet = PROCESSED_DIR / f"{name}.parquet"
    csv = PROCESSED_DIR / f"{name}.csv"
    if parquet.exists():
        return pd.read_parquet(parquet)
    if csv.exists():
        return pd.read_csv(csv)
    return pd.DataFrame()


def validate_standings(df: pd.DataFrame) -> list[str]:
    warnings: list[str] = []
    if df.empty:
        warnings.append("Standings dataset is empty.")
        return warnings
    diff = df["goals_for"] - df["goals_against"]
    invalid_diff = df[df["goal_difference"] != diff]
    if not invalid_diff.empty:
        warnings.append(f"{len(invalid_diff)} standings rows have invalid goal difference.")
    expected_points = df["wins"] * 3 + df["draws"]
    invalid_points = df[df["points"] != expected_points]
    if not invalid_points.empty:
        warnings.append(f"{len(invalid_points)} standings rows have points different from wins*3+draws.")
    return warnings


def validate_processed_files() -> list[str]:
    warnings: list[str] = []
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, columns in REQUIRED_DATASETS.items():
        parquet = PROCESSED_DIR / f"{name}.parquet"
        csv = PROCESSED_DIR / f"{name}.csv"
        if not parquet.exists() and not csv.exists():
            warnings.append(f"Missing processed dataset: {name}")
            continue
        df = _read_processed(name)
        missing = columns - set(df.columns)
        if missing:
            warnings.append(f"{name} missing columns: {', '.join(sorted(missing))}")
        if name == "standings":
            warnings.extend(validate_standings(df))
        if name == "team_matches" and not df.empty:
            warnings.extend(validate_team_matches(df))
        if name == "players" and not df.empty:
            warnings.extend(validate_players(df))
    return warnings


def validate_team_matches(df: pd.DataFrame) -> list[str]:
    warnings: list[str] = []
    allowed_results = {"Vitória", "Empate", "Derrota", "Agendado"}
    invalid_results = set(df["result"].dropna().unique()) - allowed_results
    if invalid_results:
        warnings.append(f"team_matches has invalid Portuguese result labels: {', '.join(sorted(invalid_results))}")
    complete = df.dropna(subset=["goals_for", "goals_against", "goal_difference"])
    if not complete.empty:
        expected_diff = complete["goals_for"] - complete["goals_against"]
        invalid_diff = complete[complete["goal_difference"] != expected_diff]
        if not invalid_diff.empty:
            warnings.append(f"{len(invalid_diff)} team_matches rows have invalid goal difference.")
    expected_rows = None
    matches = _read_processed("matches")
    if not matches.empty:
        expected_rows = len(matches) * 2
    if expected_rows is not None and len(df) != expected_rows:
        warnings.append(f"team_matches should have {expected_rows} rows, found {len(df)}.")
    return warnings


def validate_players(df: pd.DataFrame) -> list[str]:
    warnings: list[str] = []
    allowed_positions = {"GK", "DF", "MF", "FW"}
    invalid_positions = set(df["position"].dropna().unique()) - allowed_positions
    if invalid_positions:
        warnings.append(f"players has invalid position labels: {', '.join(sorted(invalid_positions))}")
    if df["team"].nunique() < 1:
        warnings.append("players has no teams.")
    empty_players = df[df["player"].astype(str).str.strip().eq("")]
    if not empty_players.empty:
        warnings.append(f"{len(empty_players)} players rows have empty player names.")
    return warnings


def main() -> None:
    warnings = validate_processed_files()
    if warnings:
        print("Validation completed with warnings:")
        for warning in warnings:
            print(f"- {warning}")
        raise SystemExit(1)
    print("Validation completed successfully.")


if __name__ == "__main__":
    main()
