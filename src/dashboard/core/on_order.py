"""On order (decision 0324): stock ordered and not yet arrived, kept apart from on hand until Received makes its Stock in.

A table's `on_order` declaration names its item, amount, unit, expected date and status (ordered, received or
cancelled), and the Stock in its Received makes. An order never changes the item's amount. Received, one press with
an optional change of amount and day, saves an ordinary Stock in through the same create path as any other (so
batches, totals and history stay right) and marks the order received, linked to it, as one named operation with a
one-use number; Undo takes both back while nothing about either changed since. Cancel is the order's own one-step
button with its own Undo. A late order says how many days late, and nothing else: never missed, never a reason.
A bought Stock in dated after today is refused with a pointer to On order.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from dashboard.core import actions, dates, db, units
from dashboard.core.records import (OPERATION, ActionNotAvailable, ActionStale, RecordNotFound, Records,
                                    TableInfo, ValidationError)
from dashboard.core.schema import table_name

RECEIVED, RECEIVED_UNDO = "on_order_received", "on_order_received_undo"  # history kinds of Received and its Undo
FUTURE_WORDS = "Is this on order? Add it as On order instead."
STARTS = ("starts as ordered. Press Received on the order when it arrives, so its Stock in is saved with it.")
ONLY_RECEIVED = ("changes to received only with Received on the order, so its Stock in is saved with it.")
STALE = "This order changed while the page was open. Check it and try again. Nothing was saved."
UNDO_REFUSED = ("This order or its Stock in has changed since, so Undo would no longer put things back exactly. "
                "Nothing was undone.")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def rule_of(info: TableInfo) -> dict:
    """The table's checked `on_order` declaration, or {}."""
    return info.table.on_order or {}


def order_tables(registry: dict, info: TableInfo) -> list[TableInfo]:
    """The order lists whose orders are for records of `info` (Stock items)."""
    return [o for o in registry.values() if o.table.on_order and o.module.name == info.module.name
            and table_name(o.module.name, o.table.on_order["target"]) == info.name]


def into_of(registry: dict, info: TableInfo) -> TableInfo:
    """The table of Stock in and out an order's Received adds to."""
    return registry[table_name(info.module.name, rule_of(info)["into"])]


def open_orders(store: Records, info: TableInfo, item_id: int) -> list[dict]:
    """The item's orders still on order, soonest expected first, those with no expected date last."""
    rule = rule_of(info)
    rows = store.conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {rule['item']} = ? AND {rule['status']} = 'ordered' "
        f"ORDER BY {rule['expected']} IS NULL, {rule['expected']}, id", (item_id,)).fetchall()
    return [dict(r) for r in rows]


def days_late(order: dict, rule: dict, today: date) -> int:
    """How many whole days after its expected date an order still on order is (0 when not late or no date)."""
    expected = order.get(rule["expected"])
    if not expected or order.get(rule["status"]) != "ordered":
        return 0
    try:
        return max(0, (today - date.fromisoformat(str(expected)[:10])).days)
    except ValueError:
        return 0


def short_day(value, style: str, today: date) -> str:
    """A day as "12 Mar" (or "Mar 12" month first), with its year when it is not this year: "12 Mar 2027"."""
    try:
        day = date.fromisoformat(str(value)[:10])
    except ValueError:
        return str(value)
    month = SHORT_MONTHS[day.month - 1]
    words = f"{month} {day.day}" if style == dates.MONTH_FIRST else f"{day.day} {month}"
    return words if day.year == today.year else f"{words} {day.year}"


def number_text(value) -> str:
    """2, 1.5 or 0.25: an amount without trailing zeros."""
    number = Decimal(str(value)).normalize()
    return f"{number:f}"


def amount_words(value, unit: str | None) -> str:
    """"6 tins", "1 tin", or "6" with no unit."""
    return f"{number_text(value)} {units.unit_for(value, unit or '')}".strip()


def when_words(order: dict, rule: dict, style: str, today: date) -> str:
    """"expected 12 Mar", "expected 12 Mar, 9 days late" or "no expected date yet": how late, never why."""
    expected = order.get(rule["expected"])
    if not expected:
        return "no expected date yet"
    late = days_late(order, rule, today)
    words = f"expected {short_day(expected, style, today)}"
    if late:
        words += f", {late} day{'s' if late != 1 else ''} late"
    return words


def order_words(order: dict, rule: dict, style: str, today: date) -> str:
    """"6 tins expected 12 Mar, 9 days late": one order still on order, in the unit it was ordered in."""
    return f"{amount_words(order[rule['amount']], order.get(rule['unit']))} {when_words(order, rule, style, today)}"


