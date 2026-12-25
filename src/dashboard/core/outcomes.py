"""Month by month (decision 0185): a few monthly counts from shipped lists, a month counted only when the household said every entry is in through a date, never a zero from an empty month, a whole month against the one before (0216), and entries on or before a date they had, such as food used by its use-by date (0226); which entries to ask "Did your records help?" about (0229); and each day's days of cover, Running low list and questions looked at, kept (0235 to 0237)."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from dashboard.core import calendars, daily, db, settings
from dashboard.core.records import _now
from dashboard.core.schema import target_table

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
    moved_in: int = 0  # of `changed`, entries whose date was moved into this month after the household's word (0190)
    moved_out: int = 0  # entries whose date was moved out of this month after the household's word, not counted here
    waiting: int = 0  # suggestions waiting on Review that would fall in this month, never counted (0190)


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
    """What holds now: the latest statement not taken back, or None. A page that keeps reads asks once for every
    measure's (decision 0225)."""
    if db.keeps_reads(conn):
        held = db.kept_read(conn, ("complete_through_now",), lambda: {
            r["measure"]: r for r in conn.execute("SELECT * FROM core__complete_through WHERE taken_back_at IS NULL "
                                                  "ORDER BY id")})
        row = held.get(key)
        return dict(row) if row else None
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
        cursor = conn.execute("INSERT INTO main.core__complete_through (measure, since, through, said_at) "
                              "VALUES (?, ?, ?, ?)", (key, first.isoformat(), last.isoformat(), _now()))
    return cursor.lastrowid


def take_back(conn: sqlite3.Connection, key: str, row_id: int) -> bool:
    """Take back the statement that holds now, kept in history; False (nothing changed) when it isn't the one that
    holds now, as after a second press or from an older page."""
    now = current(conn, key)
    if now is None or now["id"] != row_id:
        return False
    with conn:
        conn.execute("UPDATE main.core__complete_through SET taken_back_at = ? WHERE id = ?", (_now(), row_id))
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
        conn.execute("UPDATE main.core__complete_through SET taken_back_at = NULL WHERE id = ?", (row_id,))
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


def _counted(measure: Measure, start: date, end: date) -> tuple[str, list]:
    """The one rule every count and its "How worked out" list share: accepted, undeleted entries of this count's
    kind dated from `start` to `end`. The list itself is never private (refused when the module loads)."""
    when = measure.rule["when"]
    clause, params = _where(measure)
    return (f"FROM {measure.info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' "
            f"AND substr({when}, 1, 10) BETWEEN ? AND ?{clause}", [start.isoformat(), end.isoformat(), *params])


def count(conn: sqlite3.Connection, measure: Measure, start: date, end: date) -> int:
    """Accepted, undeleted entries dated from `start` to `end`, read fresh: an edit, delete or restore shows at once."""
    sql, params = _counted(measure, start, end)
    return conn.execute(f"SELECT COUNT(*) {sql}", params).fetchone()[0]


def entries(conn: sqlite3.Connection, measure: Measure, start: date, end: date) -> list[dict]:
    """How worked out (decision 0190): exactly the entries `count` counts, by date then id, so the list and the
    number can never disagree."""
    sql, params = _counted(measure, start, end)
    when = measure.rule["when"]
    return [dict(r) for r in conn.execute(f"SELECT * {sql} ORDER BY substr({when}, 1, 10), id", params)]


def changed_since(conn: sqlite3.Connection, measure: Measure, start: date, end: date, said_at: str) -> int:
    """Entries dated in this month added, changed or deleted after the household said every entry was in."""
    return len(changed_rows(conn, measure, start, end, said_at))


def changed_rows(conn: sqlite3.Connection, measure: Measure, start: date, end: date, said_at: str) -> list[dict]:
    """The entries `changed_since` counts, deleted ones too, by date then id."""
    when = measure.rule["when"]
    clause, params = _where(measure)
    return [dict(r) for r in conn.execute(
        f"SELECT * FROM {measure.info.name} WHERE review_status = 'confirmed' AND updated_at > ? "
        f"AND substr({when}, 1, 10) BETWEEN ? AND ?{clause} ORDER BY substr({when}, 1, 10), id",
        [said_at, start.isoformat(), end.isoformat(), *params])]


def _matches(measure: Measure, values: dict) -> bool:
    """Whether stored or suggested values are of this count's kind (its `where`), read the same way as the SQL."""
    for column, wanted in (measure.rule.get("where") or {}).items():
        wanted = wanted if isinstance(wanted, list) else [wanted]
        value = values.get(column)
        if isinstance(wanted[0], bool):
            if value in (None, ""):
                return False
            truth = value if isinstance(value, bool) else str(value).strip().lower() in ("1", "true", "yes")
            if truth is not wanted[0]:
                return False
        elif value not in wanted:
            return False
    return True


