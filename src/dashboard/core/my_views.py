"""My views (decision 0155): a household's own pages of declared displays and simple tables, saved as a definition only, checked against the declarations, with history and Undo."""
from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import date, datetime, timedelta, timezone

from dashboard.core import db, fraud_guard
from dashboard.core.schema import target_table

TABLE = "core__views"
VERSION = 1  # the shape of a saved definition; a later program reads an older one or explains why it cannot
MAX_PANELS = 12  # decision 0340: up to twelve tiles in a view (it was three in decision 0155)
MAX_VIEWS = 20  # decision 0340: a sensible number of views for one household
WHO = (("household", "Household"), ("only_me", "Only me"))  # decision 0342: a mark only, until accounts exist
WHO_NOTE = ("Only me is a mark for now: everyone sees the view, if they can see the lists in it. To keep a list to "
            "yourself, use Who sees each list in Settings.")
MAX_PURPOSE = 100  # decision 0340: an optional one-line purpose
MAX_COLUMNS = 6
MAX_NAME = 60
ROW_LIMIT = 50  # rows a table panel shows; the rest are on the list's own page
DISPLAY_KINDS = ("chart", "calendar", "bars", "timeline", "compare", "costs")  # each about one record
KINDS = DISPLAY_KINDS + ("table", "due", "card")
# Decision 0341: a "card" tile is only a reference to one of Home's cards, by its key (`needs-attention`,
# `supplies:<table>`, ...). What it shows is drawn when the view is opened; nothing it shows is ever stored.
CARD_KEY = re.compile(r"[a-z][a-z0-9_:-]{0,79}")
# Decision 0166. Running costs: Money out linked to one record, over a period of whole calendar months. Due this
# month: every list's due dates (the same as Things to do) in one calendar month. Never a rolling count of days.
COST_PERIODS = (("this", "This month"), ("last", "Last month"), ("3", "This month and the 2 before"),
                ("12", "This month and the 11 before"), ("year", "This year"), ("last_year", "Last year"),
                ("by_month", "Month by month: this month and the 11 before"))  # decision 0187: a total per month
DUE_PERIODS = (("this", "Due this month"), ("next", "Due next month"))
NOT_IN_TABLE = ("links", "file", "longtext")  # never a table column: many values, a file, or a long note
FILTER_TYPES = ("link", "choice", "boolean", "date", "datetime")
DAYS = {"before": (0, 7, 30, 90), "since": (30, 90, 365)}  # the only date filters: no typed expression

# What a panel says when its definition no longer fits what is switched on and declared. Never a guess.
OFF = "This part is switched off. Its records are kept; turn it on to see this view again."
GONE_RECORD = "The record this view used is no longer available. Choose another record or remove this panel."
GONE_SOURCE = ("This panel used a chart or list that Dashboard Plus no longer has. Choose another or remove this "
               "panel.")
GONE_CHOICE = "This panel used a choice that is no longer offered. Change this panel or remove it."
NEWER = "This view was saved by a newer Dashboard Plus. Update Dashboard Plus to see it; nothing has been changed."


