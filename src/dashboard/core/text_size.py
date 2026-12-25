"""Text size (decision 0391): Normal, Larger or Largest, kept for each person (or for the household while nobody signs in) like the detail level, and the one percentage the page's root font size is set from."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from dashboard.core import settings

DEFAULT = "normal"
HOUSEHOLD = "household"  # whose choice it is while nobody signs in


@dataclass(frozen=True)
class Size:
    key: str
    name: str
    percent: int  # the root font size; every length in the style sheet is in rem, so all of it follows
    words: str


SIZES = (Size("normal", "Normal", 100, "The size Dashboard Plus has always had."),
         Size("larger", "Larger", 125, "A quarter bigger: easier to read from a little way back."),
         Size("largest", "Largest", 150, "Half as big again: for when small print is hard to read."))
ORDER = tuple(size.key for size in SIZES)
BY_KEY = {size.key: size for size in SIZES}


def _key(person: str | None) -> str:
    return f"text_size.person.{person}" if person else f"text_size.{HOUSEHOLD}"


def _clean(saved) -> str | None:
    return saved if isinstance(saved, str) and saved in BY_KEY else None


def read(conn: sqlite3.Connection, person: str | None = None) -> str:
    """What this person chose. Until they choose, it is the household's choice, and until there is one, Normal."""
    own = _clean(settings.get(conn, _key(person)))
    if own is None and person:
        own = _clean(settings.get(conn, _key(None)))
    return own or DEFAULT


def choose(conn: sqlite3.Connection, person: str | None, size: str) -> str:
    """Save a size for this person (or the household while nobody signs in)."""
    if size not in BY_KEY:
        raise ValueError("Choose Normal, Larger or Largest.")
    settings.put(conn, _key(person), size)
    return size
