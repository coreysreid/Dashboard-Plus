"""Change a plan's dose or times from a day on (decision 0349): the earlier plan ends the day before, a new one starts, and Undo; a pet's plan may start its change on a day already gone, after a plain warning (decision 0385)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, abort, current_app, render_template, request

from dashboard.core import daily, dates, plans, records
from dashboard.core.db import transaction

plan_change = Blueprint("plan_change", __name__)


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _today(store: records.Records) -> date:
    clock = current_app.config.get("NOW")
    return daily.today(store.conn, clock() if clock else datetime.now(timezone.utc))


def _plan(store: records.Records, table: str, plan_id: int):
    info = store.registry.get(table)
    if info is None or not info.table.plan:
        abort(404)
    row = store.conn.execute(f"SELECT * FROM {info.name} WHERE id = ? AND deleted_at IS NULL", (plan_id,)).fetchone()
    if row is None:
        abort(404)
    return info, dict(row)


def link(store: records.Records, info: records.TableInfo, record: dict) -> dict | None:
    """On a plan's own page, the way to change its dose or times from a day on (decision 0349)."""
    if info.table.plan and record and not record.get("deleted_at"):
        return {"href": f"/plan/{info.name}/{record['id']}/change", "words": "Change the dose or times from a day on"}
    return None


def _form(info, plan_id: int, status: int = 200, typed=None, errors=None, done=None, today=None, style="dmy", warn=None):
    return render_template("plan_change.html", title="Change a plan from a day on", table=info.name, plan_id=plan_id,
                           typed=typed or {}, errors=errors or {}, done=done, hint=dates.SHORT[style],
                           today_text=dates.show(today.isoformat(), style) if today else "",
                           window_set=bool(info.table.plan.get("window")), past=info.table.plan.get("past"),
                           warn=warn), status


@plan_change.get("/plan/<table>/<int:plan_id>/change")
def change_page(table, plan_id):
    store = _store()
    info, _ = _plan(store, table, plan_id)
    today, style = _today(store), dates.household_style(store.conn)
    return _form(info, plan_id, typed={"from": dates.show(today.isoformat(), style)}, today=today, style=style)


def _checked(store, info, row: dict, form, today: date, style: str) -> tuple[dict, dict, date | None]:
    """(what to save in the new plan, what was wrong, the first day), from what was typed; nothing is saved here."""
    rule, errors, values = info.table.plan, {}, {}
    start = None
    try:
        start = date.fromisoformat(dates.parse(form.get("from", "").strip(), style))
    except ValueError as problem:
        errors["from"] = str(problem)
    if start is not None:
        first = date.fromisoformat(str(row[rule["starts"]])[:10])
        last = date.fromisoformat(str(row[rule["ends"]])[:10]) if rule["ends"] and row[rule["ends"]] else None
        if start < today and not rule.get("past"):
            errors["from"] = "Choose today or a later day, so earlier days keep the plan they had."
        elif start <= first:
            errors["from"] = "Choose a day after this plan's first day. To correct the plan itself, use Edit."
        elif last is not None and start > last:
            errors["from"] = "This plan has already ended before that day. Write a new plan instead."
    try:
        plans.parse_times(form.get("times", ""))
        values[rule["times"]] = form.get("times", "").strip()
    except ValueError as problem:
        errors["times"] = str(problem)
    try:
        plans.parse_days(form.get("days", ""))
        values[rule["days"]] = form.get("days", "").strip()
    except ValueError as problem:
        errors["days"] = str(problem)
    if rule["amount"]:
        amount, unit = form.get("amount", "").strip(), form.get("unit", "").strip()
        if amount:
            values[rule["amount"]], values[rule["unit"]] = amount, unit
        elif unit:
            errors["amount"] = "Write the amount too, or clear the unit."
    if rule.get("window") and form.get("window", "").strip():
        values[rule["window"]] = form.get("window", "").strip()
    elif rule.get("window"):
        values[rule["window"]] = row.get(rule["window"])  # blank keeps this plan's own hours
    return values, errors, start


