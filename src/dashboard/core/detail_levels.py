"""How much each person sees (decision 0379): Simple, Standard and Advanced, each including the one before, the one list of what each level adds, and the single things a person switched on or off themselves."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from dashboard.core import settings

DEFAULT = "standard"
HOUSEHOLD = "household"  # whose choice it is while nobody signs in


@dataclass(frozen=True)
class Level:
    key: str
    name: str
    words: str


@dataclass(frozen=True)
class Feature:
    """One thing a level adds. `pages` are the addresses that belong to it: each still opens at every level, with a
    short note. A feature with no pages is a part of other pages."""
    key: str
    level: str
    name: str
    words: str
    pages: tuple[str, ...] = ()


LEVELS = (Level("simple", "Simple", "What needs doing, and where to go."),
          Level("standard", "Standard", "Everything in Simple, plus charts, calendars and what happened before."),
          Level("advanced", "Advanced", "Everything in Simple and Standard, plus tools to look into your records."))
ORDER = tuple(level.key for level in LEVELS)
NAMES = {level.key: level.name for level in LEVELS}
# What every level has, in words for the settings page. These have no switch.
ALWAYS = ("Home, Things to do, Needs attention and All modules", "Every list, its records and its forms",
          "Red and yellow lights with their words", "Printed sheets, practice runs and the way-out sketch",
          "Backups, restore, sharing, approvals and every other safety page")

FEATURES = (
    Feature("questions", "simple", "Have you thought about…?", "The card on Home that asks a question about being ready."),
    Feature("print_sheets", "simple", "Print links on Home", "Links to each area's printed sheets."),

    Feature("my_views", "standard", "My views", "Your own pages, and Pin to a view.", (r"/views(/.*)?", r"/pin")),
    Feature("review", "standard", "Review in the menu",
            "Always there. When this is off, the menu names it only while something waits."),
    Feature("connections", "standard", "Connections in Settings",
            "Connect a program or an assistant. Always named once you have one."),
    Feature("week", "standard", "This week at a glance", "The next seven days on Home."),
    Feature("sorting", "standard", "Sorting", "Press a column's heading to sort a list."),
    Feature("charts", "standard", "Charts and bars", "Weights, amounts and spending over time.",
            (r"/charts/[^/]+", r"/bars/.+", r"/attention/running-low-by-day")),
    Feature("calendars", "standard", "Calendars on records", "A month at a time for one pet, person or list.",
            (r"/calendar/[^/]+",)),
    Feature("history", "standard", "History", "What changed on a record, What happened and Recent activity.",
            (r"/recent", r"/timeline/.+")),
    Feature("months", "standard", "Month by month", "Counts for each month, and what your records did.",
            (r"/outcomes(/.*)?",)),
    Feature("side_by_side", "standard", "Two things side by side",
            "Food and weight, fuel and distance, and Compare two measures.",
            (r"/compare/.+", r"/compare-months/.+", r"/analysis")),
    Feature("patterns", "standard", "Days of the week and months of the year",
            "Whether some days or months tend to be higher.",
            (r"/analysis/days-of-the-week", r"/analysis/months-of-the-year")),

    Feature("scatter", "advanced", "Scatter plots", "One dot for each day that has both things.",
            (r"/analysis/scatter-plot",)),
    Feature("correlation", "advanced", "Correlation line and table",
            "The straight line through the dots, and the table of every way two things were lined up. The number beside "
            "the words always shows."),
    Feature("smoothed", "advanced", "Moving averages", "A smoothed line over 7, 14 or 30 days.",
            (r"/analysis/smoothed",)),
    Feature("trends", "advanced", "When it changed or went up or down", "Looks for a shift or a steady rise or fall.",
            (r"/analysis/when-it-changed", r"/analysis/up-or-down")),
    Feature("noticed", "advanced", "Noticed in your records", "Clear changes in the last 3 months, asked about.",
            (r"/analysis/noticed",)),
    Feature("filters", "advanced", "Exact dates on charts", "Type the first and last day a chart shows."),
    Feature("tables", "advanced", "Tables under charts, open",
            "The numbers behind each chart. When this is off they are folded under one line."),
    Feature("data_details", "advanced", "Data file details", "The data file's version, and records' permanent IDs."),
    Feature("health_details", "advanced", "Data health details",
            "The technical lines under each check on Is my data healthy? The one line at the top shows at every level."),
    Feature("export_choices", "advanced", "More export choices", "Also include deleted records in an export."),
    Feature("usefulness", "advanced", "Usefulness report", "How often the program's questions got an answer.",
            (r"/settings/usefulness",)),
)
BY_KEY = {feature.key: feature for feature in FEATURES}

# Consent, approvals, private details, erasing, backups, sign-in and setup. None may belong to a feature above, so
# no level ever puts one behind a note (tests/test_detail_levels_0379.py holds this). Connections and Review keep their
# links whenever there is a connection or something waits, whatever the level.
NEVER_HIDDEN = ("/settings", "/settings/detail", "/settings/text-size", "/settings/backups", "/settings/health", "/settings/export", "/settings/import",
                "/settings/sharing", "/settings/sensitive", "/settings/connections", "/settings/who-uses",
                "/settings/password", "/settings/sign-in", "/settings/devices", "/settings/sync", "/settings/lists",
                "/settings/groups", "/settings/conversions", "/settings/encryption", "/review", "/tidy", "/questions", "/drills", "/exit-sketch", "/country-pack",
                "/attention", "/to-do", "/close", "/help", "/all-modules")


def level_has(level: str, feature: Feature) -> bool:
    """Whether a level includes a feature: its own, and those of every level before it."""
    return ORDER.index(feature.level) <= ORDER.index(level)


def page_feature(path: str) -> Feature | None:
    """The feature an address belongs to, or None for a page every level has."""
    return next((f for f in FEATURES if any(re.fullmatch(p, path) for p in f.pages)), None)


@dataclass(frozen=True)
class Choice:
    """One person's level, and the switches they set against it."""
    level: str
    switches: dict

    def on(self, key: str) -> bool:
        said = self.switches.get(key)
        return said if said is not None else level_has(self.level, BY_KEY[key])


