"""Arrange this page (decision 0149): a kind of page's card order, hidden cards and widths, saved with a history line."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from dashboard.core import db

TABLE = "core__page_layouts"
HISTORY = TABLE  # history lines are kept in core__audit under this name, record_id 0
WIDTHS = (1, 2, 3)
MOVES = ("earlier", "later")


class LayoutError(ValueError):
    """A change this page cannot make, such as a card that is not on it."""


HOME = "home"  # the page kind of Home (decision 0153)


def record_kind(table: str) -> str:
    """The page kind every record of one list shares, such as 'record:pets__pets' for all pets."""
    return f"record:{table}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def saved(conn: sqlite3.Connection, page: str) -> dict[str, dict]:
    """{card key: {position, hidden, width}} as saved for this kind of page; empty means the default layout."""
    return {r["card_key"]: {"position": r["position"], "hidden": bool(r["hidden"]), "width": r["width"]}
            for r in conn.execute(f"SELECT card_key, position, hidden, width FROM {TABLE} WHERE page_kind = ?",
                                  (page,))}


def arrange(defaults: list[tuple[str, int]], rows: dict[str, dict]) -> list[dict]:
    """Every card on the page now, in the household's order: [{key, width, hidden, default_width}].

    `defaults` is the program's own order with each card's own width. `chosen` says the household pressed a width
    for the card; a card without one fits itself to the screen (decision 0156). A saved key that is not on the page (its
    module switched off, its list gone) is ignored. A card that is not in the saved layout (a new chart, a module
    switched on) goes in its default place: straight after the card it follows by default."""
    keys = [k for k, _ in defaults]
    own = dict(defaults)
    order = sorted((k for k in keys if k in rows), key=lambda k: (rows[k]["position"], keys.index(k)))
    for i, key in enumerate(keys):
        if key in rows:
            continue
        before = next((keys[j] for j in range(i - 1, -1, -1) if keys[j] in order), None)
        order.insert(order.index(before) + 1 if before else 0, key)
    return [{"key": k, "default_width": own[k], "hidden": bool(rows.get(k, {}).get("hidden")),
             "width": (rows.get(k, {}).get("width") or own[k]), "chosen": rows.get(k, {}).get("width") is not None}
            for k in order]


def _with_absent(placed: list[dict], rows: dict[str, dict]) -> list[dict]:
    """The cards on the page now, in order, with each saved card that is not on the page now (an empty Needs
    attention, a module switched off) put back where it was saved, marked `absent`. Saving this whole order keeps
    an absent card's place among the others, so it comes back there (decision 0153)."""
    order = [dict(c, absent=False) for c in placed]
    present = {c["key"] for c in placed}
    for key in sorted((k for k in rows if k not in present), key=lambda k: (rows[k]["position"], k)):
        after = None
        for i, card in enumerate(order):
            if card["key"] in rows and rows[card["key"]]["position"] <= rows[key]["position"]:
                after = i
        order.insert(0 if after is None else after + 1, {"key": key, "absent": True, **rows[key]})
    return order


def _snapshot(cards: list[dict]) -> list[list]:
    return [[c["key"], int(c["hidden"]), c["width"]] for c in cards if not c.get("absent")]


def _write(conn, page: str, cards: list[dict], before: list[dict], action: str, actor: str, what: dict) -> int:
    now = _now()
    with db.transaction(conn):
        for position, card in enumerate(cards):
            if card.get("absent"):  # not on the page now: only its place among the others moves
                conn.execute(f"UPDATE {TABLE} SET position = ? WHERE page_kind = ? AND card_key = ?",
                             (position, page, card["key"]))
                continue
            width = card["width"] if card.get("chosen") else None  # a width the household pressed (decision 0156)
            conn.execute(f"INSERT INTO {TABLE} (page_kind, card_key, position, hidden, width, updated_at) "
                         f"VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(page_kind, card_key) DO UPDATE SET "
                         f"position = excluded.position, hidden = excluded.hidden, width = excluded.width, "
                         f"updated_at = excluded.updated_at",
                         (page, card["key"], position, int(card["hidden"]), width, now))
        cursor = conn.execute(
            "INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
            "VALUES (?, ?, ?, ?, 0, ?, ?)",
            (now, actor, action, HISTORY, json.dumps({"page": page, "cards": _snapshot(before)}, sort_keys=True),
             json.dumps(dict(what, page=page, cards=_snapshot(cards)), sort_keys=True)))
    return cursor.lastrowid


