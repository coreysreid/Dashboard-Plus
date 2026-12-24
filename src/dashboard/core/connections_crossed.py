"""What crossed (decision 0353): for each connection, how many records of each list were read or suggested each day; names of lists and counts only, never a value or a record's name, and a size that cannot keep growing."""
from __future__ import annotations

import re
import sqlite3
from datetime import date
from typing import Mapping

from dashboard.core import db
from dashboard.core.connections import TABLE as CONNECTIONS, Connection

TABLE = "core__connection_crossings"
SENSITIVE = "core__connection_crossings_sensitive"  # of the records read, how many had a sensitive detail (0368)
READ, SUGGESTED = "read", "suggested"
EARLIER = "earlier"      # the one line that everything older than the kept months is added to
MONTHS_BY_DAY = 12       # a line a day for this many whole months before this one, then a line a month
YEARS_BY_MONTH = 5       # a line a month for this many years, then one total
LIST_NAME = re.compile(r"[a-z][a-z0-9_]*__[a-z][a-z0-9_]*")


def note(conn: sqlite3.Connection, link: Connection, what: str, counts: Mapping[str, int]) -> None:
    """Inside a transaction: add this request to today's lines, {list: how many records}. A list with none found is
    kept as asked for. Anything that is not a list's own name is refused, so a value can never end up here."""
    if any(not LIST_NAME.fullmatch(name) for name in counts):
        raise ValueError("What crossed keeps the names of lists only.")
    if not counts:
        return
    today = date.today()
    if conn.execute(f"SELECT 1 FROM {TABLE} WHERE connection_id = ? AND span = ?",
                    (link.id, today.isoformat())).fetchone() is None:
        add_up_older(conn, link.id, today)
    for name, records in counts.items():
        _add(conn, link.id, today.isoformat(), name, what, records, 1)


def note_read(conn: sqlite3.Connection, link: Connection, counts: Mapping[str, int],
              sensitive: Mapping[str, int] | None = None) -> None:
    """Keep that these records are about to be sent, and how many of them hold a sensitive detail (decision 0368). If it
    cannot be kept, this fails and nothing is sent."""
    if counts:
        with db.transaction(conn):
            note(conn, link, READ, counts)
            for name, records in (sensitive or {}).items():
                if name not in counts:
                    raise ValueError("Only a list that was read can have sensitive details read.")
                if records:
                    _add_sensitive(conn, link.id, date.today().isoformat(), name, records)


def _add_sensitive(conn, link_id: int, span: str, name: str, records: int) -> None:
    conn.execute(f"INSERT INTO main.{SENSITIVE} (connection_id, span, list_name, records) VALUES (?, ?, ?, ?) "
                 "ON CONFLICT (connection_id, span, list_name) DO UPDATE SET records = records + excluded.records",
                 (link_id, span, name, records))


def _add(conn, link_id: int, span: str, name: str, what: str, records: int, requests: int) -> None:
    conn.execute(f"INSERT INTO main.{TABLE} (connection_id, span, list_name, what, records, requests) VALUES (?, ?, ?, ?, ?, ?) "
                 "ON CONFLICT (connection_id, span, list_name, what) DO UPDATE SET records = records + excluded.records, "
                 "requests = requests + excluded.requests", (link_id, span, name, what, records, requests))


def add_up_older(conn: sqlite3.Connection, link_id: int, today: date) -> None:
    """Inside a transaction: turn whole months of days older than a year into a line a month, and months older than
    five years into one total, so a connection's record stays small however long it is used."""
    first_day = f"{today.year - MONTHS_BY_DAY // 12:04d}-{today.month:02d}-01"
    first_month = f"{today.year - YEARS_BY_MONTH:04d}-{today.month:02d}"
    _move(conn, link_id, "length(span) = 10 AND span < ?", first_day, "substr(span, 1, 7)")
    _move(conn, link_id, "length(span) = 7 AND span != 'earlier' AND span < ?", first_month, f"'{EARLIER}'")


