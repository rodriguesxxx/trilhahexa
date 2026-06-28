
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.data.transformers import (
    build_brazil_matches,
    build_chart_metrics,
    build_group_summary,
    build_team_matches,
    build_team_result_summary,
    build_teams,
    enrich_matches_display,
)
from src.scraping.cache import LEGACY_METADATA_DIR, RAW_METADATA_DIR, utc_now_iso
from src.scraping.client import fetch_html
from src.scraping.normalizers import normalize_matches, normalize_players, normalize_standings
from src.scraping.parsers import parse_knockout_matches, parse_match_tables, parse_squad_tables, parse_standings_tables
from src.scraping.sources import group_sources, knockout_source, squads_source

PROCESSED_DIR = Path("data/processed")
SYNC_STATUS_PATH = RAW_METADATA_DIR / "scraping_status.json"
LEGACY_SYNC_STATUS_PATH = LEGACY_METADATA_DIR / "scraping_status.json"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _existing_dataset(name: str) -> bool:
    return (PROCESSED_DIR / f"{name}.parquet").exists() or (PROCESSED_DIR / f"{name}.csv").exists()


def _save_dataset(df: pd.DataFrame, name: str, *, preserve_existing_on_empty: bool = True) -> dict:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    parquet_path = PROCESSED_DIR / f"{name}.parquet"
    csv_path = PROCESSED_DIR / f"{name}.csv"

    if df.empty and preserve_existing_on_empty and _existing_dataset(name):
        return {"dataset": name, "status": "preserved_existing", "rows": 0}

    try:
        df.to_parquet(parquet_path, index=False)
        return {"dataset": name, "status": "saved", "format": "parquet", "path": str(parquet_path), "rows": len(df)}
    except Exception as exc:
        df.to_csv(csv_path, index=False)
        return {
            "dataset": name,
            "status": "saved",
            "format": "csv",
            "path": str(csv_path),
            "rows": len(df),
            "warning": f"Parquet unavailable, CSV fallback used: {exc}",
        }


def _sync_group(source) -> dict:
    fetch = fetch_html(source.url, key=source.key)
    warnings = list(fetch.warnings)
    standings = pd.DataFrame()
    matches = pd.DataFrame()

    if fetch.html:
        try:
            standings = normalize_standings(parse_standings_tables(fetch.html, source.group or "", source.url))
            matches = normalize_matches(parse_match_tables(fetch.html, source.group or "", source.url))
        except Exception as exc:
            warnings.append(f"Parser failed: {exc}")
    else:
        warnings.append("No HTML available for parsing.")

    return {
        "source_url": source.url,
        "group": source.group,
        "cache_file": fetch.cache_file,
        "scraped_at": fetch.fetched_at,
        "status_code": fetch.status_code,
        "from_cache": fetch.from_cache,
        "standings_detected": not standings.empty,
        "matches_detected": not matches.empty,
        "standings_rows": len(standings),
        "matches_rows": len(matches),
        "warnings": warnings,
        "standings": standings,
        "matches": matches,
    }


def _sync_knockout(source) -> dict:
    fetch = fetch_html(source.url, key=source.key)
    warnings = list(fetch.warnings)
    matches = pd.DataFrame()

    if fetch.html:
        try:
            matches = normalize_matches(parse_knockout_matches(fetch.html, source.url))
            matches = enrich_matches_display(matches)
        except Exception as exc:
            warnings.append(f"Knockout parser failed: {exc}")
    else:
        warnings.append("No knockout HTML available for parsing.")

    return {
        "source_url": source.url,
        "kind": source.kind,
        "cache_file": fetch.cache_file,
        "scraped_at": fetch.fetched_at,
        "status_code": fetch.status_code,
        "from_cache": fetch.from_cache,
        "matches_detected": not matches.empty,
        "matches_rows": len(matches),
        "warnings": warnings,
        "matches": matches,
    }


def _sync_squads(source) -> dict:
    fetch = fetch_html(source.url, key=source.key)
    warnings = list(fetch.warnings)
    players = normalize_players(pd.DataFrame())

    if fetch.html:
        try:
            players = normalize_players(parse_squad_tables(fetch.html, source.url))
        except Exception as exc:
            warnings.append(f"Squads parser failed: {exc}")
    else:
        warnings.append("No squads HTML available for parsing.")

    return {
        "source_url": source.url,
        "kind": source.kind,
        "cache_file": fetch.cache_file,
        "scraped_at": fetch.fetched_at,
        "status_code": fetch.status_code,
        "from_cache": fetch.from_cache,
        "players_detected": not players.empty,
        "players_rows": len(players),
        "teams_detected": players["team"].nunique() if not players.empty else 0,
        "warnings": warnings,
        "players": players,
    }


def main() -> None:
    started_at = utc_now_iso()
    page_results = [_sync_group(source) for source in group_sources()]
    knockout_result = _sync_knockout(knockout_source())
    squads_result = _sync_squads(squads_source())

    standings_frames = [item["standings"] for item in page_results if not item["standings"].empty]
    matches_frames = [item["matches"] for item in page_results if not item["matches"].empty]

    standings = pd.concat(standings_frames, ignore_index=True) if standings_frames else normalize_standings(pd.DataFrame())
    matches = pd.concat(matches_frames, ignore_index=True) if matches_frames else normalize_matches(pd.DataFrame())

    matches = enrich_matches_display(matches)
    teams = build_teams(standings)
    group_summary = build_group_summary(standings, matches)
    brazil_matches = build_brazil_matches(matches)
    chart_metrics = build_chart_metrics(standings)
    team_matches = build_team_matches(matches)
    team_result_summary = build_team_result_summary(team_matches)
    knockout_matches = knockout_result["matches"]
    players = squads_result["players"]

    saved = [
        _save_dataset(standings, "standings"),
        _save_dataset(matches, "matches"),
        _save_dataset(knockout_matches, "knockout_matches"),
        _save_dataset(players, "players"),
        _save_dataset(teams, "teams"),
        _save_dataset(group_summary, "group_summary"),
        _save_dataset(brazil_matches, "brazil_matches"),
        _save_dataset(chart_metrics, "chart_metrics"),
        _save_dataset(team_matches, "team_matches"),
        _save_dataset(team_result_summary, "team_result_summary"),
    ]

    sync_has_data = not standings.empty or not matches.empty
    status = {
        "status": "ok" if sync_has_data else "warning",
        "primary_source": "Wikipedia 2026 FIFA World Cup group, knockout and squads pages",
        "started_at": started_at,
        "updated_at": utc_now_iso(),
        "last_successful_sync": utc_now_iso() if sync_has_data else None,
        "datasets": saved,
        "pages": [
            {key: value for key, value in item.items() if key not in {"standings", "matches", "players"}}
            for item in [*page_results, knockout_result, squads_result]
        ],
    }
    all_warnings = [warning for item in [*page_results, knockout_result, squads_result] for warning in item["warnings"]]
    if all_warnings:
        status["warnings"] = all_warnings

    _write_json(SYNC_STATUS_PATH, status)
    _write_json(LEGACY_SYNC_STATUS_PATH, status)

    print("Sync completed.")
    print(f"Standings rows: {len(standings)}")
    print(f"Matches rows: {len(matches)}")
    print(f"Knockout matches rows: {len(knockout_matches)}")
    print(f"Players rows: {len(players)}")
    print(f"Status file: {SYNC_STATUS_PATH}")


if __name__ == "__main__":
    main()
