"""Saved list views (decisions 0380 and 0394): a named way of sorting and filtering one list, kept for each person, or for the household while nobody signs in."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from dashboard.core import db, fraud_guard, list_filters, list_sorting
from dashboard.errors import PlainError

TABLE = "core__list_views"
MAX_NAME = 40
NO_SORT = "-"  # what a view that only filters keeps as its sort: no column, so the list's own order
MAX_PER_LIST = 12  # a row of chips above a list stays short enough to read


class ViewProblem(PlainError):
    """A saved view that cannot be made or changed, in words for the household."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def check_name(typed) -> str:
    """A clean name, or a ViewProblem. Never a password-like word (decision 0141)."""
    name = " ".join(str(typed or "").split())
    if not name:
        raise ViewProblem("Give this view a name.")
    if len(name) > MAX_NAME:
        raise ViewProblem(f"Use {MAX_NAME} letters or fewer for the name.")
    refused = fraud_guard.check(name, None)
    if refused:
        raise ViewProblem(f"The name {refused}")
    return name


def _mine(uid: str | None) -> tuple[str, tuple]:
    return ("owner_uid IS NULL", ()) if not uid else ("owner_uid = ?", (uid,))


def listing(conn: sqlite3.Connection, list_name: str, uid: str | None) -> list[dict]:
    """This person's saved views of one list (the household's when nobody signs in), oldest first."""
    where, args = _mine(uid)
    rows = conn.execute(f"SELECT id, name, sort, COALESCE(filters, '') AS filters FROM main.{TABLE} "
                        f"WHERE list_name = ? AND {where} ORDER BY id", (list_name, *args)).fetchall()
    return [dict(r, sort="" if r["sort"] == NO_SORT else r["sort"]) for r in rows]


def get(conn: sqlite3.Connection, view_id, list_name: str, uid: str | None) -> dict | None:
    """One saved view, only if it is this person's and belongs to this list."""
    where, args = _mine(uid)
    row = conn.execute(f"SELECT id, name, sort FROM main.{TABLE} WHERE id = ? AND list_name = ? AND {where}",
                       (view_id, list_name, *args)).fetchone() if str(view_id).isdecimal() else None
    return dict(row) if row else None


def save(conn: sqlite3.Connection, list_name: str, uid: str | None, name, levels, filters=()) -> int:
    """Save `levels` and `filters` under `name`. A name already used for this list is replaced by the new sort and
    filters. Refused, with nothing saved, for a view that neither sorts nor filters or when the row of views is full."""
    name = check_name(name)
    sort, kept = list_sorting.encode(levels), list_filters.encode(filters)
    if not sort and not kept:
        raise ViewProblem("Sort or filter the list first, then save the view.")
    where, args = _mine(uid)
    with db.transaction(conn):
        same = conn.execute(f"SELECT id FROM main.{TABLE} WHERE list_name = ? AND {where} AND name = ? COLLATE NOCASE",
                            (list_name, *args, name)).fetchone()
        if same:
            conn.execute(f"UPDATE main.{TABLE} SET sort = ?, filters = ? WHERE id = ?", (sort or NO_SORT, kept, same["id"]))
            return same["id"]
        if len(listing(conn, list_name, uid)) >= MAX_PER_LIST:
            raise ViewProblem(f"This list has {MAX_PER_LIST} saved views, the most there can be. Delete one first.")
        return conn.execute(f"INSERT INTO main.{TABLE} (list_name, name, sort, filters, owner_uid, created_at) "
                            f"VALUES (?, ?, ?, ?, ?, ?)", (list_name, name, sort or NO_SORT, kept, uid or None, _now())).lastrowid


def rename(conn: sqlite3.Connection, view_id, list_name: str, uid: str | None, name) -> None:
    """Give a saved view a new name."""
    name = check_name(name)
    view = get(conn, view_id, list_name, uid)
    if view is None:
        raise ViewProblem("That saved view is not there any more.")
    where, args = _mine(uid)
    with db.transaction(conn):
        if conn.execute(f"SELECT 1 FROM main.{TABLE} WHERE list_name = ? AND {where} AND name = ? COLLATE NOCASE "
                        f"AND id != ?", (list_name, *args, name, view["id"])).fetchone():
            raise ViewProblem("Another saved view of this list already has that name.")
        conn.execute(f"UPDATE main.{TABLE} SET name = ? WHERE id = ?", (name, view["id"]))


def delete(conn: sqlite3.Connection, view_id, list_name: str, uid: str | None) -> None:
    """Delete a saved view. Nothing in the list changes."""
    view = get(conn, view_id, list_name, uid)
    if view is None:
        raise ViewProblem("That saved view is not there any more.")
    with db.transaction(conn):
        conn.execute(f"DELETE FROM main.{TABLE} WHERE id = ?", (view["id"],))
