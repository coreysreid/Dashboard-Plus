"""The Shopping list (decision 0177): add what is running low, add anything else, tick it off in the shop, print it, and bring the ticked lines in through Review.

Only the household's own pages reach these addresses (the session cookie and page token, as every page); the helper
API has no way in. Nothing here changes a Stock amount: "We're home: bring these in" puts the ticked lines on Review
as one receipt (decision 0170), and Stock rises only when the household accepts it there. Pages are never cached.
"""
from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for

from dashboard.core import daily, dates, fraud_guard, proposals, records, shopping
from dashboard.core.units import unit_for
from dashboard.errors import PlainError
from dashboard.web import display
from dashboard.web.receipt_pages import _checked
from dashboard.web.review import visible

shopping_pages = Blueprint("shopping", __name__)
PREFIX = "/shopping"

NOTICES = {
    "removed": "Took {name} off the list. Keep at least is not changed.",
    "back": "Put it back on the list.",
    "cleared": "Took the ticked lines off the list. Nothing was added to Stock.",
}


@shopping_pages.after_request
def never_kept(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _owner(store):
    _movements, owner, _rule = shopping.tables(store.registry)
    if owner is None:
        abort(404)  # Stock is switched off: there is nothing to shop for
    return owner


def amount_words(value, unit) -> str:
    """"4 tins", "1 tin", "1.5 kg" or "4": an amount in its own unit, never converted."""
    if value in (None, ""):
        return ""
    return f"{value} {unit_for(value, unit)}" if unit else str(value)


def _shown(line: shopping.Line) -> dict:
    unit = line.item_unit if line.item is not None and not line.unit_changed else line.unit
    facts = None
    if line.item is not None and line.have is not None:
        facts = f"{amount_words(line.have, line.item_unit)} at home"
        if line.keep is not None:
            facts += f"; keep at least {amount_words(line.keep, line.item_unit)}"
    now = None
    if line.short is not None and line.amount is not None and line.short != line.amount and not line.unit_changed:
        now = f"To reach your Keep at least now: {amount_words(line.short, line.item_unit)}."
    return {"id": line.id, "words": visible(line.words), "amount": line.amount or "", "unit": unit or "",
            "amount_words": amount_words(line.amount, line.unit), "picked": line.picked, "item": line.item,
            "facts": facts, "now": now, "gone": line.gone, "group": line.category or "Other things",
            "unit_changed": (f"{line.words} is now counted in {line.item_unit or 'no unit'}: change its amount."
                             if line.unit_changed else None)}


def _groups(shown: list[dict]) -> list[dict]:
    groups: list[dict] = []
    for line in shown:
        if not groups or groups[-1]["title"] != line["group"]:
            groups.append({"title": line["group"], "lines": []})
        groups[-1]["lines"].append(line)
    return groups


def _items(store, owner) -> list[tuple[int, str]]:
    """Stock items not on the list yet, for Add something: (id, "Rice (kg)")."""
    on = {l.item for l in shopping.lines(store) if l.item is not None}
    unit = "unit" if "unit" in owner.table.columns else "NULL"
    return [(r["id"], visible(r["name"] + (f" ({r['unit']})" if r["unit"] else ""))) for r in store.conn.execute(
        f"SELECT id, name, {unit} AS unit FROM {owner.name} WHERE deleted_at IS NULL AND name IS NOT NULL "
        f"ORDER BY name COLLATE NOCASE") if r["id"] not in on]


def _list_page(store, error=None, typed=None, status=200):
    owner = _owner(store)
    shown = [_shown(l) for l in shopping.lines(store)]
    done = request.args.get("done", "")
    notice = None
    if done == "filled":
        added, already = request.args.get("added", "0"), request.args.get("already", "0")
        added = int(added) if added.isdigit() else 0
        already = int(already) if already.isdigit() else 0
        if added:
            notice = f"Added {added} item{'' if added == 1 else 's'} below your Keep at least."
            if already:
                notice += f" {already} {'was' if already == 1 else 'were'} on the list already."
        elif already:
            notice = "Everything below your Keep at least is on the list already."
        else:
            notice = "Nothing is below your chosen minimum. Add items if you want a list for this trip."
    elif done == "removed":
        notice = NOTICES["removed"].format(name=visible(request.args.get("name", "it")[:shopping.MAX_WORDS]))
    elif done in NOTICES:
        notice = NOTICES[done]
    undo = request.args.get("line", "") if done == "removed" else ""
    return render_template(
        "shopping.html", step="list", groups=_groups(shown), total=len(shown),
        picked=sum(1 for l in shown if l["picked"]), owner=display.table_title(owner), owner_name=owner.name,
        items=_items(store, owner), error=error, typed=typed or {}, notice=notice,
        undo=int(undo) if undo.isdigit() else None, max_words=shopping.MAX_WORDS), status


@shopping_pages.get(PREFIX)
def shopping_list():
    return _list_page(_store())


def _back(line_id: int | None = None, **args):
    return redirect(url_for("shopping.shopping_list", **args, _anchor=f"line-{line_id}" if line_id else None))


@shopping_pages.post(PREFIX + "/fill")
def fill():
    store = _store()
    _owner(store)
    try:
        added, already = shopping.fill_from_minimums(store)
    except PlainError as refusal:
        return _list_page(store, str(refusal), status=400)
    return _back(done="filled", added=len(added), already=already)


@shopping_pages.post(PREFIX + "/add")
def add():
    store = _store()
    _owner(store)
    words, chosen, typed = request.form.get("words", ""), request.form.get("item", ""), request.form.get("amount", "")
    try:
        if chosen.isdigit():
            line_id, _name = shopping.add(store, "", typed, item_id=int(chosen))
        else:
            line_id, _name = shopping.add(store, words, typed)
    except PlainError as refusal:
        keep = {"amount": typed[:20]}
        if not fraud_guard.in_any_text(words):
            keep["words"] = words[:shopping.MAX_WORDS]
        return _list_page(store, str(refusal), keep, 400)
    return _back(line_id)


def _line_action(line_id: int, act):
    store = _store()
    _owner(store)
    try:
        return act(store)
    except PlainError as refusal:
        return _list_page(store, str(refusal), status=400)


@shopping_pages.post(PREFIX + "/<int:line_id>/tick")
def tick(line_id):
    picked = request.form.get("picked") == "1"
    return _line_action(line_id, lambda store: (shopping.tick(store.conn, line_id, picked), _back(line_id))[1])


@shopping_pages.post(PREFIX + "/<int:line_id>/amount")
def change(line_id):
    typed = request.form.get("amount", "")
    return _line_action(line_id, lambda store: (shopping.change_amount(store, line_id, typed), _back(line_id))[1])


@shopping_pages.post(PREFIX + "/<int:line_id>/remove")
def remove(line_id):
    def act(store):
        name = shopping.remove(store.conn, line_id)
        return _back(done="removed", name=name, line=line_id)
    return _line_action(line_id, act)


@shopping_pages.post(PREFIX + "/<int:line_id>/put-back")
def put_back(line_id):
    return _line_action(line_id, lambda store: (shopping.put_back(store.conn, line_id),
                                                _back(line_id, done="back"))[1])


@shopping_pages.post(PREFIX + "/clear-ticked")
def clear_ticked():
    store = _store()
    _owner(store)
    shopping.clear_picked(store.conn)
    return _back(done="cleared")


@shopping_pages.get(PREFIX + "/print")
def print_list():
    store = _store()
    owner = _owner(store)
    shown = [_shown(l) for l in shopping.lines(store)]
    style = dates.household_style(store.conn)
    return render_template("shopping.html", step="print", groups=_groups(shown), total=len(shown),
                           owner=display.table_title(owner), owner_name=owner.name,
                           printed=dates.show(daily.today(store.conn), style))


# ----- We're home: bring these in ---------------------------------------------------------------------------

def _home_page(store, shop="", typed_date=None, problems=None, status=200):
    owner = _owner(store)
    coming = shopping.coming_home(store)
    problems = problems or {}
    style = dates.household_style(store.conn)
    rows = []
    for c in coming:
        line = _shown(c.line)
        if c.problem:
            becomes = None
        elif c.item is not None:
            becomes = f"adds {line['amount_words'] or line['amount']} to {line['words']}"
        else:
            becomes = "waits on Review for you to choose its Stock item (it did not match one by name)"
        rows.append(dict(line, becomes=becomes, problem=problems.get(c.line.id) or c.problem))
    return render_template(
        "shopping.html", step="home", rows=rows, shop=shop, general=problems.get(0),
        typed_date=typed_date if typed_date is not None else dates.show(daily.today(store.conn), style),
        hint=dates.HINTS[style], owner=display.table_title(owner), owner_name=owner.name,
        blocked=any(r["problem"] for r in rows)), status


@shopping_pages.get(PREFIX + "/home")
def home():
    return _home_page(_store())


@shopping_pages.post(PREFIX + "/home")
def bring_in():
    store = _store()
    _owner(store)
    shop = " ".join(proposals.HIDDEN_CHARACTERS.sub(" ", request.form.get("shop", "")).split())
    typed_date = request.form.get("purchase_date", "").strip()
    day, error = _checked(store, shop, typed_date)
    safe_shop = "" if fraud_guard.in_any_text(shop) else shop
    if error:
        return _home_page(store, safe_shop, typed_date, {0: error}, 400)
    coming = shopping.coming_home(store)
    if not coming:
        return _home_page(store, safe_shop, typed_date,
                          {0: "Nothing is ticked. Tick what you picked up on the list first."}, 400)
    found, problems = shopping.entries(store, coming, day)
    if problems:
        return _home_page(store, safe_shop, typed_date, problems, 400)
    receipt = {"purchase_date": day, **({"shop_label": shop} if shop else {})}
    try:
        batch = shopping.send(store, found, receipt)
    except PlainError as refusal:
        return _home_page(store, safe_shop, typed_date, {0: str(refusal)}, 400)
    rows = sum(1 for e in found if e["kind"] == "record")
    lines = sum(1 for e in found if e["kind"] == "line")
    return redirect(url_for("review.review", done="list_sent", count=rows, lines=lines, _anchor=f"batch-{batch}"))
