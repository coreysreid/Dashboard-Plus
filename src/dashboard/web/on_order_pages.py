"""On order (decision 0324): the item's On order card and list column, Received (one press or a small form) and its Undo."""
from __future__ import annotations

from datetime import date

from flask import abort, current_app, redirect, render_template, request, url_for

from dashboard.core import actions, dates, on_order, on_order_forecast, receipt_prices, records
from dashboard.core.schema import table_name
from dashboard.errors import with_label
from dashboard.web import display
from dashboard.web.pages import _info, _render_form, _store, pages

COLUMN = "On order"


def _today() -> date:
    return current_app.config["TODAY"]()


def _amount_now(info, record: dict) -> str:
    """"4 tins": the item's amount on hand, from its batches, in its unit."""
    rule = info.table.level or {}
    amount = record.get(rule.get("amount", "quantity")) or 0
    return on_order.amount_words(amount, record.get(rule.get("unit", "unit")))


def words_for(orders_info, info, record: dict, orders: list[dict], style: str, today: date) -> str:
    """"On hand: 4 tins. On order: 6 tins expected 12 Mar." in words; several orders are listed soonest first."""
    rule = on_order.rule_of(orders_info)
    said = "; ".join(on_order.order_words(o, rule, style, today) for o in orders)
    return f"On hand: {_amount_now(info, record)}. " + (f"On order: {said}." if orders else "Nothing on order.")


def item_panel(store, info, record: dict) -> dict | None:
    """The item's On order card: the sentence, and a table of the orders still on order with Received and Cancel.
    None when no list holds orders for this kind of record. The cost is never on it."""
    found = on_order.order_tables(store.registry, info)
    if not found or record.get("deleted_at"):
        return None
    orders_info = found[0]
    rule = on_order.rule_of(orders_info)
    today, style = _today(), dates.household_style(store.conn)
    orders = on_order.open_orders(store, orders_info, record["id"])
    columns = orders_info.table.columns
    rows = []
    for order in orders:
        rows.append({
            "id": order["id"], "href": f"/t/{orders_info.name}/{order['id']}",
            "amount": on_order.amount_words(order[rule["amount"]], order.get(rule["unit"])),
            "expected": on_order.short_day(order[rule["expected"]], style, today) if order.get(rule["expected"])
            else "Not given",
            "late": (lambda d: f"{d} day{'s' if d != 1 else ''} late" if d else "")(
                on_order.days_late(order, rule, today)),
            "supplier": order.get("supplier") or "" if "supplier" in columns else "",
            "notes": order.get("notes") or "" if "notes" in columns else "",
            "receive": _press(store, orders_info, order),
            "change": f"/t/{orders_info.name}/{order['id']}/received",
            "cancel": next((f"/t/{orders_info.name}/{order['id']}/do/{a['key']}" for a in orders_info.table.actions
                            if not a.get("adds") and a["set"].get(rule["status"]) == "cancelled"
                            and all(order.get(k) == v for k, v in a["show_when"].items())), None)})
    return {"title": display.table_title(orders_info), "words": words_for(orders_info, info, record, orders, style,
                                                                           today),
            "forecast": on_order_forecast.line(store, info, record, orders_info, today),  # decision 0344
            "rows": rows, "add": f"/t/{orders_info.name}/new?{rule['item']}={record['id']}",
            "add_words": display.labels_for(orders_info).get("add_button") or display.add_words(orders_info),
            "list": f"/t/{orders_info.name}",
            "intro": "Not counted as on hand until it arrives. Press Received when it does: that saves a Stock in "
                     "dated that day."}


def _press(store, orders_info, order: dict) -> dict:
    """What the one-press Received form sends: a one-use number and the order's revision."""
    return {"href": f"/t/{orders_info.name}/{order['id']}/received", "operation": actions.new_operation(),
            "revision": actions.revision(store, orders_info, order["id"])}


