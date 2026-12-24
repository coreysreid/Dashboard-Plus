"""Change unit (decision 0163): an item's unit changes by a stated factor or a new count, previewed, saved once and undone.

A table that declares `unit_change` (Stock items) keeps its amounts in its own unit, and the rows listed in
`kept_on` (batches, stock in and out) keep the unit they were saved in. Typing over the unit is refused once such
rows exist, because "2" would silently mean 2 packs instead of 2 kg. Here the household chooses instead:

- convert: one old unit is a number of new units (1 kg = 4 packs). Each batch that is not deleted, and the
  item's own amounts such as Keep at least, are multiplied by it.
- count: they count what each batch holds now, in the new unit, and choose Keep at least again.

Earlier stock in and out keep their unit and amount, so "used 1 kg" stays 1 kg. A row saved in the old unit can
no longer change the item's amounts (records.py refuses it), and a batch deleted before the change can't be
restored into the new unit. One history entry names the change; Undo puts everything back while nothing about the
item, its batches or its stock in and out changed since.
"""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

from dashboard.core import db, naming, units_custom
from dashboard.core.records import (OPERATION, ActionNotAvailable, ActionStale, RecordNotFound, Records, TableInfo,
                                    ValidationError, _plain_number)
from dashboard.core.schema import table_name

HOWS = ("convert", "count")
KIND, UNDO = "unit_change", "unit_change_undo"
MAX_UNIT = 40
STALE = "This item changed while you were changing its unit. Check the amounts again. Nothing was saved."
UNDO_REFUSED = ("This item, one of its batches or its stock in and out changed since the unit was changed, so "
                "Undo would no longer put things back exactly. Nothing was undone.")


def rule_of(info: TableInfo) -> dict:
    if not info.table.unit_change:
        raise RecordNotFound("This list has no unit to change.")
    return info.table.unit_change


def _batches_info(store: Records, info: TableInfo) -> TableInfo | None:
    """The table whose rows add up into this record's amount (Batches), if it is one the unit is kept on."""
    kept = {table_name(info.module.name, n) for n, _ in rule_of(info)["kept_on"]}
    return next((o for o in store._totals_into(info) if o.name in kept), None)


def _number(value, label: str, problems: dict, key: str, positive: bool = False):
    text = str(value if value is not None else "").strip().replace(",", "")
    if text == "":
        problems[key] = f"{label} is needed."
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        problems[key] = f"{label} must be a number, like 2 or 0.5."
        return None
    if not number.is_finite() or number < 0 or (positive and number == 0):
        problems[key] = f"{label} must be {'more than 0' if positive else '0 or more'}."
        return None
    if number != round(number, 6):
        problems[key] = f"{label} has more decimal places than can be kept (6 at most)."
        return None
    return number


def _store_number(info: TableInfo, column: str, number: Decimal):
    return int(number) if info.table.columns[column].type == "integer" else float(round(number, 6))


def revision(store: Records, info: TableInfo, record_id: int) -> int:
    """The newest history entry of the record, its batches and its stock in and out: it goes up on any change."""
    newest = store.conn.execute("SELECT MAX(id) FROM core__audit WHERE table_name = ? AND record_id = ?",
                                (info.name, record_id)).fetchone()[0] or 0
    for name, link in rule_of(info)["kept_on"]:
        other = table_name(info.module.name, name)
        found = store.conn.execute(
            f"SELECT MAX(id) FROM core__audit WHERE table_name = ? AND record_id IN "
            f"(SELECT id FROM {other} WHERE {link} = ?)", (other, record_id)).fetchone()[0] or 0
        newest = max(newest, found)
    return newest