@plan_change.post("/plan/<table>/<int:plan_id>/change")
def save_change(table, plan_id):
    """Write the new dose or times: the plan so far ends the day before, a new plan from that day carries the rest."""
    store = _store()
    info, row = _plan(store, table, plan_id)
    rule = info.table.plan
    today, style = _today(store), dates.household_style(store.conn)
    typed = {k: request.form.get(k, "").strip() for k in ("from", "times", "days", "amount", "unit", "window")}
    values, errors, start = _checked(store, info, row, request.form, today, style)
    if not errors and start < today and request.form.get("confirm_past") != start.isoformat():
        # Nothing is saved yet: the plain warning first, answered for this very day (decision 0385).
        return _form(info, plan_id, typed=typed, today=today, style=style,
                     warn={"day": start.isoformat(), "from": dates.show(start.isoformat(), style)})
    if not errors:
        values = {k: (None if v == "" else v) for k, v in values.items()}
        new = {name: row[name] for name in info.table.columns if name in row}
        new.update(values)
        new[rule["starts"]] = start.isoformat()
        try:
            with transaction(store.conn):
                before = row.get(rule["ends"]) if rule["ends"] else None
                store._update(info, plan_id, {rule["ends"]: (start - timedelta(days=1)).isoformat()}, "person")
                new_id = store.create_in(info.name, new)
        except records.ValidationError as problem:
            errors.update({k: v for k, v in problem.problems.items() if k in typed or k in rule.values()})
            errors.setdefault("times", "Check the plan and try again. Nothing was changed.")
    if errors:
        return _form(info, plan_id, 422, typed, errors, today=today, style=style)
    marks = rule.get("marks")
    later = store.conn.execute(
        f"SELECT COUNT(*) FROM {marks} WHERE deleted_at IS NULL AND plan = ? AND planned_for >= ?",
        (plan_id, start.isoformat())).fetchone()[0] if marks else 0
    stamp = store.conn.execute(f"SELECT updated_at FROM {info.name} WHERE id = ?", (new_id,)).fetchone()[0]
    done = {"from": dates.show(start.isoformat(), style), "later": later, "new": new_id, "old": plan_id,
            "before": before or "", "stamp": stamp}
    return _form(info, new_id, 200, done=done, today=today, style=style)


@plan_change.post("/plan/<table>/<int:plan_id>/undo-change")
def undo_change(table, plan_id):
    """Take the change back: the earlier plan has its end date again and the new one is removed. Refused, with nothing
    changed, if the new plan was edited or marked since."""
    store = _store()
    info, new = _plan(store, table, plan_id)
    rule = info.table.plan
    old_id = request.form.get("old", type=int)
    stamp, before = request.form.get("stamp", ""), request.form.get("before", "")
    old = store.conn.execute(f"SELECT * FROM {info.name} WHERE id = ? AND deleted_at IS NULL", (old_id or 0,)).fetchone()
    style, today = dates.household_style(store.conn), _today(store)
    marks = rule.get("marks")
    marked = store.conn.execute(f"SELECT 1 FROM {marks} WHERE deleted_at IS NULL AND plan = ? LIMIT 1",
                                (plan_id,)).fetchone() if marks else None
    expected = (date.fromisoformat(str(new[rule["starts"]])[:10]) - timedelta(days=1)).isoformat()
    if old is None or new["updated_at"] != stamp or marked or not rule["ends"] or str(old[rule["ends"]] or "")[:10] != expected:
        return _form(info, plan_id, 409, today=today, style=style, errors={
            "undo": "These plans have changed since. Nothing was undone. Check them in the list before changing them again."})
    with transaction(store.conn):
        store._update(info, old_id, {rule["ends"]: before or None}, "person")
        store._delete(info, plan_id, "person", set(), f"{info.name}:{plan_id}")
    return _form(info, old_id, 200, done={"undone": True}, today=today, style=style)