class ViewProblem(ValueError):
    """A view or panel that cannot be saved, in words for the household. Never contains what was refused."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def check_name(typed) -> tuple[str, str | None]:
    """The name as it will be kept (spaces tidied), or a problem. A card number, code, password, bank account or
    ID number is refused (decision 0141), and the refusal never repeats what was typed."""
    name = " ".join(str(typed or "").split())
    if not name:
        return name, "Give the view a name, such as “Rex this season”."
    if len(name) > MAX_NAME:
        return name, f"A view's name can be at most {MAX_NAME} letters."
    refused = fraud_guard.check(name, None)
    if refused:
        return "", f"The name {refused}"
    return name, None


def check_purpose(typed) -> tuple[str, str | None]:
    """The one-line purpose as it will be kept (blank is fine), or a problem. It goes through the same guard as the
    name (decision 0141), and a refusal never repeats what was typed."""
    purpose = " ".join(str(typed or "").split())
    if len(purpose) > MAX_PURPOSE:
        return purpose, f"A view's purpose can be at most {MAX_PURPOSE} letters."
    refused = fraud_guard.check(purpose, None) if purpose else None
    if refused:
        return "", f"The purpose {refused}"
    return purpose, None


def _row(row) -> dict:
    return {"id": row["id"], "key": row["view_key"], "version": row["version"], "name": row["name"],
            "purpose": row["purpose"], "who": row["who"], "on_home": bool(row["on_home"]), "panels": json.loads(row["panels"]), "updated_at": row["updated_at"],
            "deleted_at": row["deleted_at"]}


def get(conn: sqlite3.Connection, view_id, include_deleted: bool = False) -> dict | None:
    """One saved view, or None if there is none (or it is deleted)."""
    try:
        view_id = int(view_id)
    except (TypeError, ValueError):
        return None
    row = conn.execute(f"SELECT * FROM {TABLE} WHERE id = ?", (view_id,)).fetchone()
    if row is None or (row["deleted_at"] and not include_deleted):
        return None
    return _row(row)


def views(conn: sqlite3.Connection, home_only: bool = False) -> list[dict]:
    """Every saved view, by name; or only those pinned on Home."""
    where = "deleted_at IS NULL" + (" AND on_home = 1" if home_only else "")
    return [_row(r) for r in conn.execute(f"SELECT * FROM {TABLE} WHERE {where} ORDER BY lower(name), id")]


def _state(view: dict) -> dict:
    return {"name": view["name"], "purpose": view.get("purpose", ""), "who": view.get("who", "household"), "on_home": bool(view["on_home"]),
            "panels": view["panels"]}


def _older(state: dict) -> dict:
    """A history line written before a field existed means the field's starting value, so Undo still works."""
    return {"purpose": "", "who": "household", **state}


def _audit(conn, actor: str, action: str, view_id: int, before, after) -> int:
    cursor = conn.execute(
        "INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (_now(), actor, action, TABLE, view_id, json.dumps(before, sort_keys=True) if before is not None else None,
         json.dumps(after, sort_keys=True) if after is not None else None))
    return cursor.lastrowid


def shape(panels) -> list[dict]:
    """The panels as they are kept: a list of up to twelve, each a known kind with only its own keys. What each one
    names is checked against the declarations by the page that saves it (my_view_panels.check)."""
    if not isinstance(panels, list) or len(panels) > MAX_PANELS:
        raise ViewProblem(f"A view has at most {MAX_PANELS} panels.")
    kept = []
    for panel in panels:
        if not isinstance(panel, dict) or panel.get("kind") not in KINDS or not isinstance(panel.get("table"), str):
            raise ViewProblem("That panel is not one Dashboard Plus can show.")
        if panel["kind"] == "table":
            columns = panel.get("columns")
            if not isinstance(columns, list) or not 1 <= len(columns) <= MAX_COLUMNS \
                    or len(set(columns)) != len(columns) or not all(isinstance(c, str) for c in columns):
                raise ViewProblem(f"Choose from 1 to {MAX_COLUMNS} columns.")
            kept.append({"kind": "table", "table": panel["table"], "columns": list(columns),
                         "filter": _keep(panel.get("filter"), ("column", "op", "value", "gid")),
                         "sort": _keep(panel.get("sort"), ("column", "desc"))})
        elif panel["kind"] == "card":  # a reference to one of Home's cards, never what it shows (decision 0341)
            if not isinstance(panel.get("key"), str) or not CARD_KEY.fullmatch(panel["key"]):
                raise ViewProblem("That tile is not one Dashboard Plus can show.")
            kept.append({"kind": "card", "table": "", "key": panel["key"]})
        elif panel["kind"] == "due":  # every list together: no list and no record, only the month (decision 0166)
            kept.append({"kind": "due", "table": "", "period": str(panel.get("period") or "")})
        else:
            subject = _keep(panel.get("subject"), ("table", "id", "gid"))
            if subject is None:
                raise ViewProblem("Choose who or what this panel is about.")
            kept.append({"kind": panel["kind"], "table": panel["table"], "key": str(panel.get("key") or ""),
                         "subject": subject, "period": str(panel.get("period") or "")})
    return kept


