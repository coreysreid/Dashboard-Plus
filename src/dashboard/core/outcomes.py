"""Month by month (decision 0185): a few monthly counts from shipped lists, a month counted only when the household said every entry is in through a date, never a zero from an empty month."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from dashboard.core import calendars
from dashboard.core.records import _now

SHOWN = 6  # months on one page, newest first; Earlier and Later move by the same number


class OutcomeError(ValueError):
    """A plain message for the person, such as a date after today."""


@dataclass
class Measure:
    """One declared monthly count: `key` is the table's database name and the count's own key, like
    "stock__movements.thrown_away"."""
    key: str
    info: object
    rule: dict

    @property
    def title(self) -> str:
        return self.rule["title"]

    @property
    def every(self) -> str:
        return self.rule["every"]

    def words(self, count: int) -> str:
        """"1 entry" or "3 entries", "0 entries" only ever for a month the household said was complete."""
        singular, plural = self.rule["entry"]
        return f"{count} {singular if count == 1 else plural}"


@dataclass
class Month:
    """One calendar month of one count: the number only when `counted`, else None, never 0 in its place."""
    start: date
    end: date
    counted: bool
    count: int | None
    changed: int = 0  # entries of this month added, changed or deleted after the household said it was complete
    so_far: bool = False  # the month holds today, so it has not ended yet


def measures(registry: dict) -> list[Measure]:
    """Every declared count of a switched-on list, in the registry's order. A private or health list never has one:
    its declaration is refused when the module loads, and it is left out here as well."""
    found = []
    for info in registry.values():
        if info.table.private or info.table.health:
            continue
        for rule in info.table.outcomes:
            found.append(Measure(f"{info.name}.{rule['key']}", info, rule))
    return found


def find(registry: dict, key: str) -> Measure | None:
    return next((m for m in measures(registry) if m.key == key), None)


def statements(conn: sqlite3.Connection, key: str) -> list[dict]:
    """Every time the household said this count was complete, newest first, taken back or not."""
    return [dict(r) for r in conn.execute(
        "SELECT * FROM core__complete_through WHERE measure = ? ORDER BY id DESC", (key,))]


def current(conn: sqlite3.Connection, key: str) -> dict | None:
    """What holds now: the latest statement not taken back, or None."""
    row = conn.execute("SELECT * FROM core__complete_through WHERE measure = ? AND taken_back_at IS NULL "
                       "ORDER BY id DESC LIMIT 1", (key,)).fetchone()
    return dict(row) if row else None


def say(conn: sqlite3.Connection, key: str, since: str, through: str, today: date) -> int:
    """Save the household's "every entry is in from `since` through `through`" (stored dates). Through can't be
    after today: nobody can know a day that hasn't happened is complete."""
    try:
        first, last = date.fromisoformat(since), date.fromisoformat(through)
    except (TypeError, ValueError):
        raise OutcomeError("Enter both dates.") from None
    if last > today:
        raise OutcomeError("The last day can't be after today.")
    if first > last:
        raise OutcomeError("The first day must be on or before the last day.")
    with conn:
        cursor = conn.execute("INSERT INTO core__complete_through (measure, since, through, said_at) "
                              "VALUES (?, ?, ?, ?)", (key, first.isoformat(), last.isoformat(), _now()))
    return cursor.lastrowid


def take_back(conn: sqlite3.Connection, key: str, row_id: int) -> bool:
    """Take back the statement that holds now, kept in history; False (nothing changed) when it isn't the one that
    holds now, as after a second press or from an older page."""
    now = current(conn, key)
    if now is None or now["id"] != row_id:
        return False
    with conn:
        conn.execute("UPDATE core__complete_through SET taken_back_at = ? WHERE id = ?", (_now(), row_id))
    return True


def put_back(conn: sqlite3.Connection, key: str, row_id: int) -> bool:
    """Undo a take back: only for a statement taken back with nothing said since, so Undo never goes behind a later
    statement. False when nothing changed."""
    row = conn.execute("SELECT * FROM core__complete_through WHERE id = ? AND measure = ?", (row_id, key)).fetchone()
    if row is None or row["taken_back_at"] is None:
        return False
    later = conn.execute("SELECT 1 FROM core__complete_through WHERE measure = ? AND id > ? AND taken_back_at IS NULL",
                         (key, row_id)).fetchone()
    if later:
        return False
    with conn:
        conn.execute("UPDATE core__complete_through SET taken_back_at = NULL WHERE id = ?", (row_id,))
    return True


def month_start(day: date) -> date:
    return day.replace(day=1)


def month_end(start: date) -> date:
    year, month = calendars.shift(start.year, start.month, 1)
    return date(year, month, 1) - timedelta(days=1)


def _where(measure: Measure) -> tuple[str, list]:
    clause, params = "", []
    for column, value in (measure.rule.get("where") or {}).items():
        values = value if isinstance(value, list) else [value]
        values = [int(v) if isinstance(v, bool) else v for v in values]
        clause += f" AND {column} IN ({', '.join('?' for _ in values)})"
        params += values
    return clause, params


def count(conn: sqlite3.Connection, measure: Measure, start: date, end: date) -> int:
    """Accepted, undeleted entries dated from `start` to `end`, read fresh: an edit, delete or restore shows at once."""
    when = measure.rule["when"]
    clause, params = _where(measure)
    return conn.execute(
        f"SELECT COUNT(*) FROM {measure.info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' "
        f"AND substr({when}, 1, 10) BETWEEN ? AND ?{clause}", [start.isoformat(), end.isoformat(), *params]
    ).fetchone()[0]


def changed_since(conn: sqlite3.Connection, measure: Measure, start: date, end: date, said_at: str) -> int:
    """Entries dated in this month added, changed or deleted after the household said every entry was in."""
    when = measure.rule["when"]
    clause, params = _where(measure)
    return conn.execute(
        f"SELECT COUNT(*) FROM {measure.info.name} WHERE review_status = 'confirmed' AND updated_at > ? "
        f"AND substr({when}, 1, 10) BETWEEN ? AND ?{clause}", [said_at, start.isoformat(), end.isoformat(), *params]
    ).fetchone()[0]


def months(conn: sqlite3.Connection, measure: Measure, last: date, today: date, shown: int = SHOWN) -> list[Month]:
    """`shown` months, newest first, the first one holding `last`. A month is counted only when the statement that
    holds now covers every day of it; otherwise its count is None and the page says it is not counted yet."""
    said = current(conn, measure.key)
    found, start = [], month_start(last)
    for _ in range(shown):
        end = month_end(start)
        covered = said is not None and said["since"] <= start.isoformat() and end.isoformat() <= said["through"]
        month = Month(start, end, covered, None, so_far=start <= today <= end)
        if covered:
            month.count = count(conn, measure, start, end)
            month.changed = changed_since(conn, measure, start, end, said["said_at"])
        found.append(month)
        start = month_start(start - timedelta(days=1))
    return found