def unit_problem(store: Records, info: TableInfo, order: dict) -> str | None:
    """Why Received can't save this order as it is: it was ordered in another unit than its item is counted in now
    (decision 0163 keeps saved amounts in their own unit, so it is never converted here)."""
    units_now = store._owner_unit(info, order)
    if units_now is None or store._same_unit(*units_now):
        return None
    rule = rule_of(info)
    item = store.conn.execute(f"SELECT * FROM {store.registry[table_name(info.module.name, rule['target'])].name} "
                              f"WHERE id = ?", (order[rule["item"]],)).fetchone()
    name = item["name"] if item is not None and "name" in item.keys() else "the item"
    return (f"This order is in {units_now[0] or 'no unit'}, but {name} is now counted in {units_now[1] or 'no unit'}. "
            f"Nothing was saved. Cancel this order and add it again in {units_now[1] or 'the new unit'}.")


def _amount(value, label: str):
    text = str(value if value is not None else "").strip().replace(",", "")
    try:
        number = Decimal(text)
    except InvalidOperation:
        raise ValidationError({"amount": f"{label} must be a number, like 2 or 0.5."}) from None
    if not number.is_finite() or number <= 0:
        raise ValidationError({"amount": f"{label} must be more than 0."})
    return number


def _find(store: Records, op: str, kind: str = RECEIVED, info: TableInfo | None = None, record_id: int | None = None):
    sql = "SELECT id, table_name, record_id, after FROM core__audit WHERE action = ? " \
          "AND json_extract(after, '$.operation') = ?"
    params: list = [kind, op]
    if info is not None:
        sql += " AND table_name = ? AND record_id = ?"
        params += [info.name, record_id]
    return store.conn.execute(sql + " ORDER BY id LIMIT 1", params).fetchone()


def receive(store: Records, name: str, record_id: int, seen_revision: int, op: str, amount=None,
            day: str | None = None, actor: str = "person", today: date | None = None, expires: str | None = None,
            price: dict | None = None, inside=None) -> dict:
    """Received: save a Stock in of `amount` (the order's own amount when not given) dated `day` (today when not
    given) and mark the order received, linked to it, as one named operation. Sent again with the same `op`, the
    first result comes back with repeated=True. Refused, saving nothing, if the order changed since `seen_revision`,
    is no longer on order, was ordered in another unit than its item has now, or the day is after today.
    `expires` (a stored use-by date) and `price` ({price, price_basis, currency} as typed, a private Stock in price,
    decision 0128) are optional and go onto the Stock in only when given (decision 0343). `inside(added_id)`, if
    given, runs in the same transaction once the Stock in is saved (Review's "mark it Received instead", 0345)."""
    store._check_actor(actor)
    info = store.info(name)
    rule = rule_of(info)
    if not rule:
        raise RecordNotFound("This list has no orders.")
    if not isinstance(op, str) or not OPERATION.match(op):
        raise ActionNotAvailable("This button is out of date. Open the order's page again.")
    today = today or date.today()
    with db.transaction(store.conn):
        earlier = _find(store, op)
        if earlier is not None:
            result = json.loads(earlier["after"])
            if (earlier["table_name"], earlier["record_id"]) != (info.name, record_id):
                raise ActionNotAvailable("That button was already used for something else. Nothing was changed.")
            return dict(result, repeated=True)
        current = store._row(info, record_id)
        if actions.revision(store, info, record_id) != seen_revision:
            raise ActionStale(STALE)
        status = current.get(rule["status"])
        if status == "received":
            raise ActionNotAvailable("This order is already marked received. Nothing was changed.")
        if status != "ordered":
            raise ActionNotAvailable("This order was cancelled, so it can't be received. Undo the cancel first, or "
                                     "add a Stock in. Nothing was changed.")
        problem = unit_problem(store, info, current)
        if problem:
            raise ValidationError({"_form": problem})
        into = into_of(store.registry, info)
        adjusts = into.table.adjusts
        label = store._label(into, adjusts["amount"])
        number = _amount(current[rule["amount"]] if amount in (None, "") else amount, label)
        when = day or today.isoformat()
        try:
            when = date.fromisoformat(str(when)[:10]).isoformat()
        except ValueError:
            raise ValidationError({"day": dates.problem(dates.household_style(store.conn))}) from None
        if when > today.isoformat():
            raise ValidationError({"day": "The day it came can't be after today."})
        values = {adjusts["belongs_to"]: current[rule["item"]], adjusts["direction"]: rule["reason"],
                  adjusts["amount"]: str(number), adjusts["dated_by"]: when}
        if expires:
            column = adjusts["new_batch"]["expires"]
            try:
                values[column] = date.fromisoformat(str(expires)[:10]).isoformat()
            except ValueError:
                raise ValidationError({column: dates.problem(dates.household_style(store.conn))}) from None
        values.update({k: v for k, v in (price or {}).items() if v not in (None, "")})
        added = store._create(into, values, actor)
        if inside is not None:
            inside(added)
        sets = {rule["status"]: "received", rule["received_on"]: when, rule["stock_in"]: added}
        before = {k: current.get(k) for k in sets}
        store.receiving = True
        try:
            store._update(info, record_id, sets, actor)
        finally:
            store.receiving = False
        saved = store._row(info, record_id)
        unit = current.get(rule["unit"])
        style = dates.household_style(store.conn)
        words = (f"marked received: added a Stock in of {amount_words(number, unit)} dated "
                 f"{dates.show(when, style)}")  # never the price (decision 0128)
        result = {"key": "received", "operation": op, "added_table": into.name, "added": added,
                  "added_revision": actions.revision(store, into, added), "before": before, "expires": values.get(
                      adjusts["new_batch"]["expires"]) if expires else None,
                  "after": {k: saved.get(k) for k in sets}, "amount": str(number), "unit": unit, "day": when,
                  "words": words}
        store._audit(actor, RECEIVED, info, record_id, before, result)
        return dict(result, repeated=False)


