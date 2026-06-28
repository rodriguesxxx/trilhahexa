
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

RAW_HTML_DIR = Path("data/raw/scraping/html")
RAW_METADATA_DIR = Path("data/raw/scraping/metadata")
LEGACY_METADATA_DIR = Path("data/metadata")
CACHE_DIR = Path("data/cache")
CACHE_INDEX_PATH = RAW_METADATA_DIR / "cache_index.json"
LEGACY_CACHE_INDEX_PATH = LEGACY_METADATA_DIR / "cache_index.json"
DEFAULT_TTL_HOURS = 6


def ensure_cache_dirs() -> None:
    for path in (RAW_HTML_DIR, RAW_METADATA_DIR, LEGACY_METADATA_DIR, CACHE_DIR):
        path.mkdir(parents=True, exist_ok=True)


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_now_iso() -> str:
    return utc_now().isoformat()


def cache_filename(url: str, key: str | None = None) -> str:
    if key:
        return f"{key}.html"
    parsed = urlparse(url)
    stem = parsed.path.strip("/").replace("/", "_") or "index"
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    return f"{stem}_{digest}.html"


def cache_path(url: str, key: str | None = None) -> Path:
    ensure_cache_dirs()
    return RAW_HTML_DIR / cache_filename(url, key=key)


def read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, payload) -> None:
    ensure_cache_dirs()
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def load_cache_index() -> dict:
    return read_json(CACHE_INDEX_PATH, {})


def save_cache_index(index: dict) -> None:
    write_json(CACHE_INDEX_PATH, index)
    write_json(LEGACY_CACHE_INDEX_PATH, index)


def get_cached_html(url: str, key: str | None = None) -> str | None:
    path = cache_path(url, key=key)
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def save_cached_html(url: str, html: str, key: str | None = None) -> Path:
    path = cache_path(url, key=key)
    path.write_text(html, encoding="utf-8")
    return path


def is_cache_fresh(url: str, ttl_hours: int = DEFAULT_TTL_HOURS) -> bool:
    index = load_cache_index()
    item = index.get(url)
    if not item or not item.get("last_fetch") or not item.get("is_valid"):
        return False
    try:
        fetched_at = datetime.fromisoformat(item["last_fetch"])
    except ValueError:
        return False
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=UTC)
    return utc_now() - fetched_at <= timedelta(hours=ttl_hours)


def update_cache_index(
    url: str,
    cache_file: Path,
    *,
    status_code: int | None,
    is_valid: bool,
    ttl_hours: int = DEFAULT_TTL_HOURS,
) -> None:
    index = load_cache_index()
    index[url] = {
        "cache_file": str(cache_file),
        "last_fetch": utc_now_iso(),
        "ttl_hours": ttl_hours,
        "status_code": status_code,
        "is_valid": is_valid,
    }
    save_cache_index(index)
