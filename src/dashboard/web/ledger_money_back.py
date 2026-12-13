"""Linked money back (decision 0161): from a Money in's own page, Show, choose the earlier Money out it came back for and optionally a matching Stock money back record, Review after its own Show, save one link, and Undo it with one press; amounts only after a pressed Show."""
from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from dashboard.core import dates, records, records_ledger as ledger, records_ledger_money_back as money_back
from dashboard.web import display
from dashboard.web.ledger_pages import HIDDEN, _private, _store

ledger_money_back_pages = Blueprint("ledger_money_back", __name__)

CLOSED = "Private. Show amounts to see transaction details."
PICK = "Which Money out was this money back for?"
STOCK_PICK = "Does this also have a Stock money back record?"
STOCK_HELP = ("Choose this only if you recorded the same money back in Household stock. Linking it will not make "
              "another Money in or change your stock count.")
REVIEW = ("This links records you already made. It will not add money to an account, take goods off a shelf or "
          "change the original Money out.")
LINKED = "Linked this Money in to the earlier Money out. No transaction was added or changed."
UNDO_ASK = "Remove this link? Both Money transactions will stay as they are."
UNDO_ASK_STOCK = "The Stock money back record will stay too."
REMOVED = "Link removed. Both Money entries are still here."
REMOVED_STOCK = "Link removed. Both Money entries and the Stock money back are still here."
SPLIT = ("If this Money in covers several purchases, it can be linked to only one of them for now; leave it unlinked "
         "if none fits.")


def tools(store: records.Records, info, record: dict | None) -> list[dict]:
    """The button a Money in or Money out page offers beside Edit. It reads the same whether or not a link exists,
    so the page says nothing about links before Show."""
    if not record or record.get("deleted_at"):
        return []
    found = ledger.role_of(store.registry, info)
    if found is None or found[1] != "transactions" or money_back.table(found[0]) is None:
        return []
    href = f"/ledger/{found[0].module}/money-back/{record['id']}"
    if record.get("direction") == "in":
        return [{"href": href, "words": "Link this money back to a purchase", "key": "money-back"}]
    if record.get("direction") == "out":
        return [{"href": href, "words": "Money back for this purchase", "key": "money-back"}]
    return []


def _ledger(store: records.Records, module: str) -> ledger.Ledger:
    led = ledger.of_module(store.registry, module)
    if led is None or money_back.table(led) is None:
        abort(404)
    return led


def _entry(store, led, record_id: int) -> dict:
    found = money_back._transaction(store.conn, led, record_id)
    if found is None:
        abort(404)
    return found


def _lookups(store, led) -> dict:
    """The words every transaction on the page is named with, read once (decision 0207): category and group names,
    and each account's name, so a list of 200 Money out asks nothing per row."""
    return {"names": ledger.category_names(store.conn, led), "groups": ledger.group_names(store.conn, led),
            "accounts": {r["id"]: r["name"] for r in store.conn.execute(f"SELECT id, name FROM {led.table('accounts')}")}}


def _words(store, led, entry: dict, style: str, look: dict) -> dict:
    """One transaction as Review and the pages read it after Show: its day, account, category and amount."""
    return {"id": entry["id"], "day": dates.show(entry["happened_on"], style), "iso": entry["happened_on"],
            "account": look["accounts"].get(entry["account"]) or "", "payee": entry.get("payee") or "",
            "category": ledger.category_text(store.conn, led, entry["category"], look["names"], look["groups"]),
            "amount": ledger.money_words(entry["amount"], entry["currency"]), "currency": entry["currency"],
            "direction": "Money in" if entry["direction"] == "in" else "Money out",
            "href": f"/t/{led.table('transactions')}/{entry['id']}"}


