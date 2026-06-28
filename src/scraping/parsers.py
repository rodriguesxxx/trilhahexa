
from __future__ import annotations

from io import StringIO
import re

from bs4 import BeautifulSoup
import pandas as pd


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    if isinstance(result.columns, pd.MultiIndex):
        result.columns = [
            " ".join(str(part) for part in col if str(part) != "nan").strip()
            for col in result.columns
        ]
    else:
        result.columns = [str(col).strip() for col in result.columns]
    result.columns = [re.sub(r"\s+", " ", col).strip() for col in result.columns]
    return result


def _read_tables(html: str) -> list[pd.DataFrame]:
    if not html:
        return []
    try:
        return [_flatten_columns(table) for table in pd.read_html(StringIO(html))]
    except (ValueError, ImportError):
        return []


def _clean_text(value) -> str:
    if pd.isna(value):
        return ""
    text = re.sub(r"\[[^\]]*\]", "", str(value))
    text = text.replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _clean_source_text(value: str) -> str:
    text = _clean_text(value)
    text = re.sub(r"\[\s*\d+\s*\]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_standings_tables(html: str, group: str, source_url: str) -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    required = {"pld", "w", "d", "l", "gf", "ga", "gd", "pts"}
    for table in _read_tables(html):
        normalized_columns = {col.lower().replace(" ", "") for col in table.columns}
        has_team = any(col in normalized_columns for col in {"team", "teamvte", "teams"})
        has_required = required.issubset(normalized_columns)
        if has_team and has_required:
            candidate = table.copy()
            candidate["group"] = group
            candidate["source_url"] = source_url
            rows.append(candidate)
            break

    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)


def _parse_score(score: str) -> tuple[int | None, int | None]:
    text = _clean_text(score).replace("−", "-").replace("–", "-").replace("—", "-")
    match = re.search(r"(\d+)\s*-\s*(\d+)", text)
    if not match:
        return None, None
    return int(match.group(1)), int(match.group(2))


def _result(home_goals: int | None, away_goals: int | None) -> str:
    if home_goals is None or away_goals is None:
        return "scheduled"
    if home_goals > away_goals:
        return "home_win"
    if away_goals > home_goals:
        return "away_win"
    return "draw"


def _node_text(node) -> str:
    return _clean_text(node.get_text(" ", strip=True)) if node else ""


def _team_name(node, selector: str) -> str:
    team_node = node.select_one(f"{selector} [itemprop='name'] a") or node.select_one(f"{selector} a")
    if team_node:
        return _node_text(team_node)
    return _node_text(node.select_one(selector))


def parse_match_tables(html: str, group: str, source_url: str) -> pd.DataFrame:
    if not html:
        return pd.DataFrame()

    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    for index, box in enumerate(soup.select("div.footballbox"), start=1):
        home_team = _team_name(box, ".fhome")
        away_team = _team_name(box, ".faway")
        if not home_team or not away_team:
            continue

        score = _node_text(box.select_one(".fscore"))
        home_goals, away_goals = _parse_score(score)
        date_node = box.select_one(".bday.dtstart") or box.select_one(".dtstart") or box.select_one(".fdate")
        venue_text = _node_text(box.select_one("[itemprop='location'] [itemprop='name address']"))
        venue, city = venue_text, ""
        if "," in venue_text:
            pieces = [piece.strip() for piece in venue_text.split(",")]
            venue = ", ".join(pieces[:-1])
            city = pieces[-1]

        heading = box.find_previous(["h3", "h2"])
        round_label = _node_text(heading) if heading else f"Jogo {index}"
        rows.append(
            {
                "group": group,
                "stage": "Group stage",
                "round_label": round_label,
                "match_number": index,
                "date": _node_text(date_node),
                "home_team": home_team,
                "away_team": away_team,
                "home_goals": home_goals,
                "away_goals": away_goals,
                "total_goals": None if home_goals is None or away_goals is None else home_goals + away_goals,
                "result": _result(home_goals, away_goals),
                "venue": venue,
                "city": city,
                "status": "finished" if home_goals is not None and away_goals is not None else "scheduled",
                "source_url": source_url,
            }
        )

    return pd.DataFrame(rows)


