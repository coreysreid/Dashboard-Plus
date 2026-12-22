"""What is sensitive (decision 0351): one tag with a reason for every private detail and private or health list, and the household's own marks for more, which helpers are never sent."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from dashboard.core import db, schema
from dashboard.errors import PlainError

TABLE = "core__sensitive_marks"
# The reasons a detail or a whole list is sensitive, in the words the page uses. A module names one with `tag`.
REASONS = {"medical": "medical", "money": "money", "number": "a serial, registration or account number",
           "personal": "personal"}
YOURS = "marked by your household"  # the reason shown for a household's own mark
NOT_A_DETAIL = "That detail could not be found, so nothing was marked."
ALREADY = "That detail is always sensitive, so it does not need a mark. Nothing was changed."


class MarkError(PlainError):
    """A mark was refused; nothing was changed."""


# ----- the tags modules carry -------------------------------------------------------------------------------------

def list_reason(table) -> str | None:
    """Why a whole list is sensitive, or None when only some (or none) of its details are."""
    if not (table.private or table.health):
        return None
    return table.tag or ("medical" if table.health else "money" if table.ledger else "personal")


def reason(table, column) -> str | None:
    """Why one detail is sensitive, or None for an ordinary detail. The module's own `tag` first; without one, an
    amount of money is money, a detail of a sensitive list has its list's reason, and anything else is personal, so
    no private detail is ever without a reason."""
    if not column.sensitive:
        return None
    return column.tag or ("money" if column.type == "money" else list_reason(table) or "personal")


# ----- the household's own marks ----------------------------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def marks(conn: sqlite3.Connection) -> frozenset[tuple[str, str]]:
    """Every (list, detail) the household marked. A data file from before decision 0351 has none."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (TABLE,)).fetchone():
        return frozenset()
    return frozenset((r[0], r[1]) for r in conn.execute(f"SELECT list_name, detail FROM {TABLE}"))


def _audit(conn, actor: str, action: str, record_id: int, name: str, detail: str, now: str) -> None:
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, ?, NULL, ?)",
                 (now, actor, action, TABLE, record_id, json.dumps({"list": name, "detail": detail}, sort_keys=True)))


def mark(conn: sqlite3.Connection, registry: dict, wanted: set[tuple[str, str]], actor: str = "person") -> int:
    """Mark ordinary details as sensitive, all or none. Returns how many were not marked before."""
    for name, detail in wanted:
        info = registry.get(name)
        column = info.table.columns.get(detail) if info else None
        if column is None:
            raise MarkError(NOT_A_DETAIL)
        if column.sensitive:
            raise MarkError(ALREADY)
    return _keep(conn, wanted, "sensitive_mark", actor)


def _keep(conn, wanted, action: str, actor: str) -> int:
    now, new = _now(), 0
    with db.transaction(conn):
        for name, detail in sorted(wanted):
            cursor = conn.execute(f"INSERT OR IGNORE INTO {TABLE} (list_name, detail, marked_at) VALUES (?, ?, ?)",
                                  (name, detail, now))
            if cursor.rowcount:
                _audit(conn, actor, action, cursor.lastrowid, name, detail, now)
                new += 1
    return new


def take_off(conn: sqlite3.Connection, name: str, detail: str, actor: str = "person") -> bool:
    """Take off one of the household's own marks. A module's own tag is not a mark, so it can never be taken off."""
    with db.transaction(conn):
        row = conn.execute(f"SELECT id FROM {TABLE} WHERE list_name = ? AND detail = ?", (name, detail)).fetchone()
        if row is None:
            return False
        conn.execute(f"DELETE FROM {TABLE} WHERE id = ?", (row["id"],))
        _audit(conn, actor, "sensitive_unmark", row["id"], name, detail, _now())
    return True


# ----- a restore never takes a mark off (after decision 0307) -----------------------------------------------------

def marked_since(conn: sqlite3.Connection, line: int) -> set[tuple[str, str]]:
    """The details marked after history line `line`, whatever happened to them later."""
    return {(d["list"], d["detail"]) for d in (json.loads(r[0]) for r in conn.execute(
        "SELECT after FROM core__audit WHERE table_name = ? AND action LIKE 'sensitive_mark%' AND id > ?",
        (TABLE, line)))}


def keep_marks(conn: sqlite3.Connection, wanted: set[tuple[str, str]], actor: str) -> int:
    """In a prepared copy, add the marks today's records have and the copy lacks. Returns how many were added."""
    return _keep(conn, set(wanted) - marks(conn), "sensitive_mark_kept", actor)


# ----- what a mark can be told from -------------------------------------------------------------------------------

def touches(registry: dict, name: str, marked: frozenset) -> bool:
    """Whether a list, or any list its links lead to however far, has a marked detail. The words of a refused
    suggestion can repeat what a record holds ("only 5 left"), so for such a list a helper is told less."""
    lists, seen, waiting = {n for n, _detail in marked}, set(), [name]
    while waiting and lists:
        here = waiting.pop()
        if here in lists:
            return True
        info = registry.get(here)
        if here in seen or info is None:
            continue
        seen.add(here)
        waiting += [schema.target_table(info.module.name, c) for c in info.table.columns.values()
                    if c.type in ("link", "links")]
    return False
