"""Review, what accepting a Stock in will say (decision 0333), and changing a waiting suggestion's amounts, then keeping it waiting or accepting it (0405)."""
from __future__ import annotations

import hashlib
import json
from decimal import Decimal, InvalidOperation

from flask import current_app, redirect, render_template, request, url_for

from dashboard.core import daily, dates, db, proposals, proposals_change, receipts, records
from dashboard.core.units import unit_for
from dashboard.errors import PlainError, with_label
from dashboard.web import display
from dashboard.web.review import accept, describe, review_pages, _back, _store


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


NUMBERS = ("decimal", "integer", "measure")
CHANGED_MEANWHILE = "This suggestion was changed while you had it open. It is shown as it is now; make your change again."
NOT_A_NUMBER = "The amount must be a number above 0, with 6 decimal places at most."


class NotNow(Exception):
    """This suggestion's amounts cannot be changed now; the text is the code of Review's message about it."""


def amounts(store: records.Records, item: dict) -> list:
    """The columns of a waiting suggestion that hold an amount a person may change: every number it sent, such as how
    many arrived, a new item's starting amount or its Keep at least. Never a private detail, a link or a word."""
    info = store.registry.get(item["table_name"])
    if info is None or item.get("entry_kind") not in (None, "record", "change"):
        return []
    found = [info.table.columns[k] for k, v in item["values"].items() if k in info.table.columns and v not in (None, "")]
    return [c for c in found if c.type in NUMBERS and not c.sensitive]


def _field(info, column) -> str:
    """The form's name for an amount. A Stock in or out's own amount is `amount`, as it has been since 0333."""
    return "amount" if (info.table.adjusts or {}).get("amount") == column.name else f"n-{column.name}"


def _seen(item: dict) -> str:
    """A mark for the values this page showed, so a change made meanwhile is never replaced unseen (as 0404)."""
    return hashlib.sha256(item["values_json"].encode()).hexdigest()[:20]


def _waiting(conn, store, proposal_id: int) -> dict:
    """A waiting suggestion with an amount to change, or NotNow with Review's own code for why not."""
    item = proposals._row_dict(proposals._load(conn, proposal_id))
    if not amounts(store, item):
        raise NotNow("cannot")
    if item["entry_kind"] == "change" and proposals_change.state(conn, store.registry, item) != "ready":
        raise NotNow("change_stale")
    if receipts.held(conn, store.registry, item["batch_id"]):  # choose first whether it is the same receipt again (0105)
        raise NotNow("held")
    return item


def _said(conn, store, item: dict) -> tuple[str, str]:
    """(what is suggested, in words; the record or list it is for)."""
    info = store.registry[item["table_name"]]
    title = display.table_title(info)
    if item["entry_kind"] == "change":
        return "", f"{display.display_name(info, store.get(info.name, item['record_id']), store)} in {title}"
    rows = {p: proposals._row_dict(r) for p, r in proposals._batch_rows(conn, item["batch_id"]).items()}
    made = {p: r["record_id"] for p, r in rows.items() if r["status"] == "accepted"}
    parts = describe(store, item, made, {p: r for p, r in rows.items() if r["status"] == "pending"})["parts"]
    return " · ".join(f"{label}: {text}" if label else text for label, text in parts), title


def _page(conn, store, item, status=200, typed=None, day=None, problems=None, notice=None):
    info, typed, problems = store.registry[item["table_name"]], typed or {}, problems or {}
    main, stock = (info.table.adjusts or {}).get("amount"), _stock_in(store, item)
    fields = [{"name": _field(info, c), "label": "How many" if c.name == main else display.column_label(info, c),
               "unit": (stock[2] if stock and c.name == main else item["values"].get("unit") if c.name in ("quantity", "minimum")
                        else c.unit) or None,
               "value": typed.get(c.name, display._number_text(item["values"][c.name])), "problem": problems.get(c.name)}
              for c in amounts(store, item)]
    text, name = _said(conn, store, item)
    day_col = _day_column(info, item)
    shown = day if day is not None else item["values"].get(day_col) or daily.today(conn).isoformat() if day_col else None
    return render_template(
        "review_change.html", p=item, fields=fields, text=text, name=name, seen=_seen(item), notice=notice, problems=problems,
        day_text=dates.show(shown, dates.household_style(conn)) if shown and dates.is_stored(str(shown)) else shown,
        help_words=f"Accepting adds this to {display.display_name(receipts.owner_of(store.registry, info), stock[1], store)} "
                   "as your own Stock in. You can undo it straight after." if stock else None), status


def _day_column(info, item) -> str | None:
    """A Stock in or out's day is changed here too, as before (0333); other suggestions keep the day they came with."""
    return receipts.date_column(info) if info.table.adjusts and item["entry_kind"] == "record" else None