def parse_knockout_matches(html: str, source_url: str) -> pd.DataFrame:
    if not html:
        return pd.DataFrame()

    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    for index, box in enumerate(soup.select("div.footballbox"), start=1):
        home_team = _team_name(box, ".fhome")
        away_team = _team_name(box, ".faway")
        if not home_team or not away_team:
            continue

        score = _node_text(box.select_one(".fscore"))
        home_goals, away_goals = _parse_score(score)
        date_node = box.select_one(".bday.dtstart") or box.select_one(".dtstart") or box.select_one(".fdate")
        venue_text = _node_text(box.select_one("[itemprop='location'] [itemprop='name address']"))
        venue, city = venue_text, ""
        if "," in venue_text:
            pieces = [piece.strip() for piece in venue_text.split(",")]
            venue = ", ".join(pieces[:-1])
            city = pieces[-1]

        section_heading = box.find_previous("h2")
        stage = _node_text(section_heading) if section_heading else "Knockout stage"
        if "Loser Match" in f"{home_team} {away_team}" and stage != "Final":
            stage = "Third-place match"

        round_heading = box.find_previous(["h3", "h2"])
        round_label = _node_text(round_heading) if round_heading else f"Jogo {index}"
        rows.append(
            {
                "group": "",
                "stage": stage,
                "round_label": round_label,
                "match_number": index,
                "date": _node_text(date_node),
                "home_team": home_team,
                "away_team": away_team,
                "home_goals": home_goals,
                "away_goals": away_goals,
                "total_goals": None if home_goals is None or away_goals is None else home_goals + away_goals,
                "result": _result(home_goals, away_goals),
                "venue": venue,
                "city": city,
                "status": "finished" if home_goals is not None and away_goals is not None else "scheduled",
                "source_url": source_url,
            }
        )

    return pd.DataFrame(rows)


def _is_squad_table(table) -> bool:
    header = [_clean_text(cell.get_text(" ", strip=True)).lower() for cell in table.select("tr:first-child th")]
    joined = " ".join(header)
    return "no." in joined and "pos." in joined and "player" in joined and "club" in joined


def _position_code(text: str) -> str:
    match = re.search(r"\b(GK|DF|MF|FW)\b", text)
    return match.group(1) if match else ""


def _parse_birth(text: str) -> tuple[str, int | None]:
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    age_match = re.search(r"aged\s+(\d+)", text)
    age = int(age_match.group(1)) if age_match else None
    return date_match.group(1) if date_match else "", age


def _parse_player_name(text: str) -> tuple[str, bool]:
    clean = _clean_source_text(text)
    is_captain = bool(re.search(r"\(\s*captain\s*\)", clean, flags=re.IGNORECASE))
    clean = re.sub(r"\s*\(\s*captain\s*\)\s*", " ", clean, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", clean).strip(), is_captain


def _parse_int_or_none(text: str) -> int | None:
    match = re.search(r"-?\d+", _clean_text(text))
    return int(match.group(0)) if match else None


def _coach_for_heading(heading) -> str:
    node = heading.parent if heading.parent and "mw-heading" in (heading.parent.get("class") or []) else heading
    sibling = node.find_next_sibling()
    while sibling:
        if sibling.name == "table":
            return ""
        text = _clean_source_text(sibling.get_text(" ", strip=True))
        match = re.search(r"Coach:\s*(.+)", text)
        if match:
            return match.group(1).strip()
        sibling = sibling.find_next_sibling()
    return ""


def parse_squad_tables(html: str, source_url: str) -> pd.DataFrame:
    if not html:
        return pd.DataFrame()

    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict] = []
    for heading in soup.select("h3"):
        team = _node_text(heading)
        table = heading.find_next("table", class_="wikitable")
        if not team or not table or not _is_squad_table(table):
            continue

        group_heading = heading.find_previous("h2")
        group_text = _node_text(group_heading)
        group_match = re.search(r"Group\s+([A-L])", group_text)
        group = group_match.group(1) if group_match else ""
        coach = _coach_for_heading(heading)

        for row_index, row in enumerate(table.select("tr")[1:], start=1):
            cells = row.find_all(["th", "td"])
            if len(cells) < 7:
                continue

            player, is_captain = _parse_player_name(cells[2].get_text(" ", strip=True))
            if not player:
                continue
            birth_date, age = _parse_birth(cells[3].get_text(" ", strip=True))
            rows.append(
                {
                    "team": team,
                    "group": group,
                    "squad_number": _parse_int_or_none(cells[0].get_text(" ", strip=True)),
                    "position": _position_code(cells[1].get_text(" ", strip=True)),
                    "player": player,
                    "birth_date": birth_date,
                    "age": age,
                    "caps": _parse_int_or_none(cells[4].get_text(" ", strip=True)),
                    "goals": _parse_int_or_none(cells[5].get_text(" ", strip=True)),
                    "club": _clean_source_text(cells[6].get_text(" ", strip=True)),
                    "coach": coach,
                    "is_captain": is_captain,
                    "row_order": row_index,
                    "source_url": source_url,
                }
            )

    return pd.DataFrame(rows)
