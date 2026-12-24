"""The forecast line for On order (decision 0344): how long a supply lasts with the orders that have a day and are not late, by decision 0035's days of cover."""
from __future__ import annotations

from datetime import date, timedelta

from dashboard.core import dates, on_order, watch
from dashboard.core.records import Records, TableInfo


def _supply_of(store: Records, info: TableInfo, record: dict):
    """The days-of-cover supply (decision 0035) this item is counted in, with its rule, or (None, None)."""
    rule = info.table.watch.get("supply") if isinstance(info.table.watch, dict) else None
    if not rule or record.get("deleted_at"):
        return None, None
    row = next((r for r in watch.supply_rows(store.conn, info, rule) if r.record_id == record["id"]), None)
    if row is None or row.status != "counted":
        return None, None
    found = next((s for s in watch.supplies(store.conn, store.registry) if s.table == info.name), None)
    if found is None or found.days is None or found.daily_need <= 0:
        return None, None
    return found, rule


def _until(supply, today: date, extra: float = 0.0) -> date:
    return today + timedelta(days=int((supply.total + extra) / supply.daily_need))


def _day_words(when: date, style: str, today: date) -> str:
    """14 March (March 14 month first), with the year when it is not this year."""
    month = dates.MONTHS[when.month - 1]
    words = f"{month} {when.day}" if style == dates.MONTH_FIRST else f"{when.day} {month}"
    return words if when.year == today.year else f"{words} {when.year}"


def line(store: Records, info: TableInfo, record: dict, orders_info: TableInfo, today: date) -> str | None:
    """"With 12 litres on the way, you would have enough drinking water until about 14 March.", or None.

    Only a supply with days of cover has one (drinking water: the one use rate the program works out, decision
    0035) and only when the household size is known. An order counts only if it has an expected day, is not late,
    and arrives before the supply would run out; a late order or one with no day is named as not counted, and no
    day is ever guessed. With no orders still on order there is no line."""
    supply, rule = _supply_of(store, info, record)
    if supply is None:
        return None
    order_rule = on_order.rule_of(orders_info)
    open_orders = []  # every order still on order for an item this supply counts
    counted_ids = {r.record_id for r in watch.supply_rows(store.conn, info, rule) if r.status == "counted"}
    for item_id in counted_ids:
        open_orders += on_order.open_orders(store, orders_info, item_id)
    if not open_orders:
        return None
    style = dates.household_style(store.conn)
    accepted = {"", rule["unit"].lower(), rule["unit"].lower().rstrip("s"), *rule.get("unit_words", [])}
    skipped_late = skipped_undated = False
    coming = []
    for order in open_orders:
        unit = (order.get(order_rule["unit"]) or "").strip().lower()
        each = 1.0 if unit in accepted else watch.supply_each(
            store.conn, info, rule, order.get(order_rule["unit"]), order.get(order_rule["item"]))
        if each is None:
            continue  # in a unit the supply does not count (the same rule as on hand)
        if not order.get(order_rule["expected"]):
            skipped_undated = True
        elif on_order.days_late(order, order_rule, today):
            skipped_late = True
        else:
            coming.append((str(order[order_rule["expected"]])[:10], float(order[order_rule["amount"]]) * each))
    extra, used = 0.0, []
    for when, amount in sorted(coming):
        if date.fromisoformat(when) > _until(supply, today, extra):
            continue  # it would arrive after the supply is gone, so it does not lengthen it
        extra += amount
        used.append(amount)
    notes = []
    if skipped_late:
        notes.append("late orders")
    if skipped_undated:
        notes.append("orders with no expected day")
    if len(used) < len(coming):
        notes.append("orders that would arrive after it is gone")
    said = f" Not counting {' or '.join(notes)}." if notes else ""
    when = _day_words(_until(supply, today, extra), style, today)
    if not used:
        return f"You would have enough {supply.label} until about {when} from what is on hand.{said}"
    amount = on_order.amount_words(round(extra, 6), supply.unit)
    return f"With {amount} on the way, you would have enough {supply.label} until about {when}.{said}"