def _keep(part, keys: tuple) -> dict | None:
    return {k: part[k] for k in keys if k in part} if isinstance(part, dict) else None


def check_who(typed) -> str:
    """"household" or "only_me", nothing else."""
    if typed not in dict(WHO):
        raise ViewProblem("Choose who the view is for: Household or Only me.")
    return typed


def create(conn: sqlite3.Connection, name, on_home: bool = False, panels=(), actor: str = "person",
           purpose="", who="household") -> int:
    """A new view with a random key (never made from its name), saved with one history line."""
    name, problem = check_name(name)
    if problem:
        raise ViewProblem(problem)
    purpose, problem = check_purpose(purpose)
    if problem:
        raise ViewProblem(problem)
    who = check_who(who)
    if len(views(conn)) >= MAX_VIEWS:
        raise ViewProblem(f"You have {MAX_VIEWS} views, the most there can be. Delete one to make another.")
    kept = shape(list(panels))
    now = _now()
    with db.transaction(conn):
        view_id = conn.execute(
            f"INSERT INTO main.{TABLE} (view_key, version, name, purpose, who, on_home, panels, created_at, updated_at) "
            f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (uuid.uuid4().hex, VERSION, name, purpose, who, int(bool(on_home)),
                                                    json.dumps(kept), now, now)).lastrowid
        _audit(conn, actor, "create", view_id, None,
               {"name": name, "purpose": purpose, "who": who, "on_home": bool(on_home), "panels": kept})
    return view_id


def change(conn: sqlite3.Connection, view_id: int, *, name=None, on_home: bool | None = None, panels=None,
           actor: str = "person", action: str = "update", purpose=None, who=None) -> int | None:
    """Rename, give a purpose, pin or unpin on Home, or replace the panels. Returns the history line's number (for Undo), or None when
    nothing changed."""
    view = get(conn, view_id)
    if view is None:
        raise ViewProblem("That view does not exist or has been deleted.")
    after = _state(view)
    if name is not None:
        after["name"], problem = check_name(name)
        if problem:
            raise ViewProblem(problem)
    if purpose is not None:
        after["purpose"], problem = check_purpose(purpose)
        if problem:
            raise ViewProblem(problem)
    if who is not None:
        after["who"] = check_who(who)
    if on_home is not None:
        after["on_home"] = bool(on_home)
    if panels is not None:
        after["panels"] = shape(panels)
    before = _state(view)
    if after == before:
        return None
    with db.transaction(conn):
        conn.execute(f"UPDATE main.{TABLE} SET name = ?, purpose = ?, who = ?, on_home = ?, panels = ?, version = ?, "
                     f"updated_at = ? WHERE id = ?", (after["name"], after["purpose"], after["who"], int(after["on_home"]),
                                       json.dumps(after["panels"]), VERSION, _now(), view["id"]))
        return _audit(conn, actor, action, view["id"], before, after)


def delete(conn: sqlite3.Connection, view_id: int, actor: str = "person") -> int:
    """Delete a view. Its row is kept so Undo can bring it back; no household record is touched."""
    view = get(conn, view_id)
    if view is None:
        raise ViewProblem("That view does not exist or has been deleted.")
    with db.transaction(conn):
        conn.execute(f"UPDATE main.{TABLE} SET deleted_at = ?, updated_at = ? WHERE id = ?", (_now(), _now(), view["id"]))
        return _audit(conn, actor, "delete", view["id"], _state(view), None)


