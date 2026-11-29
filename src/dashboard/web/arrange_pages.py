"""Arrange this page (decision 0149): move, hide, show and widen the cards of a list's record pages with plain buttons, and put them back as they were."""
from __future__ import annotations

from flask import Blueprint, abort, redirect, request

from dashboard.core import page_layouts, records

arrange_pages = Blueprint("arrange_pages", __name__)
DO = {"earlier": {"move": "earlier"}, "later": {"move": "later"}, "hide": {"hidden": True},
      "show": {"hidden": False}}


def lay_out(conn, info, cards: list[dict]) -> dict:
    """The cards of one record's read view as this list's pages are arranged: those shown, in order and with
    their widths, and those hidden, listed by title only so nothing of them is in the page."""
    rows = page_layouts.saved(conn, page_layouts.record_kind(info.name))
    placed = page_layouts.arrange([(c["key"], c["width"]) for c in cards], rows)
    by_key = {c["key"]: c for c in cards}
    shown, hidden = [], []
    for p in placed:
        card = dict(by_key[p["key"]], width=p["width"], own_width=p["default_width"])
        (hidden if p["hidden"] else shown).append(card)
    return {"shown": shown, "hidden": [{"key": c["key"], "title": c["title"]} for c in hidden],
            "changed": bool(rows), "details_hidden": any(c["key"] == "details" for c in hidden),
            "skip": [c for c in shown if c["kind"] not in ("summary", "stocktake")]}


def _target():
    """The list and record a press came from; a private list has no read view to arrange (decision 0121)."""
    from dashboard.web.pages import _info, _store
    info, store = _info(request.view_args["table"]), _store()
    if info.table.private:
        abort(404)
    try:
        record = store.get(info.name, int(request.form.get("record", "")))
    except (ValueError, records.RecordNotFound):
        abort(404)
    return info, store, record


@arrange_pages.post("/t/<table>/arrange")
def arrange(table):
    """One press: Move earlier, Move later, Hide, Show or a width. A card that is no longer on the page (its
    module switched off) is ignored; anything else not offered is refused."""
    from dashboard.web.pages import record_cards
    info, store, record = _target()
    do, width = request.form.get("do", ""), request.form.get("width", "")
    if (do and do not in DO) or (width and width not in ("1", "2", "3")) or not (do or width):
        abort(400)
    cards = record_cards(store, info, record)
    key = request.form.get("card", "")
    found = next((c for c in cards if c["key"] == key), None)
    if found is not None:
        page_layouts.change(store.conn, page_layouts.record_kind(info.name), [(c["key"], c["width"]) for c in cards],
                            key, width=int(width) if width else None, **DO.get(do, {}))
    where = "arrange-hidden" if do == "hide" or found is None else found["id"]
    return redirect(f"/t/{info.name}/{record['id']}?mode=arrange#{where}")


@arrange_pages.post("/t/<table>/arrange/reset")
def reset(table):
    """Put back as it was: every page of this list goes back to the program's own layout."""
    from dashboard.web.pages import record_cards
    info, store, record = _target()
    page_layouts.reset(store.conn, page_layouts.record_kind(info.name),
                       [(c["key"], c["width"]) for c in record_cards(store, info, record)])
    return redirect(f"/t/{info.name}/{record['id']}?mode=arrange&reset=1#arrange-bar")