def _undo_check(store: Records, info: TableInfo, record_id: int, op: str) -> tuple[dict, TableInfo]:
    row = _find(store, op, info=info, record_id=record_id) if isinstance(op, str) and OPERATION.match(op) else None
    if row is None:
        raise RecordNotFound("That Received was not found.")
    if _find(store, op, RECEIVED_UNDO, info, record_id) is not None:
        raise ActionNotAvailable("That was already undone. Nothing was changed.")
    result = json.loads(row["after"])
    other = store.registry.get(result["added_table"])
    if other is None or actions.revision(store, info, record_id) != row["id"]:
        raise ActionStale(UNDO_REFUSED)
    added = store.conn.execute(f"SELECT deleted_at FROM {other.name} WHERE id = ?", (result["added"],)).fetchone()
    if added is None or added["deleted_at"] or actions.revision(store, other, result["added"]) != \
            result["added_revision"]:
        raise ActionStale(UNDO_REFUSED)
    try:
        store._row(info, record_id)
    except RecordNotFound:
        raise ActionStale(UNDO_REFUSED) from None
    return result, other


def operation(store: Records, info: TableInfo, record_id: int, op: str | None) -> dict | None:
    """What one Received saved, whether it was undone, and whether Undo would still work."""
    if not isinstance(op, str) or not OPERATION.match(op):
        return None
    row = _find(store, op, info=info, record_id=record_id)
    if row is None:
        return None
    result = json.loads(row["after"])
    result["undone"] = _find(store, op, RECEIVED_UNDO, info, record_id) is not None
    try:
        _undo_check(store, info, record_id, op)
        result["can_undo"] = True
    except (RecordNotFound, ActionNotAvailable):
        result["can_undo"] = False
    return result


def undo(store: Records, name: str, record_id: int, op: str, actor: str = "person") -> dict:
    """Undo one Received, in one transaction: the order is on order again, and its Stock in is deleted (kept in
    history, as every delete is), which takes the amount back off its batch. Refused, changing nothing, if either
    changed since, or a later Stock out needs what it added."""
    store._check_actor(actor)
    info = store.info(name)
    with db.transaction(store.conn):
        result, other = _undo_check(store, info, record_id, op)
        store.receiving = True
        try:
            store._update(info, record_id, dict(result["before"]), actor)
        finally:
            store.receiving = False
        try:
            store._delete(other, result["added"], actor, set(), f"{other.name}:{result['added']}")
        except ValidationError as error:
            raise ActionStale("Nothing was undone: " + " ".join(error.problems.values())) from None
        style = dates.household_style(store.conn)
        store._audit(actor, RECEIVED_UNDO, info, record_id, result["after"],
                     {"operation": op, "added_table": other.name, "added": result["added"],
                      "words": f"undid Received: removed the Stock in of {amount_words(result['amount'], result['unit'])}"
                               f" dated {dates.show(result['day'], style)}"})
    return result


