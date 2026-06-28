
from __future__ import annotations

from dataclasses import dataclass


MAIN_PAGE = "https://en.wikipedia.org/wiki/2026_FIFA_World_Cup"

GROUP_PAGES = {
    letter: f"https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_Group_{letter}"
    for letter in "ABCDEFGHIJKL"
}

KNOCKOUT_PAGE = "https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage"
SQUADS_PAGE = "https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_squads"

OPTIONAL_FIFA_PAGE = (
    "https://www.fifa.com/en/tournaments/mens/worldcup/"
    "canadamexicousa2026/articles/match-schedule-fixtures-results-teams-stadiums"
)


@dataclass(frozen=True)
class SourcePage:
    key: str
    url: str
    group: str | None = None
    kind: str = "group"


def group_sources() -> list[SourcePage]:
    return [
        SourcePage(key=f"group_{letter.lower()}", url=url, group=letter, kind="group")
        for letter, url in GROUP_PAGES.items()
    ]


def knockout_source() -> SourcePage:
    return SourcePage(key="knockout", url=KNOCKOUT_PAGE, kind="knockout")


def squads_source() -> SourcePage:
    return SourcePage(key="squads", url=SQUADS_PAGE, kind="squads")


def all_sources() -> list[SourcePage]:
    return [SourcePage(key="main", url=MAIN_PAGE, kind="main"), *group_sources(), knockout_source(), squads_source()]
