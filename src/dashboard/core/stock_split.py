"""Use across batches (decision 0370): a Stock out larger than the oldest batch, shown in parts, confirmed, saved as one operation with one Undo."""
from __future__ import annotations

import json
from decimal import Decimal

from dashboard.core import dates, db
from dashboard.core.records import (OPERATION, ActionNotAvailable, ActionStale, NeedsSplit, RecordNotFound, Records,
                                    ValidationError, _plain_number)
from dashboard.core.units import unit_for

KIND, UNDO = "stock_split", "stock_split_undo"  # history kinds of the saved parts and of their Undo
STALE = ("A batch changed while you were looking at this, so what you checked is out of date. Nothing was saved. "
         "Check it again.")
UNDO_REFUSED = ("One of these Stock outs has changed since, so Undo would no longer put things back exactly. "
                "Nothing was undone.")


def fingerprint(parts: list) -> str:
    """What the person was shown: each batch, how much is taken and how much it held, so a change is noticed."""
    return ";".join(f"{batch['id']}:{_plain_number(amount)}:{_plain_number(batch['quantity'])}"
                    for batch, amount in parts)


def _amount(value, unit: str | None) -> str:
    return f"{_plain_number(value)} {unit_for(Decimal(str(value)), unit)}" if unit else _plain_number(value)


def part_words(batch: dict, amount, unit: str | None, style: str, expires: str = "expires") -> str:
    """"2 tins from the batch used by 01/05/27", or "from the batch with no use-by date"."""
    when = batch.get(expires)
    which = f"the batch used by {dates.show(when, style)}" if when else "the batch with no use-by date"
    return f"{_amount(amount, unit)} from {which}"


def joined(parts: list, unit: str | None, style: str) -> str:
    """"2 from the batch used by 01/05/27 and 1 from the batch used by 01/11/27" (commas, then "and", for more)."""
    said = [part_words(batch, amount, unit, style) for batch, amount in parts]
    return f"{', '.join(said[:-1])} and {said[-1]}"


def sentence(parts: list, unit: str | None, style: str) -> str:
    """"This takes 2 from the batch used by 01/05/27 and 1 from the batch used by 01/11/27. Use the oldest first."""
    return f"This takes {joined(parts, unit, style)}. Use the oldest first."


def _find(store: Records, op: str, kind: str = KIND):
    return store.conn.execute("SELECT id, table_name, record_id, after FROM core__audit WHERE action = ? AND "
                              "json_extract(after, '$.operation') = ? ORDER BY id LIMIT 1", (kind, op)).fetchone()


def save(store: Records, name: str, values: dict, seen: str, op: str, actor: str = "person") -> dict:
    """Save the Stock out `values` as one Stock out per batch, oldest first, as one named operation with one-use
    number `op`. Sent again with the same `op`, the first result comes back with repeated=True. Refused, saving
    nothing, if the batches are no longer as `seen` (a fingerprint of what was shown) or the use now fits one batch."""
    store._check_actor(actor)
    info = store.info(name)
    if not isinstance(op, str) or not OPERATION.match(op):
        raise ActionNotAvailable("This page is out of date. Open Stock in and out again.")
    rule = info.table.adjusts
    with db.transaction(store.conn):
        earlier = _find(store, op)
        if earlier is not None:
            return dict(json.loads(earlier["after"]), repeated=True)
        try:
            store._create(info, dict(values), actor)  # nothing is written before a split is asked for
        except NeedsSplit as split:
            parts = split.parts
        else:
            raise ActionStale(STALE)
        if fingerprint(parts) != seen:
            raise ActionStale(STALE)
        added = [store._create(info, dict(values, **{rule["link"]: batch["id"], rule["amount"]: str(amount)}), actor)
                 for batch, amount in parts]
        unit = store._row(info, added[0]).get("unit") if "unit" in info.table.columns else None
        words = "used across batches: " + joined(parts, unit, dates.household_style(store.conn))
        result = {"operation": op, "table": info.name, "added": added, "words": words}
        store._audit(actor, KIND, info, added[0], None, result)
        return dict(result, repeated=False)


def _undo_check(store: Records, op: str) -> tuple[dict, object]:
    row = _find(store, op) if isinstance(op, str) and OPERATION.match(op) else None
    if row is None:
        raise RecordNotFound("That Stock out was not found.")
    if _find(store, op, UNDO) is not None:
        raise ActionNotAvailable("That was already undone. Nothing was changed.")
    result = json.loads(row["after"])
    info = store.registry[result["table"]]
    for record_id in result["added"]:
        found = store.conn.execute(f"SELECT deleted_at FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
        later = store.conn.execute("SELECT 1 FROM core__audit WHERE table_name = ? AND record_id = ? "
                                   "AND action NOT IN ('create', ?) LIMIT 1", (info.name, record_id, KIND)).fetchone()
        if found is None or found["deleted_at"] or later is not None:
            raise ActionStale(UNDO_REFUSED)
    return result, info


def operation(store: Records, op: str | None) -> dict | None:
    """What one saved use across batches did, whether it was undone, and whether Undo would still work."""
    row = _find(store, op) if isinstance(op, str) and OPERATION.match(op) else None
    if row is None:
        return None
    result = json.loads(row["after"])
    result["undone"] = _find(store, op, UNDO) is not None
    try:
        _undo_check(store, op)
        result["can_undo"] = True
    except (RecordNotFound, ActionNotAvailable):
        result["can_undo"] = False
    return result


def undo(store: Records, op: str, actor: str = "person") -> dict:
    """Undo every part together, in one transaction (each is deleted and kept in history, which gives the amounts
    back to their batches). Refused, changing nothing, if any part changed since, or it was already undone."""
    store._check_actor(actor)
    with db.transaction(store.conn):
        result, info = _undo_check(store, op)
        try:
            for record_id in reversed(result["added"]):
                store._delete(info, record_id, actor, set(), f"{info.name}:{record_id}")
        except ValidationError as error:
            raise ActionStale("Nothing was undone: " + " ".join(error.problems.values())) from None
        store._audit(actor, UNDO, info, result["added"][0], None,
                     {"operation": op, "table": info.name, "added": result["added"],
                      "words": "undid " + result["words"]})
    return result