# ----- checks the ordinary save path makes (called from records) ---------------------------------------------------

def check_order(store: Records, info: TableInfo, cleaned: dict, current: dict | None) -> None:
    """An order starts as ordered, with more than 0, and becomes received only through Received (decision 0324)."""
    rule = rule_of(info)
    if not rule:
        return
    problems = {}
    whole = dict(current or {}, **cleaned)
    amount = whole.get(rule["amount"])
    if amount is not None and Decimal(str(amount)) <= 0:
        problems[rule["amount"]] = "must be more than 0."
    if not store.receiving:
        status, kept = rule["status"], (rule["received_on"], rule["stock_in"])
        if current is None:
            if cleaned.get(status) not in (None, "ordered") or any(cleaned.get(k) not in (None, "") for k in kept):
                problems[status] = STARTS
        else:
            changed = {k for k, v in cleaned.items() if current.get(k) != v}
            if any(k in changed for k in kept) or \
                    (status in changed and "received" in (current.get(status), cleaned.get(status))):
                problems[status] = ONLY_RECEIVED
    if problems:
        raise ValidationError(problems)


def check_future_stock_in(store: Records, info: TableInfo, cleaned: dict, current: dict | None) -> None:
    """A bought Stock in dated after today is refused with a pointer to On order (decision 0324). Only a new one, or
    one whose day or reason changes, is checked, so an older entry's notes can always be changed. A helper's
    suggestion or an imported row still reaches Review, where its date gets a gentle check (decision 0143); it is
    refused when a person accepts it."""
    rule = info.table.adjusts
    if not rule or not rule.get("dated_by") or store.dry_run:
        return
    reasons = {o.table.on_order["reason"] for o in store.registry.values() if o.table.on_order
               and o.module.name == info.module.name and o.table.on_order["into"] == info.table.name}
    if not reasons:
        return
    whole = dict(current or {}, **cleaned)
    day, reason = whole.get(rule["dated_by"]), whole.get(rule["direction"])
    if current is not None and all(current.get(k) == whole.get(k) for k in (rule["dated_by"], rule["direction"])):
        return
    from dashboard.core import daily
    ahead = daily.today(store.conn) - datetime.now().date()  # home's own date, if this computer is in an earlier zone
    today = date.today() + max(ahead, timedelta(0))
    if reason in reasons and day and str(day)[:10] > today.isoformat():
        raise ValidationError({rule["dated_by"]: FUTURE_WORDS})


def order_href(store: Records, info: TableInfo, values: dict) -> str | None:
    """Where "Add it as On order" goes from a refused Stock in: the order form, with its item, amount and date."""
    rule = info.table.adjusts
    found = next((o for o in store.registry.values() if o.table.on_order and o.module.name == info.module.name
                  and o.table.on_order["into"] == info.table.name), None)
    if found is None or not rule:
        return None
    order = found.table.on_order
    parts = []
    item = str(values.get(rule["belongs_to"]) or "")
    if item.isdecimal() and item.isascii():
        parts.append(f"{order['item']}={item}")
    amount = str(values.get(rule["amount"]) or "").strip()
    try:
        if amount and Decimal(amount) > 0:
            parts.append(f"{order['amount']}={number_text(amount)}")
    except InvalidOperation:
        pass
    day = str(values.get(rule["dated_by"]) or "")
    if dates.is_stored(day[:10]):
        parts.append(f"{order['expected']}={day[:10]}")
    return f"/t/{found.name}/new" + (f"?{'&'.join(parts)}" if parts else "")


# ----- a receipt for goods still on order (decision 0345) ----------------------------------------------------------

THIS_LOOKS = "This looks like the order from {when}: {order}."


def items_on_order(store: Records) -> dict[str, set[int]]:
    """For each table of Stock in, the items that have an order still on order: one read per order list, so Review
    asks about a receipt row only when its item is in here (decision 0345)."""
    found: dict[str, set[int]] = {}
    for orders in store.registry.values():
        rule = orders.table.on_order
        if not rule:
            continue
        rows = store.conn.execute(f"SELECT DISTINCT {rule['item']} FROM {orders.name} WHERE deleted_at IS NULL AND "
                                  f"{rule['status']} = 'ordered'").fetchall()
        found.setdefault(table_name(orders.module.name, rule["into"]), set()).update(r[0] for r in rows)
    return found


