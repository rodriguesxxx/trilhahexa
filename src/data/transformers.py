
from __future__ import annotations

import re
import unicodedata

import pandas as pd

TEAM_TRANSLATIONS = {
    "Brazil": "Brasil",
    "United States": "Estados Unidos",
    "South Korea": "Coreia do Sul",
    "South Africa": "África do Sul",
    "Czech Republic": "República Tcheca",
    "Germany": "Alemanha",
    "Spain": "Espanha",
    "France": "França",
    "England": "Inglaterra",
    "Argentina": "Argentina",
    "Portugal": "Portugal",
    "Mexico": "México",
    "Canada": "Canadá",
}

COUNTRY_CODES = {
    "Algeria": "dz",
    "Argentina": "ar",
    "Australia": "au",
    "Austria": "at",
    "Belgium": "be",
    "Bosnia and Herzegovina": "ba",
    "Brazil": "br",
    "Canada": "ca",
    "Cape Verde": "cv",
    "Colombia": "co",
    "Croatia": "hr",
    "Curaçao": "cw",
    "Czech Republic": "cz",
    "DR Congo": "cd",
    "Ecuador": "ec",
    "Egypt": "eg",
    "England": "gb-eng",
    "France": "fr",
    "Germany": "de",
    "Ghana": "gh",
    "Haiti": "ht",
    "Iran": "ir",
    "Iraq": "iq",
    "Ivory Coast": "ci",
    "Japan": "jp",
    "Jordan": "jo",
    "Mexico": "mx",
    "Morocco": "ma",
    "Netherlands": "nl",
    "New Zealand": "nz",
    "Norway": "no",
    "Panama": "pa",
    "Paraguay": "py",
    "Portugal": "pt",
    "Qatar": "qa",
    "Saudi Arabia": "sa",
    "Scotland": "gb-sct",
    "Senegal": "sn",
    "South Africa": "za",
    "South Korea": "kr",
    "Spain": "es",
    "Sweden": "se",
    "Switzerland": "ch",
    "Tunisia": "tn",
    "Turkey": "tr",
    "United States": "us",
    "Uruguay": "uy",
    "Uzbekistan": "uz",
}


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")
    return normalized or "team"


def calculate_points_percentage(standings: pd.DataFrame) -> pd.DataFrame:
    if standings.empty or "played" not in standings or "points" not in standings:
        return standings
    result = standings.copy()
    result["points_percentage"] = result.apply(
        lambda row: None if row["played"] == 0 else (row["points"] / (row["played"] * 3)) * 100,
        axis=1,
    )
    result["aproveitamento_percentual"] = result["points_percentage"]
    result["gols_marcados"] = result["goals_for"]
    result["gols_sofridos"] = result["goals_against"]
    result["saldo_de_gols"] = result["goal_difference"]
    result["pontos"] = result["points"]
    result["vitorias"] = result["wins"]
    result["empates"] = result["draws"]
    result["derrotas"] = result["losses"]
    return result


def team_pt(team: str) -> str:
    translated = TEAM_TRANSLATIONS.get(team)
    if translated:
        return translated

    text = str(team)
    replacements = [
        (r"\bWinner Match (\d+)\b", r"Vencedor Jogo \1"),
        (r"\bLoser Match (\d+)\b", r"Perdedor Jogo \1"),
        (r"\bWinner Group ([A-L])\b", r"1º Grupo \1"),
        (r"\bRunner-up Group ([A-L])\b", r"2º Grupo \1"),
        (r"\b3rd Group ([A-L/]+)\b", r"3º Grupo \1"),
    ]
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text)
    return text