def _number(info, store, column, text: str):
    """The typed amount as the suggestion keeps it, or ValueError with the reason in words."""
    try:
        number = Decimal(text.replace(",", ""))
        if not number.is_finite() or number != number.quantize(Decimal("0.000001")):
            raise InvalidOperation
    except InvalidOperation:
        raise ValueError(NOT_A_NUMBER if column.name == (info.table.adjusts or {}).get("amount") else
                         "Type a number, with 6 decimal places at most.") from None
    if column.name == (info.table.adjusts or {}).get("amount") and number <= 0:
        raise ValueError(NOT_A_NUMBER)
    kept = int(number) if number == number.to_integral_value() else float(number)
    try:
        store.clean(info, {column.name: kept}, creating=False)
    except records.ValidationError as error:
        raise ValueError(with_label(display.column_label(info, column), error.problems[column.name])) from None
    return kept


@review_pages.get("/review/<int:proposal_id>/change")
def change_form(proposal_id):
    conn, store = current_app.config["CONNECT"](), _store()
    try:
        return _page(conn, store, _waiting(conn, store, proposal_id))
    except NotNow as error:
        return _back(done=str(error))
    except PlainError:
        return _back(done="stale")


@review_pages.post("/review/<int:proposal_id>/change")
def change_then_accept(proposal_id):
    """Save the typed amounts (and a Stock in or out's day) on the waiting suggestion. Then it is accepted, or with
    "Save and keep waiting" it stays on Review with the new amounts (decision 0405). A connection has no such route."""
    conn, store = current_app.config["CONNECT"](), _store()
    try:
        item = _waiting(conn, store, proposal_id)
    except NotNow as error:
        return _back(done=str(error))
    except PlainError:
        return _back(done="stale")
    if request.form.get("seen", _seen(item)) != _seen(item):
        return _page(conn, store, item, status=409, notice=CHANGED_MEANWHILE)
    info, values, typed, problems = store.registry[item["table_name"]], dict(item["values"]), {}, {}
    for column in amounts(store, item):
        typed[column.name] = request.form.get(_field(info, column), "").strip()[:40]
        try:
            values[column.name] = _number(info, store, column, typed[column.name])
        except ValueError as error:
            problems[column.name] = str(error)
    day_col, day = _day_column(info, item), None
    if day_col:
        day = request.form.get("day", "").strip()[:20]
        try:
            day = dates.parse(day, dates.household_style(conn))
        except ValueError:
            pass  # said below as not a real day
        if not dates.is_stored(day) or day > daily.today(conn).isoformat():
            problems["day"] = ("The day must be a real day, not after today. Something not here yet belongs in "
                               "On order.") if dates.is_stored(day) else "Type a real day, like the others on this page."
        values[day_col] = day
    if problems:
        return _page(conn, store, item, status=422, typed=typed, day=day, problems=problems)
    changed = {k: v for k, v in values.items() if v != item["values"].get(k)}
    if changed:
        with db.transaction(conn):
            saved = conn.execute("UPDATE main.core__proposals SET values_json = ?, reason = NULL WHERE id = ? AND "
                                 "status = 'pending' AND values_json = ?",
                                 (json.dumps(values), proposal_id, item["values_json"])).rowcount
            if saved:
                proposals._audit(conn, "edit", proposal_id, {"before": {k: item["values"].get(k) for k in changed},
                                                             "after": changed}, item["batch_id"])
        if not saved:  # decided or changed in the same moment
            return _back(done="stale")
    if request.form.get("then") == "wait":
        return redirect(url_for("review.review", done="amount_changed" if changed else "amount_same") + f"#row-{proposal_id}")
    return accept(proposal_id)


def first_sent(conn) -> dict[int, dict]:
    """What each waiting suggestion changed on Review was first sent with, {suggestion: {field: value}}, in one look."""
    found: dict[int, dict] = {}
    for row in conn.execute("SELECT a.record_id, a.after FROM core__proposals p JOIN core__audit a ON a.record_id = p.id "
                            "WHERE p.status = 'pending' AND a.table_name = 'core__proposals' AND a.action = 'edit' "
                            "ORDER BY a.id"):
        for name, value in (json.loads(row["after"]).get("before") or {}).items():
            found.setdefault(row["record_id"], {}).setdefault(name, value)
    return found


def edited_words(info, first: dict, formatter) -> str | None:
    """"Changed on Review while it waited. It was sent with Amount: 2.", or None for a row nobody changed."""
    said = [f"{display.column_label(info, info.table.columns[n])}: {formatter.text(info, info.table.columns[n], v) or 'nothing'}"
            for n, v in first.items() if n in info.table.columns and not info.table.columns[n].sensitive]
    return f"Changed on Review while it waited. It was sent with {', '.join(said)}." if said else None