def _day(value) -> str | None:
    """The date part of a stored or suggested date, or None when there is none."""
    text = str(value or "").strip()[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return None


def date_moves(conn: sqlite3.Connection, measure: Measure, said_at: str) -> dict[int, tuple[str, str | None]]:
    """Entries whose date was changed after the household's word (decision 0190): {id: (date when it was said, date
    now)}, read from each entry's history. Only entries of this count's kind that had a date then are included; an
    entry given its first date (a garden job marked done) is an added entry, not a moved one."""
    when = measure.rule["when"]
    then: dict[int, str | None] = {}
    for row in conn.execute("SELECT record_id, before, after, action FROM core__audit WHERE table_name = ? "
                            "AND action IN ('update', 'action') AND at > ? ORDER BY id",
                            (measure.info.name, said_at)):
        before = json.loads(row["before"]) if row["before"] else {}
        if row["action"] == "action":
            before = (json.loads(row["after"]) or {}).get("before") or before
        if isinstance(before, dict) and when in before and row["record_id"] not in then:
            then[row["record_id"]] = _day(before[when])
    if not then:
        return {}
    marks = ", ".join("?" for _ in then)
    found = {}
    for row in conn.execute(f"SELECT * FROM {measure.info.name} WHERE review_status = 'confirmed' "
                            f"AND id IN ({marks})", list(then)):
        old, now = then[row["id"]], _day(row[when])
        if old is not None and old != now and _matches(measure, dict(row)):
            found[row["id"]] = (old, now)
    return found


def _inside(day: str | None, start: date, end: date) -> bool:
    return day is not None and start.isoformat() <= day <= end.isoformat()


def moved(moves: dict[int, tuple[str, str | None]], start: date, end: date) -> tuple[list[int], list[int]]:
    """Of `date_moves`, the entries moved into this month and those moved out of it, by id."""
    moved_in = [i for i, (old, now) in moves.items() if _inside(now, start, end) and not _inside(old, start, end)]
    moved_out = [i for i, (old, now) in moves.items() if _inside(old, start, end) and not _inside(now, start, end)]
    return moved_in, moved_out


def waiting(conn: sqlite3.Connection, measure: Measure) -> dict[str, int]:
    """New entries suggested by a helper or a spreadsheet and still waiting on Review that would count here once
    accepted, by month ("2026-10"). They are never counted: only a person's Accept on Review makes them entries."""
    found: dict[str, int] = {}
    for values_json in daily.waiting_values(conn, measure.info.name):
        try:
            values = json.loads(values_json)
        except ValueError:
            continue
        day = _day(values.get(measure.rule["when"])) if isinstance(values, dict) else None
        if day and _matches(measure, values):
            found[day[:7]] = found.get(day[:7], 0) + 1
    return found


def covers(said: dict | None, start: date, end: date) -> bool:
    """Whether the statement that holds now covers every day of this month."""
    return said is not None and said["since"] <= start.isoformat() and end.isoformat() <= said["through"]


def months(conn: sqlite3.Connection, measure: Measure, last: date, today: date, shown: int = SHOWN) -> list[Month]:
    """`shown` months, newest first, the first one holding `last`. A month is counted only when the statement that
    holds now covers every day of it; otherwise its count is None and the page says it is not counted yet."""
    said = current(conn, measure.key)
    moves = date_moves(conn, measure, said["said_at"]) if said else {}
    pending = waiting(conn, measure)
    found, start = [], month_start(last)
    for _ in range(shown):
        end = month_end(start)
        covered = covers(said, start, end)
        month = Month(start, end, covered, None, so_far=start <= today <= end, waiting=pending.get(f"{start:%Y-%m}", 0))
        if covered:
            month.count = count(conn, measure, start, end)
            month.changed = changed_since(conn, measure, start, end, said["said_at"])
            moved_in, moved_out = moved(moves, start, end)
            month.moved_in, month.moved_out = len(moved_in), len(moved_out)
        found.append(month)
        start = month_start(start - timedelta(days=1))
    return found


@dataclass
class Against:
    """Month against month (decision 0216): the newest whole month that is counted and the month just before it,
    counted too. Only whole, counted months are compared; a month still going on never is."""
    month: Month
    before: Month

    @property
    def difference(self) -> int:
        return self.month.count - self.before.count


def against(found: list[Month]) -> Against | None:
    """From `months`' list (newest first), the newest whole counted month with a counted month just before it."""
    for newer, older in zip(found, found[1:]):
        if newer.counted and not newer.so_far and older.counted:
            return Against(newer, older)
    return None


def whole_counted(found: list[Month]) -> int:
    """How many months of the list are whole and counted: the baseline collected so far."""
    return sum(1 for m in found if m.counted and not m.so_far)


ASKED = "outcomes.asked_win"  # {"<table>:<id>": {"answer": "yes" or "no", "on": "YYYY-MM-DD"}}, this computer only


def ask_win_tables(registry: dict) -> list:
    """Every switched-on list that declares `ask_win` (decision 0229), never a private one."""
    return [info for info in registry.values() if info.table.ask_win and not info.table.private]


def asked(conn: sqlite3.Connection) -> dict:
    """The household's answers to "Did your records help?", by entry."""
    return dict(settings.get(conn, ASKED, {}) or {})


def to_ask(conn: sqlite3.Connection, registry: dict, start: date, end: date) -> list[dict]:
    """This month's accepted, undeleted entries of every `ask_win` list not answered yet, by date then list and id;
    each row gains `_table` and `_ref` ("<table>:<id>")."""
    said, found = asked(conn), []
    for info in ask_win_tables(registry):
        when = info.table.ask_win["when"]
        for row in conn.execute(f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' "
                                f"AND substr({when}, 1, 10) BETWEEN ? AND ? ORDER BY substr({when}, 1, 10), id",
                                (start.isoformat(), end.isoformat())):
            ref = f"{info.name}:{row['id']}"
            if ref not in said:
                found.append(dict(row, _table=info.name, _ref=ref, _day=str(row[when])[:10]))
    found.sort(key=lambda r: (r["_day"], r["_table"], r["id"]))
    return found


def in_time_rules(registry: dict) -> list[Measure]:
    """Every declared `in_time` of a switched-on list (decision 0226), in the registry's order; never a private or
    health list (refused when the module loads, and left out here as well)."""
    return [Measure(f"{info.name}.{rule['key']}", info, rule) for info in registry.values()
            if not (info.table.private or info.table.health) for rule in info.table.in_time]


def in_time(conn: sqlite3.Connection, registry: dict, measure: Measure, start: date, end: date) -> dict:
    """This month's accepted, undeleted entries of the rule's kind (the same rule as a count), split into those on or
    before the date they had (`by`), those after it, and those with no such date, which are never counted either
    way. Each row gains `_by`, the date it is set against, or None."""
    sql, params = _counted(measure, start, end)
    by, when = measure.rule["by"], measure.rule["when"]
    rows = [dict(r) for r in conn.execute(f"SELECT * {sql} ORDER BY substr({when}, 1, 10), id", params)]
    if "link" in by:
        target = target_table(measure.info.module.name, measure.info.table.columns[by["link"]])
        ids = sorted({r[by["link"]] for r in rows if isinstance(r.get(by["link"]), int)})
        dates_by_id = {r["id"]: r[1] for r in conn.execute(
            f"SELECT id, {by['date']} FROM {target} WHERE id IN ({', '.join('?' for _ in ids)})", ids)} if ids else {}
        for row in rows:
            row["_by"] = dates_by_id.get(row.get(by["link"]))
    else:
        for row in rows:
            row["_by"] = row.get(by["date"])
    found = {"in_time": [], "after": [], "no_date": []}
    for row in rows:
        mark, day = str(row["_by"] or "")[:10], str(row[when] or "")[:10]
        try:
            date.fromisoformat(mark)
        except ValueError:
            row["_by"] = None
            found["no_date"].append(row)
            continue
        row["_by"] = mark
        found["in_time" if day <= mark else "after"].append(row)
    return found


# ---- days of cover kept each day (decision 0235) ---------------------------------------------------------------

@dataclass
class KeptCover:
    """One day's last days-of-cover figure for one supply, beside the aim it was worked out against."""
    day: date
    days: float
    target_days: float
    people: int | None
    pets: int | None


def keep_cover(conn: sqlite3.Connection, supplies: list, today: date) -> None:
    """Keep today's days of cover for each supply Home worked out (watch.Supply), replacing an earlier figure from
    today. A supply with no figure (no people set, say) keeps nothing: a missing day is unknown, never zero. A
    failure is logged and never stops the page."""
    try:
        for supply in supplies:
            if supply.days is None:
                continue
            home = supply.household
            conn.execute("INSERT INTO core__cover_kept (day, supply, days, target_days, people, pets, kept_at) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (supply, day) DO UPDATE SET days = excluded.days, "
                         "target_days = excluded.target_days, people = excluded.people, pets = excluded.pets, "
                         "kept_at = excluded.kept_at WHERE days IS NOT excluded.days OR "
                         "target_days IS NOT excluded.target_days OR people IS NOT excluded.people OR "
                         "pets IS NOT excluded.pets",  # nothing is written when the figure is the same (0392)
                         (today.isoformat(), supply.table, max(0.0, float(supply.days)), float(supply.target_days),
                          home.people if home else None, home.pets if home else None, _now()))
    except sqlite3.Error:
        import logging
        logging.getLogger("dashboard.outcomes").exception("Today's days of cover could not be kept")


def cover_kept(conn: sqlite3.Connection, supply: str, start: date, end: date) -> list[KeptCover]:
    """The kept days of cover for one supply from `start` through `end`, oldest first."""
    return [KeptCover(date.fromisoformat(r["day"]), r["days"], r["target_days"], r["people"], r["pets"])
            for r in conn.execute("SELECT * FROM core__cover_kept WHERE supply = ? AND day BETWEEN ? AND ? "
                                  "ORDER BY day", (supply, start.isoformat(), end.isoformat()))]


# ---- running low kept each day (decision 0236) -------------------------------------------------------------------

@dataclass
class KeptLow:
    """One day's last Running low state: how many records were below their minimum, how many had none left, and
    which records they were (table and id)."""
    day: date
    low: int
    none_left: int
    items: list


def keep_low(conn: sqlite3.Connection, registry: dict, low: list, today: date) -> None:
    """Keep today's Running low list (watch.WatchItem rows Home worked out), replacing an earlier state from today:
    the count, how many had none left, and the records by table and id only. Kept only while some list declares a
    running_low watch, so a household without one keeps nothing. A failure is logged and never stops the page."""
    try:
        if not any(info.table.watch.get("running_low") for info in registry.values()):
            return
        none_left, items = 0, []
        for item in low:
            info = registry.get(item.table)
            rule = info.table.watch.get("running_low") if info else None
            if not rule:
                continue
            row = conn.execute(f"SELECT {rule['quantity']} AS q FROM {info.name} WHERE id = ?",
                               (item.record_id,)).fetchone()
            if row is not None and (row["q"] or 0) <= 0:
                none_left += 1
            items.append({"table": item.table, "id": item.record_id})
        conn.execute("INSERT INTO core__low_kept (day, low, none_left, items, kept_at) VALUES (?, ?, ?, ?, ?) "
                     "ON CONFLICT (day) DO UPDATE SET low = excluded.low, none_left = excluded.none_left, "
                     "items = excluded.items, kept_at = excluded.kept_at WHERE low IS NOT excluded.low OR "
                     "none_left IS NOT excluded.none_left OR items IS NOT excluded.items",  # same state: no write (0392)
                     (today.isoformat(), len(items), none_left, json.dumps(items), _now()))
    except sqlite3.Error:
        import logging
        logging.getLogger("dashboard.outcomes").exception("Today's running low list could not be kept")


def low_kept(conn: sqlite3.Connection, start: date, end: date) -> list[KeptLow]:
    """The kept Running low days from `start` through `end`, oldest first."""
    kept = []
    for r in conn.execute("SELECT * FROM core__low_kept WHERE day BETWEEN ? AND ? ORDER BY day",
                          (start.isoformat(), end.isoformat())):
        try:
            items = [i for i in json.loads(r["items"]) if isinstance(i, dict)]
        except (TypeError, ValueError):
            items = []
        kept.append(KeptLow(date.fromisoformat(r["day"]), r["low"], r["none_left"], items))
    return kept


# ---- questions looked at, kept each day (decision 0237) ----------------------------------------------------------

@dataclass
class KeptLookedAt:
    """One day's last count of the questions that fit and had a current answer, for one module."""
    day: date
    looked_at: int
    fit: int


def keep_looked_at(conn: sqlite3.Connection, covered: dict[str, dict], today: date) -> None:
    """Keep today's questions looked at for each module (questions.coverage results by module), replacing an earlier
    count from today. A failure is logged and never stops the page."""
    try:
        for module, cover in covered.items():
            fit, looked_at = int(cover.get("fit") or 0), int(cover.get("looked_at") or 0)
            conn.execute("INSERT INTO core__looked_at_kept (day, module, looked_at, fit, kept_at) VALUES (?, ?, ?, ?, ?) "
                         "ON CONFLICT (module, day) DO UPDATE SET looked_at = excluded.looked_at, fit = excluded.fit, "
                         "kept_at = excluded.kept_at WHERE looked_at IS NOT excluded.looked_at OR fit IS NOT excluded.fit",
                         (today.isoformat(), module, min(looked_at, fit), fit, _now()))
    except sqlite3.Error:
        import logging
        logging.getLogger("dashboard.outcomes").exception("Today's questions looked at could not be kept")


def looked_at_kept(conn: sqlite3.Connection, module: str, start: date, end: date) -> list[KeptLookedAt]:
    """The kept question counts for one module from `start` through `end`, oldest first."""
    return [KeptLookedAt(date.fromisoformat(r["day"]), r["looked_at"], r["fit"])
            for r in conn.execute("SELECT * FROM core__looked_at_kept WHERE module = ? AND day BETWEEN ? AND ? "
                                  "ORDER BY day", (module, start.isoformat(), end.isoformat()))]
