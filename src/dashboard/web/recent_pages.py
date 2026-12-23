"""Recent activity (decision 0338): what was added, changed, marked done or removed in the last 30 days, newest first by day, one plain sentence each with a link; no value is ever read, and private, health and money lists wait for a pressed Show."""
from __future__ import annotations

import json
from datetime import timedelta

from flask import Blueprint, current_app, make_response, render_template, request

from dashboard.core import daily, dates, records
from dashboard.web import display

recent_pages = Blueprint("recent_pages", __name__)

DAYS = 30
PER = 50
EMPTY = "Nothing has happened in the last 30 days."
KINDS = ("create", "update", "delete", "restore", "action", "undo")
NEXT_TO = 3  # an action's own change to its record is written up to 3 history lines before it
PRIVATE_WORDS = "Private, health and money lists — press Show to see them, on this page only."


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _hidden(info) -> bool:
    """A list whose records wait for a pressed Show: private, health and money lists."""
    table = info.table
    return bool(table.private or table.health or table.ledger)


def _title(info, record: dict) -> str:
    """A record's own name, as written in its name column, or its list and number. Not the longer words a list may
    build from other fields ("3 tins of beans, lent to a name"), which can carry an amount or another value."""
    if info.table.private or info.table.health or info.table.ledger:
        return display.display_name(info, record)
    column = display.name_column(info)
    value = record.get(column.name) if column else None
    text = " ".join(str(value).split()) if value not in (None, "") else ""
    return text[:80] if text else f"{display.table_title(info)} #{record['id']}"


def _result(text) -> dict:
    try:
        found = json.loads(text) if text else {}
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def _sentence(kind: str, info, title: str, label: str) -> str:
    """One plain sentence from the kind of change, the list's name and the record's title; never a value."""
    name, quoted = display.table_title(info), f"‘{title}’"
    if kind == "create":
        return f"Added {quoted} to {name}"
    if kind == "delete":
        return f"Removed {quoted} from {name}"
    if kind == "restore":
        return f"Put back {quoted} in {name}"
    if kind == "skipped":
        return f"Skipped {quoted} this time in {name}"
    if kind == "action":
        rest = label[5:].strip().lower() if label.lower().startswith("mark ") else ""
        return f"Marked {quoted} {rest or 'done'}"
    return f"Changed {quoted} in {name}"


def lines(store: records.Records, today) -> list[dict]:
    """Every line in the window, newest first. Nothing but the kind of change, the list, the record and the day is
    kept from history; before and after values are not read into a line."""
    conn, registry = store.conn, store.registry
    zone = daily.household_zone(conn)
    first = today - timedelta(days=DAYS - 1)
    marks = ",".join("?" for _ in registry)
    if not registry:
        return []
    rows = conn.execute(
        f"SELECT id, at, action, table_name, record_id, after FROM core__audit WHERE at >= ? AND action IN "
        f"({','.join('?' for _ in KINDS)}) AND table_name IN ({marks}) ORDER BY id DESC",
        [(first - timedelta(days=1)).isoformat(), *KINDS, *registry]).fetchall()
    entries = []
    for row in rows:
        try:
            day = daily.local(row["at"], zone).date()
        except (TypeError, ValueError):
            continue
        if first <= day <= today:
            entries.append((row, day))
    undone = {_result(r["after"]).get("operation") for r, _ in entries if r["action"] == "undo"}
    next_to: dict[tuple, list[int]] = {}  # actions and undos by record, so their own change is not told twice
    made: set[tuple] = set()
    for row, _day in entries:
        if row["action"] in ("action", "undo"):
            next_to.setdefault((row["table_name"], row["record_id"]), []).append(row["id"])
            added = _result(row["after"])
            if row["action"] == "action" and added.get("added_table") and added.get("added") is not None:
                made.add((added["added_table"], added["added"]))
    found: list[dict] = []
    names: dict[tuple, tuple] = {}
    for row, day in entries:
        table, record_id, kind = row["table_name"], row["record_id"], row["action"]
        info = registry[table]
        if kind == "undo":
            continue
        if kind == "update" and any(0 < a - row["id"] <= NEXT_TO for a in next_to.get((table, record_id), ())):
            continue
        if kind == "create" and (table, record_id) in made:
            continue
        label, shown = "", kind
        if kind == "action":
            result = _result(row["after"])
            if result.get("operation") in undone:
                continue
            action = next((a for a in info.table.actions if a["key"] == result.get("key")), None) or {}
            label = action.get("label") or ""
            counts = result.get("counts_as") or action.get("counts_as") or "done"
            shown = "skipped" if counts == "skipped" else "action"
        if (table, record_id) not in names:
            try:
                record = store.get(table, record_id, include_deleted=True)
                title = _title(info, record)
                names[(table, record_id)] = (title, record.get("deleted_at") is not None,
                                             record.get("review_status") not in (None, "confirmed"))
            except (records.RecordNotFound, KeyError):
                names[(table, record_id)] = None
        known = names[(table, record_id)]
        if known is None or known[2]:
            continue  # a record that is gone for good, or one still waiting on Review
        title, removed, _waiting = known
        if kind == "create" and removed:
            continue  # added and removed again: the removal says it
        found.append({"day": day, "table": table, "id": record_id, "kind": shown, "hidden": _hidden(info),
                      "words": _sentence(shown, info, title, label), "removed": removed and kind == "delete",
                      "href": f"/t/{table}/{record_id}", "title": title, "times": 1})
    merged: list[dict] = []
    seen: dict[tuple, dict] = {}
    for line in found:  # the same kind of change to the same record on one day is one line
        key = (line["day"], line["table"], line["id"], line["kind"])
        if key in seen:
            seen[key]["times"] += 1
            seen[key]["removed"] = seen[key]["removed"] or line["removed"]
        else:
            seen[key] = line
            merged.append(line)
    return merged