def _stock_in_name(store, info, movement: dict) -> str:
    """What a Stock in was for, by its first required link (an item's name), else the list's own words."""
    from dashboard.core.schema import target_table
    for column in info.table.columns.values():
        if column.type == "link" and column.required and movement.get(column.name) is not None:
            target = store.registry.get(target_table(info.module.name, column))
            row = store.conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (movement[column.name],)).fetchone() \
                if target is not None else None
            if row is not None:
                return display.display_name(target, dict(row), store)
    return display.display_name(info, movement, store)


def _stock_words(store, led, record: dict | None, style: str) -> dict | None:
    if record is None:
        return None
    refunds = money_back.stock_info(store.registry, led)
    movement = record["movement"]
    name = _stock_in_name(store, record["movement_info"], movement) if movement else "a Stock in that is gone"
    return {"id": record["id"], "day": dates.show(record["day"], style), "stock_in": name,
            "amount": ledger.money_words(record["amount"], record["currency"]),
            "href": f"/t/{refunds.name}/{record['id']}" if refunds is not None else None}


def _render(module: str, record_id: int, show: bool, step: str = "status", notice: str | None = None,
            errors: dict | None = None, status: int = 200, chosen: dict | None = None):
    """Every step of linking money back is this one page: the status of one transaction (closed until Show), the
    picker, Review (closed until its own Show) and the Undo question."""
    store = _store()
    led = _ledger(store, module)
    entry = _entry(store, led, record_id)
    style, look = dates.household_style(store.conn), _lookups(store, led)
    me = _words(store, led, entry, style, look)
    chosen = chosen or {}
    context = {"led": led, "entry": me, "show": show, "step": step, "notice": notice, "errors": errors or {},
               "hidden": HIDDEN, "closed": CLOSED, "is_in": entry["direction"] == "in", "words": {
                   "pick": PICK, "stock_pick": STOCK_PICK, "stock_help": STOCK_HELP, "review": REVIEW,
                   "over_question": money_back.OVER_QUESTION, "over_yes": money_back.OVER_YES,
                   "undo_ask": UNDO_ASK, "undo_ask_stock": UNDO_ASK_STOCK, "no_stock": money_back.NO_STOCK,
                   "split": SPLIT}}
    saved = money_back.saved_link(store.conn, led, record_id) if entry["direction"] == "in" else None
    context["saved"] = saved
    if show and entry["direction"] == "in" and saved:
        out = money_back._transaction(store.conn, led, saved["money_out"])
        context["linked_to"] = _words(store, led, out, style, look) if out else None
        context["linked_stock"] = _stock_words(store, led, money_back.stock_record(store.conn, store.registry, led,
                                                                              saved["stock_refund"]), style)
    if show and entry["direction"] == "out":
        context["backs"] = [dict(_words(store, led, money_back._transaction(store.conn, led, r["money_in"]), style,
                                        look), stock=bool(r["stock"]))
                            for r in money_back.for_money_out(store.conn, store.registry, led, record_id)]
    stock_on = money_back.stock_info(store.registry, led) is not None
    context["stock_on"] = stock_on
    if step == "pick" and show:
        typed = " ".join(request.form.get("words", "").split())[:60]
        context["typed"] = typed
        context["candidates"] = [dict(_words(store, led, dict(c, currency=entry["currency"]), style, look))
                                 for c in money_back.candidates(store.conn, led, entry, typed, look["names"])]
        context["stocks"] = [_stock_words(store, led, s, style) for s in money_back.stock_choices(
            store.conn, store.registry, led, entry["currency"], record_id)]
        context["picked"] = chosen.get("money_out") or (saved or {}).get("money_out")
        context["picked_stock"] = chosen.get("stock_refund") or (saved or {}).get("stock_refund")
    if step == "review":
        out = money_back._transaction(store.conn, led, chosen.get("money_out"))
        if out is None or out["direction"] != "out":
            return _render(module, record_id, True, "pick", errors={"money_out": "Choose the Money out this money "
                                                                                 "back was for."}, status=422)
        context["out"] = _words(store, led, out, style, look)
        stock = money_back.stock_record(store.conn, store.registry, led, chosen.get("stock_refund")) \
            if chosen.get("stock_refund") and stock_on else None
        context["stock"] = _stock_words(store, led, stock, style)
        context["chosen"] = {"money_out": out["id"], "stock_refund": stock["id"] if stock else "",
                             "more_than_paid": chosen.get("more_than_paid")}
        context["sums"] = money_back.over_original(store.conn, led, entry, out, (saved or {}).get("id"))
        context["currency_differs"] = out["currency"] != entry["currency"]
    if step == "undo" and saved is None:
        return _render(module, record_id, False, notice="This Money in has no money-back link to undo.")
    return _private(render_template("ledger_money_back.html", title="Money back for a purchase" if entry["direction"]
                                    == "in" else "Money back for this purchase", **context), True), status


