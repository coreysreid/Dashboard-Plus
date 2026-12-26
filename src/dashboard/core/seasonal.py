"""Seasonal checklists (decision 0188): a module's seasonal.toml by country and season, switched on by the household, ticked done for this season with Undo."""
from __future__ import annotations

import sqlite3
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from dashboard.core import settings

FILE = "seasonal.toml"
SCHEMA = 1
ON_KEY = "seasonal.on"  # the checklists the household switched on, by key; every checklist starts off
# The household's half of the world comes from its country. A country not listed has no seasonal checklists.
HEMISPHERE = {"Australia": "south", "New Zealand": "south", "South Africa": "south",
              "Canada": "north", "Ireland": "north", "United Kingdom": "north", "United States": "north"}
SEASONS = ("winter", "spring", "summer", "autumn")
# Calendar months of each season, by half of the world: the seasons swap over the equator.
MONTHS = {"north": {"winter": (12, 1, 2), "spring": (3, 4, 5), "summer": (6, 7, 8), "autumn": (9, 10, 11)},
          "south": {"summer": (12, 1, 2), "autumn": (3, 4, 5), "winter": (6, 7, 8), "spring": (9, 10, 11)}}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SeasonalError(ValueError):
    """A plain message for the person, such as a tick from a season that has ended."""


@dataclass
class Source:
    key: str
    title: str
    url: str
    checked: str


@dataclass
class Item:
    key: str  # "<checklist key>.<item key>", the key a tick is saved under
    words: str
    source: Source | None


@dataclass
class Checklist:
    key: str
    country: str
    season: str
    title: str
    about: str
    items: list[Item] = field(default_factory=list)

    @property
    def months(self) -> tuple[int, int, int]:
        return months(self.season, HEMISPHERE[self.country])


def months(season: str, hemisphere: str) -> tuple[int, int, int]:
    """The three calendar months of `season` in that half of the world."""
    return MONTHS[hemisphere][season]


def season_start(checklist: Checklist, today: date) -> str | None:
    """The first month of the season `today` falls in ("2026-09"), or None outside the checklist's season. A season
    that starts in December keeps that December's year through January and February."""
    first = checklist.months[0]
    if today.month not in checklist.months:
        return None
    year = today.year - 1 if today.month < first else today.year
    return f"{year:04d}-{first:02d}"


def load(folder: Path, problems: list[str]) -> list[Checklist]:
    """Read and check `seasonal.toml` in a module folder; nothing when there is none. Every mistake is added to
    `problems` in plain words and that checklist is left out."""
    path = folder / FILE
    if not path.is_file():
        return []
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        problems.append(f"{FILE} could not be read: {error}")
        return []
    if raw.get("schema") != SCHEMA:
        problems.append(f"{FILE}: say schema = {SCHEMA} at the top.")
        return []
    sources = {}
    for key, value in (raw.get("sources") or {}).items():
        ok = isinstance(value, dict) and all(isinstance(value.get(k), str) and value[k] for k in
                                             ("title", "url", "checked"))
        if not ok or urlparse(value["url"]).scheme != "https":
            problems.append(f"{FILE}, source '{key}': give a title, an https url and the date it was checked.")
            continue
        try:
            date.fromisoformat(value["checked"])
        except ValueError:
            problems.append(f"{FILE}, source '{key}': checked must be a date like 2026-11-17.")
            continue
        sources[key] = Source(key, value["title"], value["url"], value["checked"])
    found, seen = [], set()
    for at, entry in enumerate(raw.get("checklists") or [], 1):
        where = f"{FILE}, checklist {at}"
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) and entry[k] for k in
                                                  ("key", "country", "season", "title", "about")):
            problems.append(f"{where}: give a key, country, season, title and about.")
            continue
        if entry["key"] in seen:
            problems.append(f"{where}: the key '{entry['key']}' is used twice.")
            continue
        if entry["country"] not in HEMISPHERE:
            problems.append(f"{where}: '{entry['country']}' is not a country the program knows the seasons of.")
            continue
        if entry["season"] not in SEASONS:
            problems.append(f"{where}: season must be one of {', '.join(SEASONS)}.")
            continue
        checklist = Checklist(entry["key"], entry["country"], entry["season"], entry["title"], entry["about"])
        keys = set()
        for item in entry.get("items") or []:
            if not (isinstance(item, dict) and isinstance(item.get("key"), str) and isinstance(item.get("words"), str)
                    and item["key"] and item["words"]) or item["key"] in keys:
                problems.append(f"{where}: each item needs its own key and words.")
                continue
            if item.get("source") is not None and item["source"] not in sources:
                problems.append(f"{where}, item '{item['key']}': there is no source '{item['source']}'.")
                continue
            keys.add(item["key"])
            checklist.items.append(Item(f"{checklist.key}.{item['key']}", item["words"],
                                        sources.get(item.get("source"))))
        if not checklist.items:
            problems.append(f"{where}: a checklist needs at least one item.")
            continue
        seen.add(checklist.key)
        found.append(checklist)
    return found