def plan(store: Records, name: str, record_id: int, new_unit, how, factor=None, counts: dict | None = None,
         scales: dict | None = None) -> dict:
    """What changing the unit would do, without saving anything; ValidationError lists every problem.

    `counts` is {batch id: amount counted in the new unit} for each batch holding some (how = "count"); `scales`
    is {column: new value or blank} for the item's own amounts when counting again (blank clears it)."""
    info = store.info(name)
    rule = rule_of(info)
    record = store._row(info, record_id)
    old = record.get(rule["unit"])
    new = str(new_unit or "").strip()
    problems: dict[str, str] = {}
    if not new:
        problems["unit"] = "The new unit is needed, such as packs or tins."
    elif len(new) > MAX_UNIT:
        problems["unit"] = f"The new unit is too long ({MAX_UNIT} letters at most)."
    elif store._same_unit(new, old):
        problems["unit"] = f"The unit is already {old}."
    if how not in HOWS:
        problems["how"] = "Choose one: convert the amounts, or count them again in the new unit."
    number, known = None, False
    if how == "convert" and str(factor or "").strip() == "":  # one Dashboard Plus knows needs no typing (decision 0383)
        times = units_custom.load(store.conn).factor(old, new, (info.name, record_id))
        if times is not None and round(times, 6) > 0:
            number, known = Decimal(units_custom.plain(times)), True
    if how == "convert" and number is None:
        number = _number(factor, f"How many {new or 'new units'} make one {old or 'old unit'}", problems, "factor",
                         positive=True)
    batches = _batches_info(store, info)
    rows = []
    if batches is not None:
        total = batches.table.total
        quantity = total["amount"]
        for row in store.conn.execute(f"SELECT * FROM {batches.name} WHERE deleted_at IS NULL AND {total['link']} = ? "
                                      f"ORDER BY id", (record_id,)).fetchall():
            before = Decimal(str(row[quantity] or 0))
            after = None
            if how == "convert" and number is not None:
                after = round(before * number, 6)
            elif how == "count":
                after = before if before == 0 else _number((counts or {}).get(row["id"]), "The count", problems,
                                                           f"count_{row['id']}")
            rows.append({"id": row["id"], "name": naming.record_name(store.conn, store.registry, batches, dict(row)),
                         "before": before, "after": after, "holds": before > 0})
    scaled = {}
    for column in rule["scales"]:
        before = record.get(column)
        if how == "convert":
            after = round(Decimal(str(before)) * number, 6) if before is not None and number is not None else None
        else:
            given = (scales or {}).get(column)
            after = None if given in (None, "") else _number(given, store._label(info, column), problems, column)
        scaled[column] = (before, after)
    if problems:
        raise ValidationError(problems)
    before_total = sum((r["before"] for r in rows), Decimal(0))
    after_total = sum((r["after"] for r in rows), Decimal(0))
    kept = ordered = 0
    for table, link in rule["kept_on"]:
        other = table_name(info.module.name, table)
        if batches is not None and other == batches.name:
            continue
        orders = store.registry[other].table.on_order  # orders still on order are said apart (decision 0324)
        count = store.conn.execute(
            f"SELECT COUNT(*) FROM {other} WHERE deleted_at IS NULL AND {link} = ?"
            + (f" AND {orders['status']} = 'ordered'" if orders else ""), (record_id,)).fetchone()[0]
        if orders:
            ordered += count
        else:
            kept += count
    return {"record": record, "old": old, "new": new, "how": how, "factor": number, "known": known, "batches": rows,
            "scales": scaled, "total_before": before_total, "total_after": after_total, "kept": kept,
            "ordered": ordered,
            "revision": revision(store, info, record_id)}


def words(result: dict) -> str:
    """The history line after "You": "changed the unit from kg to packs: converted, 1 kg = 4 packs (2 kg became 8
    packs)"."""
    old, new = result["old"] or "no unit", result["new"]
    before, after = _plain_number(result["total_before"]), _plain_number(result["total_after"])
    if result["how"] == "convert":
        how = f"converted, 1 {old} = {_plain_number(result['factor'])} {new}"
    else:
        how = f"counted again in {new}"
    return f"changed the unit from {old} to {new}: {how} ({before} {old} became {after} {new})"


