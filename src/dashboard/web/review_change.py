"""Review, a suggested Stock in: what accepting will say, and Change then accept (decision 0333)."""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

from flask import current_app, redirect, render_template, request, url_for

from dashboard.core import daily, dates, proposals, receipts, records
from dashboard.core.units import unit_for
from dashboard.errors import PlainError
from dashboard.web import display
from dashboard.web.review import accept, review_pages, _store


def _stock_in(store: records.Records, item: dict):
    """(movement table, owner record, unit) for a waiting Stock in to an item already there, else None."""
    info = store.registry.get(item["table_name"])
    rule = info.table.adjusts if info is not None else None
    if not rule or not rule.get("belongs_to") or item.get("entry_kind") not in (None, "record"):
        return None
    values = item["values"]
    direction = values.get(rule["direction"]) or info.table.columns[rule["direction"]].default
    owner_id = values.get(rule["belongs_to"])
    if direction not in rule["adds"] or not isinstance(owner_id, int) or isinstance(owner_id, bool):
        return None
    owner_info = receipts.owner_of(store.registry, info)
    if owner_info is None or "quantity" not in owner_info.table.columns:
        return None
    try:
        owner = store.get(owner_info.name, owner_id)
        Decimal(str(values[rule["amount"]]))
    except (PlainError, LookupError, InvalidOperation, ValueError, TypeError, KeyError):
        return None
    return info, owner, (owner.get("unit") if "unit" in owner_info.table.columns else None)


def will_say(store: records.Records, item: dict) -> str | None:
    """"If you accept, it will say 6 tins": the item's amount after this Stock in, in the item's own unit."""
    found = _stock_in(store, item)
    if found is None:
        return None
    info, owner, unit = found
    after = Decimal(str(owner["quantity"] or 0)) + Decimal(str(item["values"][info.table.adjusts["amount"]]))
    text = f"{after:f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return f"If you accept, it will say {text} {unit_for(after, unit)}" if unit else f"If you accept, it will say {text}"


def _waiting(conn, proposal_id: int) -> dict:
    return proposals._row_dict(proposals._load(conn, proposal_id))


def _page(conn, store, item, status=200, **extra):
    info, owner, unit = _stock_in(store, item)
    rule = info.table.adjusts
    day_col = receipts.date_column(info)
    values = item["values"]
    return render_template(
        "review_change.html", p=item, unit=unit, text=describe_line(store, item),
        name=display.display_name(receipts.owner_of(store.registry, info), owner, store),
        amount=extra.pop("amount", display._number_text(values[rule["amount"]])),
        day_text=_shown(conn, extra.pop("day", values.get(day_col) or daily.today(conn).isoformat())), **extra), status


def _shown(conn, day: str) -> str:
    return dates.show(day, dates.household_style(conn)) if dates.is_stored(str(day)) else str(day)


def describe_line(store, item) -> str:
    from dashboard.web.review import movement_words
    info = store.registry[item["table_name"]]
    return movement_words(store, info, item["values"])[0] or ""


@review_pages.get("/review/<int:proposal_id>/change")
def change_form(proposal_id):
    conn, store = current_app.config["CONNECT"](), _store()
    try:
        item = _waiting(conn, proposal_id)
    except PlainError:
        return redirect(url_for("review.review", done="stale"))
    if _stock_in(store, item) is None:
        return redirect(url_for("review.review", done="cannot"))
    return _page(conn, store, item)


@review_pages.post("/review/<int:proposal_id>/change")
def change_then_accept(proposal_id):
    """Save the typed amount and day on the suggestion, then accept it as the person's own Stock in."""
    conn, store = current_app.config["CONNECT"](), _store()
    try:
        item = _waiting(conn, proposal_id)
    except PlainError:
        return redirect(url_for("review.review", done="stale"))
    found = _stock_in(store, item)
    if found is None:
        return redirect(url_for("review.review", done="cannot"))
    info = found[0]
    rule, day_col = info.table.adjusts, receipts.date_column(info)
    amount, day = request.form.get("amount", "").strip()[:40], request.form.get("day", "").strip()[:20]
    try:
        day = dates.parse(day, dates.household_style(conn))
    except ValueError:
        pass  # said below as not a real day
    problems = {}
    try:
        number = Decimal(amount.replace(",", ""))
        if not number.is_finite() or number <= 0 or number != number.quantize(Decimal("0.000001")):
            raise InvalidOperation
    except InvalidOperation:
        problems["amount"] = "The amount must be a number above 0, with 6 decimal places at most."
    if day_col and (not dates.is_stored(day) or day > daily.today(conn).isoformat()):
        problems["day"] = ("The day must be a real day, not after today. Something not here yet belongs in "
                           "On order.") if dates.is_stored(day) else "Type a real day, like the others on this page."
    if problems:
        return _page(conn, store, item, status=422, amount=amount, day=day, problems=problems)
    values = dict(item["values"], **{rule["amount"]: format(number.normalize(), "f")})
    if day_col:
        values[day_col] = day
    with conn:
        conn.execute("UPDATE main.core__proposals SET values_json = ? WHERE id = ? AND status = 'pending'",
                     (json.dumps(values), proposal_id))
        proposals._audit(conn, "edit", proposal_id, {"amount": values[rule["amount"]], "day": day},
                         item["batch_id"])
    return accept(proposal_id)