def _chosen() -> dict:
    def number(name):
        try:
            return int(request.form.get(name) or 0) or None
        except ValueError:
            return None
    return {"money_out": number("money_out"), "stock_refund": number("stock_refund"),
            "more_than_paid": request.form.get("more_than_paid") == "yes"}


@ledger_money_back_pages.get("/ledger/<module>/money-back/<int:record_id>")
def status_page(module, record_id):
    return _render(module, record_id, show=False)


@ledger_money_back_pages.post("/ledger/<module>/money-back/<int:record_id>")
def show_status(module, record_id):
    """Show this entry's link, or, for a Money in with none yet, the picker: a pressed button with the page token."""
    store = _store()
    led = _ledger(store, module)
    entry = _entry(store, led, record_id)
    if entry["direction"] == "in" and money_back.saved_link(store.conn, led, record_id) is None:
        return _render(module, record_id, True, "pick")
    return _render(module, record_id, True)


@ledger_money_back_pages.post("/ledger/<module>/money-back/<int:record_id>/pick")
def pick(module, record_id):
    """The picker again: Change link, Change Money out, or a search typed in its box (never put in the address)."""
    return _render(module, record_id, True, "pick", chosen=_chosen())


@ledger_money_back_pages.post("/ledger/<module>/money-back/<int:record_id>/review")
def review(module, record_id):
    """Review the link: closed until its own Show, even after the picker was shown."""
    return _render(module, record_id, request.form.get("show") == "yes", "review", chosen=_chosen())


@ledger_money_back_pages.post("/ledger/<module>/money-back/<int:record_id>/save")
def save(module, record_id):
    """Save the one link a person reviewed: a new link, or the Money in's own link changed. Every rule is checked
    again by the record service; a refusal adds nothing and returns to Review."""
    store = _store()
    led = _ledger(store, module)
    entry = _entry(store, led, record_id)
    if entry["direction"] != "in":
        abort(404)
    chosen = _chosen()
    values = {"money_in": record_id, "money_out": chosen["money_out"], "stock_refund": chosen["stock_refund"],
              "more_than_paid": "yes" if chosen["more_than_paid"] else "no"}
    saved = money_back.saved_link(store.conn, led, record_id)
    try:
        if saved is None:
            store.create(money_back.table(led), values)
        else:
            store.update(money_back.table(led), saved["id"], {k: v for k, v in values.items() if k != "money_in"})
    except records.ValidationError as error:
        return _render(module, record_id, True, "review", errors=error.problems, status=422, chosen=chosen)
    return _render(module, record_id, True, notice=LINKED)


@ledger_money_back_pages.post("/ledger/<module>/money-back/<int:record_id>/undo")
def undo(module, record_id):
    """Undo link: first the question, then one press removes only the link. Both transactions and any Stock money
    back record stay as they are; the link stays in history and can be brought back after its checks."""
    store = _store()
    led = _ledger(store, module)
    saved = money_back.saved_link(store.conn, led, record_id)
    if request.form.get("confirm") != "yes" or saved is None:
        return _render(module, record_id, False, "undo")
    store.delete(money_back.table(led), saved["id"])
    return _render(module, record_id, False, notice=REMOVED_STOCK if saved["stock_refund"] else REMOVED)