def undo(conn: sqlite3.Connection, view_id: int, op, actor: str = "person") -> bool:
    """Undo one change by its history line: a deleted view comes back, an edit goes back to what it was. Only
    while nothing has changed since; otherwise nothing happens and False is returned."""
    try:
        op = int(op)
    except (TypeError, ValueError):
        return False
    line = conn.execute("SELECT action, before, after FROM core__audit WHERE id = ? AND table_name = ? AND "
                        "record_id = ?", (op, TABLE, int(view_id))).fetchone()
    if line is None:
        return False
    view = get(conn, view_id, include_deleted=True)
    if view is None:
        return False
    if line["action"] == "delete":
        later = conn.execute("SELECT 1 FROM core__audit WHERE table_name = ? AND record_id = ? AND id > ?",
                             (TABLE, view["id"], op)).fetchone()
        if not view["deleted_at"] or later:
            return False
        with db.transaction(conn):
            conn.execute(f"UPDATE main.{TABLE} SET deleted_at = NULL, updated_at = ? WHERE id = ?", (_now(), view["id"]))
            _audit(conn, actor, "restore", view["id"], None, _state(view))
        return True
    if line["action"] not in ("update", "undo") or view["deleted_at"] or not line["before"]:
        return False
    if _older(json.loads(line["after"])) != _state(view):
        return False  # changed again since: Undo would throw that change away
    before = _older(json.loads(line["before"]))
    return change(conn, view["id"], name=before["name"], purpose=before["purpose"], who=before["who"], on_home=before["on_home"],
                  panels=before["panels"], actor=actor, action="undo") is not None


def history(conn: sqlite3.Connection, view_id: int, limit: int = 20) -> list[dict]:
    """The latest changes to one view, newest first."""
    rows = conn.execute("SELECT id, at, actor, action FROM core__audit WHERE table_name = ? AND record_id = ? "
                        "ORDER BY id DESC LIMIT ?", (TABLE, int(view_id), limit))
    return [dict(r) for r in rows]


# ----- whole calendar months (decision 0166) ------------------------------------------------------------------