def _move(conn, link_id: int, which: str, before: str, into: str) -> None:
    old = conn.execute(f"SELECT {into}, list_name, what, SUM(records), SUM(requests) FROM main.{TABLE} "
                       f"WHERE connection_id = ? AND {which} GROUP BY 1, 2, 3", (link_id, before)).fetchall()
    if old:
        conn.execute(f"DELETE FROM main.{TABLE} WHERE connection_id = ? AND {which}", (link_id, before))
        for span, name, what, records, requests in old:
            _add(conn, link_id, span, name, what, records, requests)
    old = conn.execute(f"SELECT {into}, list_name, SUM(records) FROM main.{SENSITIVE} WHERE connection_id = ? AND {which} "
                       "GROUP BY 1, 2", (link_id, before)).fetchall()
    if old:
        conn.execute(f"DELETE FROM main.{SENSITIVE} WHERE connection_id = ? AND {which}", (link_id, before))
        for span, name, records in old:
            _add_sensitive(conn, link_id, span, name, records)


# ----- reading it, for the household only ----------------------------------------------------------------------

def on(conn: sqlite3.Connection, link_id: int, span: str) -> dict[str, int]:
    """{"read": records, "suggested": records} for one day, all lists together."""
    found = dict.fromkeys((READ, SUGGESTED), 0)
    found.update(tuple(r) for r in conn.execute(f"SELECT what, SUM(records) FROM {TABLE} WHERE connection_id = ? "
                                                "AND span = ? GROUP BY what", (link_id, span)))
    return found


def spans(conn: sqlite3.Connection, link_id: int) -> list[str]:
    """The days, then months, then "earlier" that hold anything, newest first."""
    return [r[0] for r in conn.execute(f"SELECT DISTINCT span FROM {TABLE} WHERE connection_id = ? "
                                       f"ORDER BY span = '{EARLIER}', span DESC", (link_id,))]


def lines(conn: sqlite3.Connection, link_id: int, span: str) -> list[dict]:
    """One line per list: {list, read, suggested, requests, sensitive}, in the lists' own name order."""
    held = dict(tuple(r) for r in conn.execute(f"SELECT list_name, records FROM {SENSITIVE} WHERE connection_id = ? "
                                               "AND span = ?", (link_id, span)))
    found: dict[str, dict] = {}
    for name, what, records, requests in conn.execute(
            f"SELECT list_name, what, records, requests FROM {TABLE} WHERE connection_id = ? AND span = ? "
            "ORDER BY list_name", (link_id, span)):
        line = found.setdefault(name, {"list": name, READ: None, SUGGESTED: None, "requests": 0,
                                       "sensitive": held.get(name, 0)})
        line[what] = records
        line["requests"] += requests
    return list(found.values())


# ----- a restore -----------------------------------------------------------------------------------------------

def everything(conn: sqlite3.Connection) -> dict[str, list[tuple]]:
    """{key_id: every line}, for a restore to keep. A data file from before decision 0353 has none."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (TABLE,)).fetchone():
        return {}
    found = {r[0]: [] for r in conn.execute(f"SELECT key_id FROM {CONNECTIONS}")}
    for row in conn.execute(f"SELECT c.key_id, x.span, x.list_name, x.what, x.records, x.requests FROM {TABLE} x "
                            f"JOIN {CONNECTIONS} c ON c.id = x.connection_id"):
        found[row[0]].append(tuple(row)[1:])
    return found


def sensitive_everything(conn: sqlite3.Connection) -> dict[str, list[tuple]]:
    """{key_id: every line of sensitive details read}, for a restore to keep beside `everything`."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (SENSITIVE,)).fetchone():
        return {}
    found: dict[str, list[tuple]] = {}
    for row in conn.execute(f"SELECT c.key_id, x.span, x.list_name, x.records FROM {SENSITIVE} x "
                            f"JOIN {CONNECTIONS} c ON c.id = x.connection_id"):
        found.setdefault(row[0], []).append(tuple(row)[1:])
    return found


def keep(conn: sqlite3.Connection, today: Mapping[str, list[tuple]],
         sensitive: Mapping[str, list[tuple]] | None = None) -> None:
    """In a restored copy, put back today's record for every connection today's records know: an older copy cannot
    make it look as if less was read. A connection only the copy knows keeps the copy's lines."""
    with db.transaction(conn):
        for link_id, key_id in conn.execute(f"SELECT id, key_id FROM {CONNECTIONS}").fetchall():
            if key_id in today:
                conn.execute(f"DELETE FROM main.{TABLE} WHERE connection_id = ?", (link_id,))
                conn.execute(f"DELETE FROM main.{SENSITIVE} WHERE connection_id = ?", (link_id,))
                for line in today[key_id]:
                    _add(conn, link_id, *line)
                for line in (sensitive or {}).get(key_id, []):
                    _add_sensitive(conn, link_id, *line)