def _paging(total: int) -> dict:
    """Pages of 50 as in decision 0323: `page` from the address, a page past the end is the last, nothing stored."""
    pages = max(1, -(-total // PER))
    text = (request.values.get("page") or "1").strip()
    page = int(text) if text.isascii() and text.isdigit() and len(text) < 12 else 1
    page = min(max(page, 1), pages)
    first = (page - 1) * PER + 1

    def query(number: int) -> str:
        return "/recent" + (f"?page={number}" if number > 1 else "")
    return {"page": page, "pages": pages, "first": first, "last": min(total, page * PER),
            "here": query(page), "newer": query(page - 1) if page > 1 else None,
            "older": query(page + 1) if page < pages else None,
            "words": f"{first:,} to {min(total, page * PER):,} of {total:,}"}


def view(store: records.Records, show: bool) -> dict:
    today = current_app.config["TODAY"]()
    style = dates.household_style(store.conn)
    everything = lines(store, today)
    held = [x for x in everything if x["hidden"]]
    listed = everything if show else [x for x in everything if not x["hidden"]]
    paging = _paging(len(listed))
    days: list[dict] = []
    for line in listed[paging["first"] - 1:paging["last"]]:
        if not days or days[-1]["day"] != line["day"]:
            gap = (today - line["day"]).days
            lead = "Today" if gap == 0 else "Yesterday" if gap == 1 else ""
            days.append({"day": line["day"], "heading": f"{lead} · {dates.show(line['day'], style)}" if lead
                         else dates.show(line["day"], style), "lines": []})
        words = line["words"] + (f" ({line['times']} times)" if line["times"] > 1 else "")
        days[-1]["lines"].append({**line, "words": words, "label": words})
    held_count = len(held)
    return {"days": days, "paging": paging, "total": len(listed), "show": show,
            "empty": EMPTY if not everything else None,
            "none_listed": bool(everything) and not listed,
            "can_show": bool(held_count) and not show, "held": held_count,
            "held_words": f"{held_count:,} change{'s' if held_count != 1 else ''} in private, health or money lists "
                          f"{'is' if held_count == 1 else 'are'} not listed.",
            "private_words": PRIVATE_WORDS}


def _page(show: bool):
    page = view(_store(), show)
    response = make_response(render_template("recent.html", title="Recent activity", view=page))
    if show:
        response.headers["Cache-Control"] = "no-store"  # decision 0123: a shown page is never kept by the browser
    return response


@recent_pages.get("/recent")
def recent_page():
    return _page(show=False)


@recent_pages.post("/recent")
def show_recent_page():
    """Show (decisions 0121 and 0123): a pressed button with the session check, never an address."""
    return _page(show=True)
