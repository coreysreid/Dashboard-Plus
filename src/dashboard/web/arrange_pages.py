"""Arrange this page and Arrange Home (decisions 0149 and 0153): move, hide, show and widen cards with plain buttons, or drag a card into place (decision 0227), and put them back as they were."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, request

from dashboard.core import page_layouts, records

arrange_pages = Blueprint("arrange_pages", __name__)
DO = {"earlier": {"move": "earlier"}, "later": {"move": "later"}, "hide": {"hidden": True},
      "show": {"hidden": False}, "place": {}}


def _place(conn, page: str, cards: list[dict]) -> dict:
    """The cards of one kind of page as the household arranged them: those shown, in order and with their widths,
    and those hidden, listed by title only so nothing of them is in the page."""
    rows = page_layouts.saved(conn, page)
    placed = page_layouts.arrange([(c["key"], c["width"]) for c in cards], rows)
    by_key = {c["key"]: c for c in cards}
    shown, hidden = [], []
    for p in placed:
        card = dict(by_key[p["key"]], width=p["width"], own_width=p["default_width"], chosen=p["chosen"])
        (hidden if p["hidden"] else shown).append(card)
    return {"shown": shown, "hidden": [{"key": c["key"], "title": c["title"]} for c in hidden],
            "changed": bool(rows), "hidden_keys": {c["key"] for c in hidden}}


def lay_out(conn, info, cards: list[dict]) -> dict:
    """The cards of one record's read view as this list's pages are arranged (decision 0149)."""
    layout = _place(conn, page_layouts.record_kind(info.name), cards)
    layout["details_hidden"] = "details" in layout["hidden_keys"]
    layout["skip"] = [c for c in layout["shown"] if c["kind"] not in ("summary", "stocktake")]
    # Cards fit the grid's columns where the household did not press a width (decision 0156)
    for card, fit in zip(layout["shown"], page_layouts.fitted(layout["shown"])):
        card["fit"] = fit
    return layout


def lay_out_home(conn, cards: list[dict]) -> dict:
    """Home's cards as the household arranged them (decision 0153)."""
    layout = _place(conn, page_layouts.HOME, cards)
    layout["attention_hidden"] = "needs-attention" in layout["hidden_keys"]
    return layout


def _press(conn, page: str, cards: list[dict]) -> str:
    """One press: Move earlier, Move later, Hide, Show or a width, or a card dropped in place (`do=place` with
    `before`, the key of the card it now goes before, or empty for the end; decision 0227). A card that is not on the
    page now (its module switched off, nothing to say) changes nothing, nor does a drop before a card that has gone
    since the page was drawn; anything else not offered is refused. Returns where to land."""
    do, width = request.form.get("do", ""), request.form.get("width", "")
    if (do and do not in DO) or (width and width not in ("1", "2", "3")) or not (do or width):
        abort(400)
    key = request.form.get("card", "")
    found = next((c for c in cards if c["key"] == key), None)
    if do == "place":
        before = request.form.get("before", "")
        if found is not None and before != key:
            try:
                page_layouts.change(conn, page, [(c["key"], c["width"]) for c in cards], key, before=before)
            except page_layouts.LayoutError:
                pass  # dropped before a card hidden or gone since the page was drawn: the page as it is now shows
        return found["id"] if found is not None else "arrange-hidden"
    if found is not None:
        page_layouts.change(conn, page, [(c["key"], c["width"]) for c in cards], key,
                            width=int(width) if width else None, **DO.get(do, {}))
    return "arrange-hidden" if do == "hide" or found is None else found["id"]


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
    """One press on a record's page; the layout is the same for every record of the list."""
    from dashboard.web.pages import record_cards
    info, store, record = _target()
    where = _press(store.conn, page_layouts.record_kind(info.name), record_cards(store, info, record))
    return redirect(f"/t/{info.name}/{record['id']}?mode=arrange#{where}")


@arrange_pages.post("/t/<table>/arrange/reset")
def reset(table):
    """Put back as it was: every page of this list goes back to the program's own layout."""
    from dashboard.web.pages import record_cards
    info, store, record = _target()
    page_layouts.reset(store.conn, page_layouts.record_kind(info.name),
                       [(c["key"], c["width"]) for c in record_cards(store, info, record)])
    return redirect(f"/t/{info.name}/{record['id']}?mode=arrange&reset=1#arrange-bar")


def _home_cards() -> list[dict]:
    """Home's cards as they are now; with no data folder or nothing switched on there is nothing to arrange."""
    from dashboard.web.home import cards_at_level
    cards = cards_at_level(current_app.config["HOME_CONTEXT"]()["cards"])
    if not cards:
        abort(404)
    return cards


@arrange_pages.post("/arrange-home")
def arrange_home():
    """One press on Arrange Home (decision 0153)."""
    cards = _home_cards()
    where = _press(current_app.config["CONNECT"](), page_layouts.HOME, cards)
    return redirect(f"/?mode=arrange#{where}")


@arrange_pages.post("/arrange-home/reset")
def reset_home():
    """Put back as it was: Home goes back to the program's own order and widths."""
    cards = _home_cards()
    page_layouts.reset(current_app.config["CONNECT"](), page_layouts.HOME, [(c["key"], c["width"]) for c in cards])
    return redirect("/?mode=arrange&reset=1#arrange-bar")