def tools(store, info, record: dict) -> dict | None:
    """Received on an order's own page, while it is on order: one press, or Change amount or day first."""
    rule = on_order.rule_of(info)
    if not rule or not record or record.get("deleted_at") or record.get(rule["status"]) != "ordered":
        return None
    forecast = None
    try:
        item_info = store.registry[table_name(info.module.name, rule["target"])]
        forecast = on_order_forecast.line(store, item_info, store.get(item_info.name, record[rule["item"]]), info,
                                          _today())
    except records.RecordNotFound:
        pass
    return dict(_press(store, info, record), change=f"/t/{info.name}/{record['id']}/received", forecast=forecast)


def grid_cells(store, info, ids: list[int]) -> dict[int, str] | None:
    """The Stock list's On order column: each row's orders still on order, "6 tins", or "6 tins (1 late)"; None when
    no list holds orders for this kind of record."""
    found = on_order.order_tables(store.registry, info)
    if not found or not ids:
        return None if not found else {}
    orders_info, today = found[0], _today()
    rule = on_order.rule_of(orders_info)
    rows = store.conn.execute(
        f"SELECT * FROM {orders_info.name} WHERE deleted_at IS NULL AND {rule['status']} = 'ordered' AND "
        f"{rule['item']} IN ({', '.join('?' * len(ids))}) ORDER BY {rule['expected']} IS NULL, {rule['expected']}, id",
        ids).fetchall()
    totals: dict[int, dict] = {}
    late: dict[int, int] = {}
    for row in map(dict, rows):
        per = totals.setdefault(row[rule["item"]], {})
        unit = row.get(rule["unit"]) or ""
        per[unit] = per.get(unit, 0) + float(row[rule["amount"]] or 0)
        late[row[rule["item"]]] = late.get(row[rule["item"]], 0) + bool(on_order.days_late(row, rule, today))
    cells = {}
    for item, per in totals.items():
        text = ", ".join(on_order.amount_words(round(amount, 6), unit) for unit, amount in per.items())
        if late.get(item):
            text += f" ({late[item]} late)"
        cells[item] = text
    return cells


def received_notice(store, info, record_id: int, op: str | None) -> dict | None:
    """After Received: what was saved, and Undo while nothing about the order or its Stock in changed since."""
    result = on_order.operation(store, info, record_id, op) if op and on_order.rule_of(info) else None
    if result is None:
        return None
    style = dates.household_style(store.conn)
    if result["undone"]:
        return {"words": "Undone. The Stock in was removed, and this is on order again.", "undo": None}
    words = (f"Received. A Stock in of {on_order.amount_words(result['amount'], result['unit'])} dated "
             f"{dates.show(result['day'], style)} was saved, so it now counts as on hand.")
    return {"words": words, "undo": {"label": "Undo Received", "href": f"/t/{info.name}/{record_id}/received/undo/{op}"}
            if result["can_undo"] else None}


def _setup(table: str, record_id: int):
    info, store = _info(table), _store()
    if not on_order.rule_of(info):
        abort(404)
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    return info, store, record


def _render(info, store, record, values: dict, errors: dict | None = None, status: int = 200, **keep):
    rule = on_order.rule_of(info)
    style = dates.household_style(store.conn)
    into = on_order.into_of(store.registry, info)
    unit = record.get(rule["unit"])
    return render_template(
        "on_order_received.html", info=info, record=record, title=display.table_title(info),
        record_name=display.display_name(info, record, store), errors=errors or {}, values=values,
        hint=dates.HINTS[style], unit=unit, price_offer=receipt_prices.offer(store.conn, into, {}), into_title=display.table_title(into),
        ordered=on_order.order_words(record, rule, style, _today()) if record.get(rule["status"]) == "ordered" else None,
        record_href=f"/t/{info.name}/{record['id']}", **keep), status


@pages.get("/t/<table>/<int:record_id>/received")
def received_form(table, record_id):
    """Received with a change: the amount that came (the order's own filled in) and the day it came (today)."""
    info, store, record = _setup(table, record_id)
    rule = on_order.rule_of(info)
    style = dates.household_style(store.conn)
    values = {"amount": on_order.number_text(record[rule["amount"]]), "day": dates.show(_today().isoformat(), style),
              "expires": "", "price": "", "price_basis": "", "currency": "", "has_day": False, "has_expires": False,
              "has_price": False}
    return _render(info, store, record, values, operation=actions.new_operation(),
                   revision=actions.revision(store, info, record_id))


