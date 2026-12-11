"""Taken from Stock on the feeding form (decision 0182): ask on the same save, take only when pressed, say what was taken, and Undo it once."""
from __future__ import annotations

import hashlib
import json

from flask import abort, redirect, request, url_for

from dashboard.core import actions, naming, records, takes_from
from dashboard.web.pages import _info, _render_form, _store, pages

SKIP = "Save without taking from Stock"


def _token(info, record, whole: dict, plan) -> str:
    rule = info.table.takes_from
    seen = [info.name, (record or {}).get("id"), str(whole.get(rule["food"]) or "").strip().lower(),
            str(whole.get(rule["amount"])), whole.get(rule["unit"]), plan.day, plan.item, str(plan.amount), plan.state]
    return hashlib.sha256(json.dumps(seen, default=str).encode()).hexdigest()[:16]


def decide(store, info, values: dict, record: dict | None) -> dict | None:
    """What the Stock choice means for this save: None (save as usual: nothing is asked, or the feeding's own Stock
    out simply follows), {"question": ...} (ask first, nothing saved yet) or {"answer", "op"} (the person answered
    the question for exactly these values)."""
    found = takes_from.parts(store, info)
    if found is None:
        return None
    rule = found.rule
    cleaned = store.clean(info, values, creating=record is None)
    whole = {**(record or {}), **cleaned}
    keys = (rule["food"], rule["amount"], rule["unit"], rule["when"])
    if record is not None and not any(record.get(k) != whole.get(k) for k in keys):
        return None  # nothing Stock depends on changed: never asked again
    out = takes_from.live_out(store, info, record) if record is not None else None
    plan = takes_from.plan(store, info, whole, check=False)
    if plan.state == takes_from.OFF:
        return None  # nothing chosen for this food (an earlier take goes back by itself)
    if out is not None and plan.state == takes_from.READY and plan.item == out[found.moves.table.adjusts["belongs_to"]]:
        # its own Stock out follows the change, unless Stock could not follow it and the person chose to put it back
        kind, _, rest = (request.form.get("_stock") or "").partition(":")
        sent, _, op = rest.partition(":")
        if kind == "skip" and sent == _token(info, record, whole, plan) and records.OPERATION.match(op or ""):
            return {"answer": "skip", "op": op}
        return None
    if plan.state == takes_from.READY:
        plan = takes_from.plan(store, info, whole)  # can Stock take it on that day? (decision 0160)
    token = _token(info, record, whole, plan)
    kind, _, rest = (request.form.get("_stock") or "").partition(":")
    sent, _, op = rest.partition(":")
    if sent == token and records.OPERATION.match(op or "") and \
            (kind == "skip" or (kind == "take" and plan.state == takes_from.READY)):
        return {"answer": kind, "op": op}
    earlier = ""
    if out is not None:
        earlier = (f" The {takes_from.amount_text(out['amount'], out.get('unit'))} taken off Stock for this "
                   f"feeding before goes back either way.")
    op = actions.new_operation()
    return {"question": {"words": plan.words + earlier, "column": rule["food"],
                         "take": f"Save and take {plan.taken} from Stock" if plan.state == takes_from.READY else None,
                         "take_value": f"take:{token}:{op}", "skip": SKIP, "skip_value": f"skip:{token}:{op}"}}


def refused_question(store, info, record: dict, values: dict, problem: str) -> dict:
    """When Stock can't follow an edit (decision 0160's days, or no stock left): say why, and offer to save the
    change and put the earlier amount back in Stock instead."""
    whole = {**record, **store.clean(info, values, creating=False)}
    plan = takes_from.plan(store, info, whole, check=False)
    token = _token(info, record, whole, plan)
    op = actions.new_operation()
    return {"words": problem, "column": info.table.takes_from["food"], "take": None, "take_value": "",
            "skip": "Save, and put it back in Stock", "skip_value": f"skip:{token}:{op}"}


def taken_notice(store, info, record_id: int, op: str | None) -> dict | None:
    """After "Save and take": what was put out, what was taken off which Stock item and what is left, with Undo."""
    if not op or not records.OPERATION.match(op) or takes_from.parts(store, info) is None:
        return None
    move_id = takes_from.operation_entry(store, info, record_id, op)
    try:
        entry = store.get(info.name, record_id)
    except records.RecordNotFound:
        return None
    out = takes_from.live_out(store, info, entry)
    if move_id is None or out is None or out["id"] != move_id:
        words = takes_from.latest_words(store, info, record_id)
        return {"words": f"Saved. You {words}." if words else "Saved.", "undo": None}
    plan = takes_from.plan(store, info, entry, check=False)
    rule = info.table.daily
    found = takes_from.parts(store, info)
    item = store.conn.execute(f"SELECT * FROM {found.items.name} WHERE id = ?",
                              (out[found.moves.table.adjusts["belongs_to"]],)).fetchone()
    name = naming.record_name(store.conn, store.registry, found.items, item)
    taken = takes_from.amount_text(out["amount"], out.get("unit"))
    subject = plan.note[plan.note.find(" for ") + 5:plan.note.rfind(" (")] if " for " in plan.note else ""
    left = takes_from.left_words(store, info, record_id)
    words = (f"Saved: {plan.shown} {rule.get('verb', 'put out')}{f' for {subject}' if subject else ''}. "
             f"{taken} taken off {name}{f' ({left})' if left else ''}.")
    return {"words": words, "undo": {"label": f"Undo: put {taken} back in Stock",
                                     "href": f"/t/{info.name}/{record_id}/stock-undo/{op}"}}


def stock_notice(store, info, record_id: int) -> dict | None:
    """After an edit that moved the feeding's Stock out: the plain words of what happened."""
    words = takes_from.latest_words(store, info, record_id)
    return {"words": f"Saved. You {words}.", "undo": None} if words else None


@pages.post("/t/<table>/<int:record_id>/stock-undo/<op>")
def stock_undo(table, record_id, op):
    """Undo of "Save and take": the amount goes back in Stock, once. The feeding itself stays."""
    info, store = _info(table), _store()
    if not info.table.takes_from or not records.OPERATION.match(op):
        abort(404)
    try:
        takes_from.undo(store, info, record_id, op)
    except records.RecordNotFound:
        abort(404)
    except (takes_from.NothingToUndo, records.ValidationError) as error:
        message = str(error) if isinstance(error, takes_from.NothingToUndo) else " ".join(error.problems.values())
        record = store.get(table, record_id, include_deleted=True)
        return _render_form(info, store, record, {"_form": message}, False, record=record, status=409)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, stock="1"))
