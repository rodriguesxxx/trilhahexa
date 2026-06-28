
from __future__ import annotations

from dataclasses import dataclass, field
import time

import requests

from src.scraping.cache import (
    DEFAULT_TTL_HOURS,
    cache_path,
    get_cached_html,
    is_cache_fresh,
    save_cached_html,
    update_cache_index,
    utc_now_iso,
)

TIMEOUT_SECONDS = 20
REQUEST_DELAY_SECONDS = 1.0
USER_AGENT = "TrilhaDoHexaAcademicDashboard/1.0 (educational project; contact: local academic project)"

_LAST_REQUEST_AT = 0.0


@dataclass
class FetchResult:
    url: str
    html: str
    status_code: int | None
    from_cache: bool
    cache_file: str
    fetched_at: str
    warnings: list[str] = field(default_factory=list)


def _wait_rate_limit() -> None:
    global _LAST_REQUEST_AT
    elapsed = time.monotonic() - _LAST_REQUEST_AT
    if elapsed < REQUEST_DELAY_SECONDS:
        time.sleep(REQUEST_DELAY_SECONDS - elapsed)
    _LAST_REQUEST_AT = time.monotonic()


def fetch_html(
    url: str,
    *,
    key: str | None = None,
    ttl_hours: int = DEFAULT_TTL_HOURS,
    force: bool = False,
) -> FetchResult:
    path = cache_path(url, key=key)
    warnings: list[str] = []

    if not force and is_cache_fresh(url, ttl_hours=ttl_hours):
        cached = get_cached_html(url, key=key)
        if cached:
            return FetchResult(url, cached, 200, True, str(path), utc_now_iso())

    _wait_rate_limit()
    try:
        response = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        html = response.text
        save_cached_html(url, html, key=key)
        update_cache_index(url, path, status_code=response.status_code, is_valid=True, ttl_hours=ttl_hours)
        return FetchResult(url, html, response.status_code, False, str(path), utc_now_iso())
    except requests.RequestException as exc:
        warnings.append(f"Request failed: {exc}")
        cached = get_cached_html(url, key=key)
        if cached:
            warnings.append("Using expired raw HTML cache.")
            update_cache_index(url, path, status_code=None, is_valid=True, ttl_hours=ttl_hours)
            return FetchResult(url, cached, None, True, str(path), utc_now_iso(), warnings)
        update_cache_index(url, path, status_code=None, is_valid=False, ttl_hours=ttl_hours)
        return FetchResult(url, "", None, False, str(path), utc_now_iso(), warnings)