def _month_start(day: date, back: int = 0) -> date:
    months = day.year * 12 + day.month - 1 - back
    return date(months // 12, months % 12 + 1, 1)


def _month_end(first: date) -> date:
    return _month_start(first, -1) - timedelta(days=1)


def cost_bounds(period: str, today: date) -> tuple[date, date]:
    """The first and last day of a running costs period, by the household's calendar (never a rolling 30 days)."""
    if period == "last":
        first = _month_start(today, 1)
        return first, _month_end(first)
    if period in ("3", "12", "by_month"):
        return _month_start(today, 2 if period == "3" else 11), _month_end(_month_start(today))
    if period == "year":
        return date(today.year, 1, 1), date(today.year, 12, 31)
    if period == "last_year":
        return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
    return _month_start(today), _month_end(_month_start(today))


def due_bounds(period: str, today: date) -> tuple[date, date]:
    """The first and last day of the month a due table shows: this month or next month."""
    first = _month_start(today, -1 if period == "next" else 0)
    return first, _month_end(first)


# ----- simple tables: one declared list, its declared columns, one filter and a sort -------------------------

def table_columns(info) -> list:
    """The columns a table panel may show: every declared column except many links, files and long notes."""
    return [c for c in info.table.columns.values() if c.type not in NOT_IN_TABLE and not c.unseen]


def filter_columns(registry: dict, info, off: set) -> list:
    """The columns a table may be filtered by: a link, choice, yes/no or date, never a private one (its value
    would show in the filter's words) and never a link into a list that is private or switched off."""
    found = []
    for c in info.table.columns.values():
        if c.sensitive or c.type not in FILTER_TYPES or c.name in off:
            continue
        if c.type == "link":
            target = registry.get(target_table(info.module.name, c))
            if target is None or target.table.private:
                continue
        found.append(c)
    return found


def sort_columns(info, off: set) -> list:
    """The columns a table may be sorted by: never a private one, whose order alone would give its values away."""
    return [c for c in table_columns(info) if not c.sensitive and c.name not in off]


def _gid(conn, table: str, record_id) -> str | None:
    from dashboard.core import sync
    if not sync.has_identity(conn, table):
        return None
    row = conn.execute(f"SELECT {sync.ID} FROM {table} WHERE id = ?", (record_id,)).fetchone()
    return row[0] if row else None


def subject_ref(conn, table: str, record_id: int) -> dict:
    """How a panel keeps the record it is about: its local number and its permanent ID, so a different record
    with the same name or number is never shown instead."""
    return {"table": table, "id": int(record_id), "gid": _gid(conn, table, record_id)}


def find_subject(conn, ref: dict) -> int | None:
    """The record a saved reference names, if it is still there and not deleted; never another one."""
    try:
        record_id = int(ref.get("id"))
    except (TypeError, ValueError):
        return None
    row = conn.execute(f"SELECT deleted_at FROM {ref['table']} WHERE id = ?", (record_id,)).fetchone()
    if row is None or row["deleted_at"]:
        return None
    if ref.get("gid") and _gid(conn, ref["table"], record_id) != ref["gid"]:
        return None
    return record_id


def check_table(conn, registry: dict, panel: dict, off: set) -> str | None:
    """Why a saved table panel cannot be shown now, or None. Every name in it must still be declared."""
    info = registry[panel["table"]]
    shown = {c.name for c in table_columns(info)}
    if any(c not in shown for c in panel["columns"]):
        return GONE_CHOICE
    sort, found = panel.get("sort"), panel.get("filter")
    if (sort is not None and not isinstance(sort, dict)) or (found is not None and not isinstance(found, dict)):
        return GONE_CHOICE
    if sort and sort.get("column") != "id" and sort.get("column") not in {c.name for c in sort_columns(info, off)}:
        return GONE_CHOICE
    if not found:
        return None
    column = next((c for c in filter_columns(registry, info, off) if c.name == found.get("column")), None)
    if column is None:
        return GONE_CHOICE
    op, value = found.get("op"), found.get("value")
    if column.type == "link":
        if op != "is":
            return GONE_CHOICE
        target = target_table(info.module.name, column)
        if find_subject(conn, {"table": target, "id": value, "gid": found.get("gid")}) is None:
            return GONE_RECORD
    elif column.type == "choice":
        if op != "is" or value not in {c.key for c in column.choices}:
            return GONE_CHOICE
    elif column.type == "boolean":
        if op != "is" or value not in ("1", "0"):
            return GONE_CHOICE
    elif op not in DAYS or value not in [str(n) for n in DAYS[op]]:
        return GONE_CHOICE
    return None


def table_rows(conn, info, panel: dict, today: date, limit: int = ROW_LIMIT) -> tuple[list[dict], int]:
    """A table panel's rows: accepted and undeleted records of the list, filtered and sorted only by the saved,
    checked choices (names that are declared columns, values passed as parameters). Returns (rows, how many in all)."""
    where, params = ["deleted_at IS NULL", "review_status = 'confirmed'"], []
    found = panel.get("filter")
    if found:
        column = info.table.columns[found["column"]]
        if column.type in ("date", "datetime"):
            day = f"substr({column.name}, 1, 10)"
            n = int(found["value"])
            if found["op"] == "before":
                where.append(f"{column.name} IS NOT NULL AND {day} <= ?")
                params.append((today + timedelta(days=n)).isoformat())
            else:
                where.append(f"{column.name} IS NOT NULL AND {day} BETWEEN ? AND ?")
                params += [(today - timedelta(days=n)).isoformat(), today.isoformat()]
        elif column.type == "boolean":
            where.append(f"{column.name} = ?")
            params.append(int(found["value"]))
        else:
            where.append(f"{column.name} = ?")
            params.append(int(found["value"]) if column.type == "link" else found["value"])
    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) FROM {info.name} WHERE {clause}", params).fetchone()[0]
    sort = dict({"column": "id", "desc": True}, **(panel.get("sort") or {}))
    direction = "DESC" if sort.get("desc") else "ASC"
    nulls = f"{sort['column']} IS NULL, " if sort["column"] != "id" else ""  # an empty value sorts last both ways
    rows = conn.execute(f"SELECT * FROM {info.name} WHERE {clause} ORDER BY {nulls}{sort['column']} {direction}, "
                        f"id {direction} LIMIT ?", [*params, limit])
    from dashboard.core.records import _without_retired
    return [_without_retired(info, dict(r)) for r in rows], total