@pages.post("/t/<table>/<int:record_id>/received")
def save_received(table, record_id):
    """Save Received once: from the one press (no amount or day: the order's amount, today) or the small form."""
    info, store, record = _setup(table, record_id)
    style = dates.household_style(store.conn)
    seen, op = request.form.get("revision", ""), request.form.get("operation", "")
    keep = {"operation": op, "revision": int(seen) if seen.isdecimal() and seen.isascii() else -1}
    amount = request.form.get("amount")
    # Only how much came is needed (decision 0380). The day, the use-by date and the price are used only when their
    # tick box was ticked; what is not ticked stays blank (the day is today) to be filled in later.
    ticks = {k: bool(request.form.get(f"has_{k}")) for k in ("day", "expires", "price")}
    typed_day = (request.form.get("day") or "").strip() if ticks["day"] else ""
    typed_use = (request.form.get("expires") or "").strip() if ticks["expires"] else ""
    price = receipt_prices.typed(request.form) if ticks["price"] else {}  # private like a Stock in's (0128, 0343)
    values = {"amount": amount or "", "day": (request.form.get("day") or "").strip(),
              "expires": (request.form.get("expires") or "").strip(),
              **{k: request.form.get(k) or "" for k in receipt_prices.FIELDS},
              **{f"has_{k}": v for k, v in ticks.items()}}
    blank = {"day": "Type the day it came, or untick it.", "expires": "Type the use-by date, or untick it.",
             "price": "Type what you paid, or untick it."}
    left = {"day": ticks["day"] and not typed_day, "expires": ticks["expires"] and not typed_use,
            "price": ticks["price"] and not price}
    if any(left.values()):
        return _render(info, store, record, values, {k: blank[k] for k, v in left.items() if v}, 422, **keep)
    try:
        day = dates.parse(typed_day, style) if typed_day else None
    except ValueError as error:
        return _render(info, store, record, values, {"day": str(error)}, 422, **keep)
    try:
        use_by = dates.parse(typed_use, style) if typed_use else None
    except ValueError as error:
        return _render(info, store, record, values, {"expires": str(error)}, 422, **keep)
    try:
        on_order.receive(store, table, record_id, keep["revision"], op, amount=amount, day=day, today=_today(),
                         expires=use_by, price=price)
    except records.RecordNotFound:
        abort(404)
    except records.ActionNotAvailable as error:
        fresh = store.get(table, record_id)
        return _render(info, store, fresh, values, {"_form": str(error)}, 409, operation=actions.new_operation(),
                       revision=actions.revision(store, info, record_id))
    except records.ValidationError as error:
        return _render(info, store, record, values, _form_problems(info, store, error.problems), 422, **keep)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, received=op))


def _form_problems(info, store, problems: dict) -> dict:
    """The Stock in's own problems under the form's own field names (a price on its own line says what it is)."""
    into = on_order.into_of(store.registry, info)
    labels = {"price": "What you paid", "price_basis": "That price is", "currency": "Currency"}
    named = {c: with_label(labels.get(c, ""), m) for c, m in problems.items()}
    return {("amount" if c == into.table.adjusts["amount"] else c): m for c, m in named.items()}


@pages.post("/t/<table>/<int:record_id>/received/undo/<op>")
def undo_received(table, record_id, op):
    """Undo one Received, or say plainly why it can't be undone now (nothing is changed then)."""
    info, store = _info(table), _store()
    if not on_order.rule_of(info):
        abort(404)
    try:
        on_order.undo(store, table, record_id, op)
    except records.RecordNotFound:
        abort(404)
    except records.ActionNotAvailable as error:
        record = store.get(table, record_id, include_deleted=True)
        return _render_form(info, store, record, {"_form": str(error)}, False, record=record, status=409)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, received=op))