def _key(person: str | None) -> str:
    return f"detail.person.{person}" if person else f"detail.{HOUSEHOLD}"


def _clean(saved) -> Choice | None:
    """A saved choice, or None when nothing usable is saved. A switch this version does not know is left alone."""
    if not isinstance(saved, dict) or saved.get("level") not in ORDER:
        return None
    switches = saved.get("switches") if isinstance(saved.get("switches"), dict) else {}
    return Choice(saved["level"], {k: v for k, v in switches.items() if k in BY_KEY and isinstance(v, bool)})


def read(conn: sqlite3.Connection, person: str | None = None) -> Choice:
    """What this person chose. Until they choose, it is the household's choice, and until there is one, Standard."""
    own = _clean(settings.get(conn, _key(person)))
    if own is None and person:
        own = _clean(settings.get(conn, _key(None)))
    return own or Choice(DEFAULT, {})


def choose_level(conn: sqlite3.Connection, person: str | None, level: str) -> Choice:
    """Save a level. Single switches a person set stay as they set them."""
    if level not in ORDER:
        raise ValueError("Choose Simple, Standard or Advanced.")
    return _save(conn, person, Choice(level, read(conn, person).switches))


def set_switches(conn: sqlite3.Connection, person: str | None, wanted: dict[str, bool]) -> Choice:
    """Save each switch given. One that says the same as the level is not kept, so it follows the level again."""
    now = read(conn, person)
    kept = dict(now.switches)
    for key, on in wanted.items():
        if key not in BY_KEY:
            continue
        kept.pop(key, None)
        if on != level_has(now.level, BY_KEY[key]):
            kept[key] = bool(on)
    return _save(conn, person, Choice(now.level, kept))


def clear_switches(conn: sqlite3.Connection, person: str | None) -> Choice:
    """Every switch follows the level again."""
    return _save(conn, person, Choice(read(conn, person).level, {}))


def _save(conn: sqlite3.Connection, person: str | None, choice: Choice) -> Choice:
    settings.put(conn, _key(person), {"level": choice.level, "switches": choice.switches})
    return choice