def checklists(registry: dict) -> list[Checklist]:
    """Every seasonal checklist of a switched-on module, in module order. A module switched off takes its own away."""
    found, names = [], []
    for info in registry.values():
        if info.module.name not in names:
            names.append(info.module.name)
            found += info.module.seasonal  # read and checked once, when the module loaded
    return found


def for_country(registry: dict, country: str | None) -> list[Checklist]:
    """The checklists offered to a household in this country: none for a country without any, never a neighbour's."""
    return [c for c in checklists(registry) if country and c.country == country]


def switched_on(conn: sqlite3.Connection) -> set[str]:
    chosen = settings.get(conn, ON_KEY) or []
    return {k for k in chosen if isinstance(k, str)}


def switch(conn: sqlite3.Connection, key: str, on: bool) -> None:
    """Switch one checklist on or off. Off hides it from This month; its ticks are kept."""
    chosen = switched_on(conn)
    chosen = chosen | {key} if on else chosen - {key}
    settings.put(conn, ON_KEY, sorted(chosen))


def ticks(conn: sqlite3.Connection, season: str) -> dict[str, dict]:
    """The ticks that hold now for one season, by item key."""
    return {r["item"]: dict(r) for r in conn.execute(
        "SELECT * FROM core__seasonal_ticks WHERE season = ? AND undone_at IS NULL ORDER BY id", (season,))}


def find_item(registry: dict, country: str | None, item_key: str) -> tuple[Checklist, Item] | None:
    for checklist in for_country(registry, country):
        for item in checklist.items:
            if item.key == item_key:
                return checklist, item
    return None


def tick(conn: sqlite3.Connection, checklist: Checklist, item: Item, season: str, today: date) -> int | None:
    """Tick one item done for this season, dated today. None when it is already ticked (a second press changes
    nothing). A page left open past the season's end is refused, so a tick never lands in the wrong season."""
    if checklist.key not in switched_on(conn):
        raise SeasonalError("This checklist is switched off. Nothing was saved.")
    if season_start(checklist, today) != season:
        raise SeasonalError("That season has ended. Nothing was saved.")
    with conn:
        if conn.execute("SELECT 1 FROM core__seasonal_ticks WHERE item = ? AND season = ? AND undone_at IS NULL",
                        (item.key, season)).fetchone():
            return None
        cursor = conn.execute("INSERT INTO core__seasonal_ticks (item, season, done_on, ticked_at) VALUES (?, ?, ?, ?)",
                              (item.key, season, today.isoformat(), _now()))
    return cursor.lastrowid


def undo(conn: sqlite3.Connection, row_id: int) -> dict | None:
    """Undo one tick that holds now; it stays in history. None when it was already undone (a second press)."""
    row = conn.execute("SELECT * FROM core__seasonal_ticks WHERE id = ? AND undone_at IS NULL", (row_id,)).fetchone()
    if row is None:
        return None
    with conn:
        conn.execute("UPDATE core__seasonal_ticks SET undone_at = ? WHERE id = ?", (_now(), row_id))
    return dict(row)


def this_month(conn: sqlite3.Connection, registry: dict, country: str | None, today: date) -> list[dict]:
    """The switched-on checklists in their season today, each item with the tick that holds now (or None)."""
    chosen = switched_on(conn)
    shown = []
    for checklist in for_country(registry, country):
        season = season_start(checklist, today)
        if checklist.key not in chosen or season is None:
            continue
        held = ticks(conn, season)
        shown.append({"checklist": checklist, "season": season,
                      "items": [(item, held.get(item.key)) for item in checklist.items]})
    return shown