def receipt_match(store: Records, info: TableInfo, values: dict, ordered: dict | None = None) -> dict | None:
    """The order still on order that a suggested bought Stock in (a receipt row) looks like, or None.

    Only a suggestion for an item already in Stock counts, bought, with an order for that item still on order in the
    same unit the item is counted in now. With several, the one for the same amount comes first, else the soonest
    expected. Read only: nothing is chosen or saved, the person decides on Review (no automatic choice)."""
    rule = info.table.adjusts
    found = next((o for o in store.registry.values() if o.table.on_order and o.module.name == info.module.name
                  and o.table.on_order["into"] == info.table.name), None)
    if not rule or found is None:
        return None
    order_rule = found.table.on_order
    reason = values.get(rule["direction"]) or info.table.columns[rule["direction"]].default
    item = str(values.get(rule["belongs_to"]) or "")
    if reason != order_rule["reason"] or not (item.isdecimal() and item.isascii()):
        return None
    if ordered is not None and int(item) not in ordered.get(info.name, ()):
        return None
    try:
        amount = Decimal(str(values.get(rule["amount"])).replace(",", ""))
    except InvalidOperation:
        return None
    orders = [o for o in open_orders(store, found, int(item)) if unit_problem(store, found, o) is None]
    if not orders:
        return None
    order = next((o for o in orders if Decimal(str(o[order_rule["amount"]])) == amount), orders[0])
    style = dates.household_style(store.conn)
    when = dates.show(dates.saved_day(order["created_at"]), style)
    revision = actions.revision(store, found, order["id"])
    return {"order": order["id"], "table": found.name, "token": f"order-{order['id']}-{revision}",
            "words": THIS_LOOKS.format(when=when, order=order_words(order, order_rule, style, date.today())),
            "amount": str(amount)}


def receive_for_suggestion(conn, registry: dict, proposal_id: int, order_id: int, token: str) -> dict:
    """"Mark it Received instead": the order is marked received with a Stock in of the receipt row's amount and day,
    and the row is accepted as that Stock in, all in one transaction, so the goods are counted once. Refused, with
    nothing changed, if the row or the order changed since the page was read (the token names the order and its
    revision) or the row was decided already."""
    from dashboard.core import proposals, receipts
    from dashboard.errors import PlainError
    row = proposals._load(conn, proposal_id)
    info = registry.get(row["table_name"])
    store = Records(conn, registry)
    values = json.loads(row["values_json"])
    match = receipt_match(store, info, values) if info is not None else None
    if match is None or match["order"] != int(order_id) or match["token"] != token:
        raise PlainError("The order changed since this page was opened. Nothing was saved. Look at Review again.")
    receipts.guard(conn, registry, row["batch_id"])  # a possible repeat receipt waits for the person first (0105)
    rule = info.table.adjusts
    when = receipts.date_column(info)
    day = values.get(when) if when else None

    def decided(added: int) -> None:
        proposals._claim(conn, proposal_id, "accepted")  # first: a second press finds it already decided
        conn.execute("UPDATE main.core__proposals SET record_id = ?, reason = NULL WHERE id = ?", (added, proposal_id))
        proposals._audit(conn, "accept", proposal_id, {"table": info.name, "record_id": added, "order": order_id,
                                                      "words": "marked an order received instead"},
                         row["batch_id"])

    seen = int(token.rsplit("-", 1)[1])
    source = json.loads(row["source_json"]) if row["source_json"] else {}
    price = receipt_line_price(source.get("price"))  # decision 0380: the receipt line's price is kept, privately
    for attempt in ((price, {}) if price else ({},)):
        try:
            return receive(store, match["table"], int(order_id), seen, actions.new_operation(),
                           amount=values[rule["amount"]], day=day if day and dates.is_stored(str(day)) else None,
                           today=date.today(), inside=decided, price=attempt or None)
        except ActionNotAvailable as error:
            raise PlainError(str(error)) from None
        except ValidationError as error:
            if attempt:  # a price that cannot be saved is left blank; the goods are still counted once
                continue
            raise PlainError(" ".join(error.problems.values())) from None


def receipt_line_price(text) -> dict:
    """The price printed on a receipt line as a private price for the Stock in (decision 0380), or {} when the line
    has none or it is not a plain amount. It is the line's total, in the household's usual currency; use-by is never
    guessed. A price a person types is checked the same way as any other."""
    if not isinstance(text, str):
        return {}
    cleaned = text.strip().lstrip("$£€").replace(",", "")
    if not re.fullmatch(r"\d{1,7}(\.\d{1,2})?", cleaned):
        return {}
    return {"price": cleaned, "price_basis": "total"}