def apply(store: Records, name: str, record_id: int, new_unit, how, seen_revision, op: str, factor=None,
          counts: dict | None = None, scales: dict | None = None, actor: str = "person") -> dict:
    """Save the change in one transaction and one named history entry. Sent again with the same `op`, the first
    result comes back with repeated=True. ActionStale, saving nothing, if anything changed since the preview."""
    store._check_actor(actor)
    info = store.info(name)
    rule = rule_of(info)
    if not isinstance(op, str) or not OPERATION.match(op):
        raise ValidationError({"_form": "This form is out of date. Open Change unit again from the item's page."})
    with db.transaction(store.conn):
        earlier = _find(store, op)
        if earlier is not None:
            result = json.loads(earlier["after"])
            if (earlier["table_name"], earlier["record_id"]) != (info.name, record_id):
                raise ActionNotAvailable("That form was already used for something else. Nothing was changed.")
            return dict(result, repeated=True)
        if str(revision(store, info, record_id)) != str(seen_revision):
            raise ActionStale(STALE)
        found = plan(store, name, record_id, new_unit, how, factor, counts, scales)
        batches = _batches_info(store, info)
        store.changing_unit = True
        try:
            for row in found["batches"]:
                quantity = batches.table.total["amount"]
                store._update(batches, row["id"], {quantity: _store_number(batches, quantity, row["after"]),
                                                   rule["unit"]: found["new"]}, actor)
            values = {rule["unit"]: found["new"]}
            values.update({c: None if after is None else _store_number(info, c, after)
                           for c, (_, after) in found["scales"].items()})
            store._update(info, record_id, values, actor)
        finally:
            store.changing_unit = False
        result = {"operation": op, "old": found["old"], "new": found["new"], "how": how,
                  "factor": None if found["factor"] is None else str(found["factor"]),
                  "total_before": str(found["total_before"]), "total_after": str(found["total_after"]),
                  "batches": [{"id": r["id"], "before": str(r["before"]), "after": str(r["after"])}
                              for r in found["batches"]],
                  "scales": {c: [b, None if a is None else _store_number(info, c, a)]
                             for c, (b, a) in found["scales"].items()}}
        result["words"] = words(dict(found, factor=found["factor"]))
        store._audit(actor, KIND, info, record_id, {"unit": found["old"]}, result)
        return dict(result, repeated=False)


def _find(store: Records, op: str, kind: str = KIND):
    return store.conn.execute("SELECT id, table_name, record_id, after FROM core__audit WHERE action = ? AND "
                              "json_extract(after, '$.operation') = ? ORDER BY id LIMIT 1", (kind, op)).fetchone()


def can_undo(store: Records, info: TableInfo, record_id: int, op: str) -> bool:
    """True while Undo would still put everything back exactly."""
    if not isinstance(op, str) or not OPERATION.match(op):
        return False
    row = _find(store, op)
    return (row is not None and (row["table_name"], row["record_id"]) == (info.name, record_id)
            and _find(store, op, UNDO) is None and revision(store, info, record_id) == row["id"])


def undo(store: Records, name: str, record_id: int, op: str, actor: str = "person") -> dict:
    """Put the unit, each batch's amount and the item's own amounts back, in one transaction."""
    store._check_actor(actor)
    info = store.info(name)
    rule = rule_of(info)
    with db.transaction(store.conn):
        row = _find(store, op) if isinstance(op, str) and OPERATION.match(op) else None
        if row is None or (row["table_name"], row["record_id"]) != (info.name, record_id):
            raise RecordNotFound("That unit change was not found.")
        if _find(store, op, UNDO) is not None:
            raise ActionNotAvailable("That was already undone. Nothing was changed.")
        if revision(store, info, record_id) != row["id"]:
            raise ActionStale(UNDO_REFUSED)
        result = json.loads(row["after"])
        batches = _batches_info(store, info)
        store.changing_unit = True
        try:
            for entry in result["batches"]:
                quantity = batches.table.total["amount"]
                store._update(batches, entry["id"], {quantity: _store_number(batches, quantity,
                                                                             Decimal(entry["before"])),
                                                     rule["unit"]: result["old"]}, actor)
            values = {rule["unit"]: result["old"]}
            values.update({c: before for c, (before, _) in result["scales"].items()})
            store._update(info, record_id, values, actor)
        finally:
            store.changing_unit = False
        store._audit(actor, UNDO, info, record_id, {"unit": result["new"]},
                     {"operation": op,
                      "words": f"undid a unit change: back from {result['new']} to {result['old'] or 'no unit'}"})
        return result