def change(conn: sqlite3.Connection, page: str, defaults: list[tuple[str, int]], key: str, *,
           move: str | None = None, hidden: bool | None = None, width: int | None = None,
           before: str | None = None, actor: str = "person") -> bool:
    """Move one card earlier or later among the cards shown, put it just before another shown card (`before`, its
    key) or after the last one (`before=""`, decision 0227), hide or show it, or set its width (1 to 3 columns).
    Saves the whole page's layout and one history line; returns False when nothing changed."""
    drop_at = before
    rows = saved(conn, page)
    before = arrange(defaults, rows)
    cards = _with_absent(before, rows)
    found = next((c for c in cards if c["key"] == key and not c["absent"]), None)
    if found is None:
        raise LayoutError(f"There is no card '{key}' on this page.")
    if move is not None and move not in MOVES:
        raise LayoutError("A card moves earlier or later.")
    if width is not None and width not in WIDTHS:
        raise LayoutError("A card is 1, 2 or 3 columns wide.")
    what = {}
    if move:
        shown = [c for c in cards if not c["hidden"] and not c["absent"]]
        if not found["hidden"] and found in shown:
            at = shown.index(found)
            other = at - 1 if move == "earlier" else at + 1
            if 0 <= other < len(shown):
                target = shown[other]
                cards.remove(found)
                place = cards.index(target)
                cards.insert(place if move == "earlier" else place + 1, found)
                what["moved"] = move
    if drop_at is not None and not found["hidden"]:
        shown = [c for c in cards if not c["hidden"] and not c["absent"]]
        target = next((c for c in shown if c["key"] == drop_at), None) if drop_at else None
        if drop_at and target is None:
            raise LayoutError(f"There is no card '{drop_at}' shown on this page.")
        order = [c["key"] for c in shown]
        if target is not found:
            cards.remove(found)
            if target is None:  # after the last card shown, before any hidden or absent card that follows it
                last = [c for c in cards if not c["hidden"] and not c["absent"]]
                cards.insert(cards.index(last[-1]) + 1 if last else 0, found)
            else:
                cards.insert(cards.index(target), found)
        if [c["key"] for c in cards if not c["hidden"] and not c["absent"]] != order:
            what["moved"] = "placed"
    if hidden is not None and found["hidden"] != hidden:
        found["hidden"] = hidden
        what["hidden" if hidden else "shown"] = key
    if width is not None and (found["width"] != width or not found["chosen"]):
        # Pressing a width keeps it, even the card's own width: such a card no longer fits itself to the screen
        found["width"], found["chosen"] = width, True
        what["width"] = width
    if not what:
        return False
    what["card"] = key
    _write(conn, page, cards, before, "page_layout", actor, what)
    return True


def reset(conn: sqlite3.Connection, page: str, defaults: list[tuple[str, int]], actor: str = "person") -> bool:
    """Put back as it was: forget this kind of page's layout, with one history line. False if nothing was saved."""
    if not saved(conn, page):
        return False
    before = arrange(defaults, saved(conn, page))
    now = _now()
    with db.transaction(conn):
        conn.execute(f"DELETE FROM {TABLE} WHERE page_kind = ?", (page,))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, ?, 'page_layout_reset', ?, 0, ?, ?)",
                     (now, actor, HISTORY, json.dumps({"page": page, "cards": _snapshot(before)}, sort_keys=True),
                      json.dumps({"page": page}, sort_keys=True)))
    return True


def history(conn: sqlite3.Connection, page: str, limit: int = 20) -> list[dict]:
    """The latest layout changes for this kind of page, newest first."""
    rows = conn.execute("SELECT id, at, actor, action, before, after FROM core__audit WHERE table_name = ? AND "
                        "json_extract(after, '$.page') = ? ORDER BY id DESC LIMIT ?", (HISTORY, page, limit))
    return [{"id": r["id"], "at": r["at"], "actor": r["actor"], "action": r["action"],
             "before": json.loads(r["before"]), "after": json.loads(r["after"])} for r in rows]


MOST_COLUMNS = 8  # the most grid columns fitted for; a wider grid uses these widths
SHRINK, SHRINK_SUMMARY, GROW, BLANK = 3, 1, 2, 100  # what each change costs; a blank grid cell costs the most


def fit(cards: list[dict], columns: int) -> list[int]:
    """How many columns each card spans when the grid has `columns` columns, in page order (decision 0156).

    A width the household pressed is kept (no wider than the grid). Every other card may shrink to one column
    or grow by one so that no grid cell is left blank before the last row: Summary shrinks most readily, so it
    sits beside a chart at three columns. The order never changes; the fewest blank cells win, then the fewest
    changes. `cards` are dicts with `width`, `chosen` and `kind`."""
    def options(card):
        own = min(card["width"], columns)
        if card.get("chosen"):
            return [(own, 0)]
        found = [(own, 0)]
        found += [(s, (SHRINK_SUMMARY if card.get("kind") == "summary" else SHRINK) * (own - s))
                  for s in range(own - 1, 0, -1)]
        if own < columns and own < 2:
            found.append((own + 1, GROW))
        return found

    best: dict[int, tuple[int, list[int]]] = {0: (0, [])}  # cells filled in the current row -> (cost, spans)
    for card in cards:
        after: dict[int, tuple[int, list[int]]] = {}
        for fill, (cost, spans) in best.items():
            for span, change in options(card):
                if fill + span <= columns:
                    total, now = cost + change, fill + span
                else:  # the card starts a new row; the cells left in this one stay blank
                    total, now = cost + change + BLANK * (columns - fill), span
                now %= columns
                if now not in after or total < after[now][0]:
                    after[now] = (total, spans + [span])
        best = after
    return min(best.values(), key=lambda found: found[0])[1] if cards else []


def fitted(cards: list[dict]) -> list[str]:
    """Each card's spans for every grid of 2 to MOST_COLUMNS columns, as "columns:span" words for the page."""
    by_columns = {n: fit(cards, n) for n in range(2, MOST_COLUMNS + 1)}
    return [" ".join(f"{n}:{by_columns[n][i]}" for n in by_columns) for i in range(len(cards))]