def build_teams(standings: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return pd.DataFrame(
            columns=[
                "team",
                "team_pt",
                "group",
                "is_brazil",
                "source_url",
                "team_slug",
                "country_code",
                "flag_url",
                "flag_local_path",
                "flag_source",
                "flag_updated_at",
            ]
        )
    teams = standings[["team", "group", "source_url"]].drop_duplicates().copy()
    teams["team_pt"] = teams["team"].map(team_pt)
    teams["is_brazil"] = teams["team"].eq("Brazil")
    teams["team_slug"] = teams["team"].map(slugify)
    teams["country_code"] = teams["team"].map(COUNTRY_CODES).fillna("")
    teams["flag_url"] = teams["country_code"].map(
        lambda code: f"https://flagcdn.com/w40/{code}.png" if code else ""
    )
    teams["flag_local_path"] = ""
    teams["flag_source"] = teams["country_code"].map(lambda code: "FlagCDN" if code else "")
    teams["flag_updated_at"] = pd.Timestamp.utcnow().isoformat()
    return teams.sort_values(["group", "team"]).reset_index(drop=True)


def enrich_matches_display(matches: pd.DataFrame) -> pd.DataFrame:
    if matches.empty:
        result = matches.copy()
        for column in ["date_display", "date_sort", "score_label"]:
            if column not in result.columns:
                result[column] = ""
        return result

    result = matches.copy()
    date_values = pd.to_datetime(result["date"], errors="coerce", format="mixed")
    result["date_sort"] = date_values.dt.strftime("%Y-%m-%d").fillna("")
    result["date_display"] = date_values.dt.strftime("%d/%m").fillna("Data não informada")

    def score_label(row) -> str:
        if pd.isna(row.get("home_goals")) or pd.isna(row.get("away_goals")):
            return "A disputar"
        return f"{int(row['home_goals'])} x {int(row['away_goals'])}"

    result["score_label"] = result.apply(score_label, axis=1)
    return result


def build_group_summary(standings: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return pd.DataFrame(
            columns=["group", "teams_count", "matches_count", "finished_matches", "total_goals", "average_goals"]
        )

    groups = standings.groupby("group", as_index=False).agg(teams_count=("team", "nunique"))
    if matches.empty:
        groups["matches_count"] = 0
        groups["finished_matches"] = 0
        groups["total_goals"] = standings.groupby("group")["goals_for"].sum().reindex(groups["group"]).fillna(0).values
    else:
        match_summary = (
            matches.assign(finished=matches["status"].eq("finished"))
            .groupby("group", as_index=False)
            .agg(
                matches_count=("match_id", "count"),
                finished_matches=("finished", "sum"),
                total_goals=("total_goals", "sum"),
            )
        )
        groups = groups.merge(match_summary, on="group", how="left")
        groups[["matches_count", "finished_matches", "total_goals"]] = groups[
            ["matches_count", "finished_matches", "total_goals"]
        ].fillna(0)
    groups["average_goals"] = groups.apply(
        lambda row: 0 if row["finished_matches"] == 0 else row["total_goals"] / row["finished_matches"],
        axis=1,
    )
    return groups.reset_index(drop=True)


def build_brazil_matches(matches: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "match_id",
        "date",
        "stage",
        "group",
        "opponent",
        "brazil_goals",
        "opponent_goals",
        "brazil_result",
        "cumulative_points",
        "cumulative_goal_difference",
    ]
    if matches.empty:
        return pd.DataFrame(columns=columns)

    brazil = matches[(matches["home_team"].eq("Brazil")) | (matches["away_team"].eq("Brazil"))].copy()
    if brazil.empty:
        return pd.DataFrame(columns=columns)

    brazil = brazil.sort_values(["date", "match_id"]).reset_index(drop=True)
    rows: list[dict] = []
    cumulative_points = 0
    cumulative_goal_difference = 0
    for _, row in brazil.iterrows():
        is_home = row["home_team"] == "Brazil"
        brazil_goals = row["home_goals"] if is_home else row["away_goals"]
        opponent_goals = row["away_goals"] if is_home else row["home_goals"]
        opponent = row["away_team"] if is_home else row["home_team"]
        if pd.isna(brazil_goals) or pd.isna(opponent_goals):
            result = "scheduled"
            points = 0
            goal_diff = 0
        elif brazil_goals > opponent_goals:
            result = "win"
            points = 3
            goal_diff = int(brazil_goals - opponent_goals)
        elif brazil_goals == opponent_goals:
            result = "draw"
            points = 1
            goal_diff = 0
        else:
            result = "loss"
            points = 0
            goal_diff = int(brazil_goals - opponent_goals)
        cumulative_points += points
        cumulative_goal_difference += goal_diff
        rows.append(
            {
                "match_id": row["match_id"],
                "date": row["date"],
                "stage": row["stage"],
                "group": row["group"],
                "opponent": opponent,
                "brazil_goals": brazil_goals,
                "opponent_goals": opponent_goals,
                "brazil_result": result,
                "cumulative_points": cumulative_points,
                "cumulative_goal_difference": cumulative_goal_difference,
            }
        )
    return pd.DataFrame(rows, columns=columns)


def build_chart_metrics(standings: pd.DataFrame) -> pd.DataFrame:
    if standings.empty:
        return pd.DataFrame()
    return calculate_points_percentage(standings)


TEAM_MATCH_COLUMNS = [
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
]

TEAM_RESULT_SUMMARY_COLUMNS = [
    "team",
    "wins",
    "draws",
    "losses",
    "played",
    "goals_for",
    "goals_against",
    "goal_difference",
    "points",
]


def _team_match_result(goals_for, goals_against) -> tuple[str, int]:
    if pd.isna(goals_for) or pd.isna(goals_against):
        return "Agendado", 0
    if goals_for > goals_against:
        return "Vitória", 3
    if goals_for == goals_against:
        return "Empate", 1
    return "Derrota", 0


def build_team_matches(matches: pd.DataFrame) -> pd.DataFrame:
    if matches.empty:
        return pd.DataFrame(columns=TEAM_MATCH_COLUMNS)

    rows: list[dict] = []
    for _, match in matches.iterrows():
        perspectives = [
            {
                "team": match["home_team"],
                "opponent": match["away_team"],
                "goals_for": match["home_goals"],
                "goals_against": match["away_goals"],
            },
            {
                "team": match["away_team"],
                "opponent": match["home_team"],
                "goals_for": match["away_goals"],
                "goals_against": match["home_goals"],
            },
        ]
        for perspective in perspectives:
            goals_for = perspective["goals_for"]
            goals_against = perspective["goals_against"]
            result, points = _team_match_result(goals_for, goals_against)
            goal_difference = None if pd.isna(goals_for) or pd.isna(goals_against) else int(goals_for - goals_against)
            score_label = (
                "A disputar" if pd.isna(goals_for) or pd.isna(goals_against) else f"{int(goals_for)} x {int(goals_against)}"
            )
            rows.append(
                {
                    "team": perspective["team"],
                    "date": match.get("date", ""),
                    "phase": match.get("stage", ""),
                    "group": match.get("group", ""),
                    "match_id": match.get("match_id", ""),
                    "opponent": perspective["opponent"],
                    "goals_for": goals_for,
                    "goals_against": goals_against,
                    "goal_difference": goal_difference,
                    "points_earned": points,
                    "result": result,
                    "score_label": score_label,
                }
            )

    team_matches = pd.DataFrame(rows)
    if team_matches.empty:
        return pd.DataFrame(columns=TEAM_MATCH_COLUMNS)

    team_matches["date_sort"] = pd.to_datetime(team_matches["date"], errors="coerce", format="mixed")
    team_matches = team_matches.sort_values(["team", "date_sort", "match_id"]).reset_index(drop=True)
    team_matches["match_order"] = team_matches.groupby("team").cumcount() + 1
    team_matches["accumulated_points"] = team_matches.groupby("team")["points_earned"].cumsum()
    team_matches["goal_difference_for_cumsum"] = pd.to_numeric(
        team_matches["goal_difference"], errors="coerce"
    ).fillna(0)
    team_matches["accumulated_goal_difference"] = team_matches.groupby("team")[
        "goal_difference_for_cumsum"
    ].cumsum()

    for column in ["goals_for", "goals_against", "goal_difference", "points_earned"]:
        team_matches[column] = pd.to_numeric(team_matches[column], errors="coerce")

    return team_matches[TEAM_MATCH_COLUMNS].reset_index(drop=True)


def build_team_result_summary(team_matches: pd.DataFrame) -> pd.DataFrame:
    if team_matches.empty:
        return pd.DataFrame(columns=TEAM_RESULT_SUMMARY_COLUMNS)

    finished = team_matches[team_matches["result"].isin(["Vitória", "Empate", "Derrota"])].copy()
    if finished.empty:
        return pd.DataFrame(columns=TEAM_RESULT_SUMMARY_COLUMNS)

    summary = (
        finished.assign(
            wins=finished["result"].eq("Vitória").astype(int),
            draws=finished["result"].eq("Empate").astype(int),
            losses=finished["result"].eq("Derrota").astype(int),
        )
        .groupby("team", as_index=False)
        .agg(
            wins=("wins", "sum"),
            draws=("draws", "sum"),
            losses=("losses", "sum"),
            played=("match_order", "count"),
            goals_for=("goals_for", "sum"),
            goals_against=("goals_against", "sum"),
            goal_difference=("goal_difference", "sum"),
            points=("points_earned", "sum"),
        )
    )
    for column in TEAM_RESULT_SUMMARY_COLUMNS:
        if column not in summary.columns:
            summary[column] = 0
    return summary[TEAM_RESULT_SUMMARY_COLUMNS].reset_index(drop=True)
