"""Change unit (decision 0163): choose convert or count again, see a preview, save once, and Undo with one press."""
from __future__ import annotations

from flask import abort, render_template, request

from dashboard.core import actions, records, unit_change
from dashboard.web import display
from dashboard.web.count import _amount
from dashboard.web.pages import _info, _store, pages


def _setup(table: str, record_id: int):
    info, store = _info(table), _store()
    if not info.table.unit_change:
        abort(404)
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    return info, store, record


def _form_values() -> dict:
    form = request.form
    return {"unit": form.get("unit", "")[:60], "how": form.get("how", ""), "factor": form.get("factor", "")[:30],
            "counts": {int(k[6:]): v[:30] for k, v in form.items() if k.startswith("count_") and k[6:].isdigit()},
            "scales": {k[6:]: v[:30] for k, v in form.items() if k.startswith("scale_")}}


def _render(info, store, record, step="form", values=None, errors=None, status=200, **extra):
    rule = info.table.unit_change
    old = record.get(rule["unit"])
    batches = unit_change._batches_info(store, info)
    rows = []
    if batches is not None:
        link, quantity = batches.table.total["link"], batches.table.total["amount"]
        for row in store.conn.execute(f"SELECT * FROM {batches.name} WHERE deleted_at IS NULL AND {link} = ? "
                                      f"AND {quantity} > 0 ORDER BY id", (record["id"],)):
            rows.append({"id": row["id"], "name": display.display_name(batches, dict(row), store),
                         "amount": _amount(row[quantity], old)})
    scales = [{"name": c, "label": display.column_label(info, info.table.columns[c]),
               "now": _amount(record.get(c), old) if record.get(c) is not None else "none"} for c in rule["scales"]]
    return render_template("unit_change.html", info=info, record=record, title=display.table_title(info),
                           record_name=display.display_name(info, record, store), old=old or "no unit",
                           rows=rows, scales=scales, step=step, values=values or {"how": "convert"},
                           errors=errors or {}, href=f"/t/{info.name}/{record['id']}/unit",
                           record_href=f"/t/{info.name}/{record['id']}", **extra), status


@pages.get("/t/<table>/<int:record_id>/unit")
def unit_change_form(table, record_id):
    """The choice: the new unit, then convert with a factor or count each batch again. Nothing is saved here."""
    info, store, record = _setup(table, record_id)
    return _render(info, store, record)


def _preview_words(found: dict) -> dict:
    old, new = found["old"] or "no unit", found["new"]
    return {"batches": [{"name": r["name"], "before": _amount(r["before"], old), "after": _amount(r["after"], new)}
                        for r in found["batches"]],
            "total": f"{_amount(found['total_before'], old)} becomes {_amount(found['total_after'], new)}",
            "scales": [{"label": c, "before": _amount(b, old) if b is not None else "none",
                        "after": _amount(a, new) if a is not None else "none"} for c, (b, a) in found["scales"].items()],
            "factor": f"1 {old} = {_amount(found['factor'], new)}" if found["factor"] is not None else None}


@pages.post("/t/<table>/<int:record_id>/unit")
def unit_change_save(table, record_id):
    """step=preview shows what would change; step=save saves it once (the form's operation number) with its Undo."""
    info, store, record = _setup(table, record_id)
    values = _form_values()
    try:
        if request.form.get("step") == "save":
            result = unit_change.apply(store, table, record_id, values["unit"], values["how"],
                                       request.form.get("revision", ""), request.form.get("operation", ""),
                                       factor=values["factor"], counts=values["counts"], scales=values["scales"])
            record = store.get(table, record_id)
            return _render(info, store, record, step="done", done=result["words"][:1].upper() + result["words"][1:],
                           operation=result["operation"],
                           can_undo=unit_change.can_undo(store, info, record_id, result["operation"]))
        found = unit_change.plan(store, table, record_id, values["unit"], values["how"], values["factor"],
                                 values["counts"], values["scales"])
    except records.ActionStale as error:
        return _render(info, store, store.get(table, record_id), values=values, status=409, problem=str(error))
    except (records.ActionNotAvailable, records.RecordNotFound) as error:
        return _render(info, store, record, values=values, status=409, problem=str(error))
    except records.ValidationError as error:
        return _render(info, store, record, values=values, errors=error.problems, status=422)
    labels = {c: display.column_label(info, info.table.columns[c]) for c in found["scales"]}
    if found["factor"] is not None:
        values["factor"] = f"{found['factor']:f}"  # what is saved is what this page shows (decision 0383)
    words = _preview_words(dict(found, scales={labels[c]: v for c, v in found["scales"].items()}))
    return _render(info, store, record, step="preview", values=values, preview=words, found=found,
                   revision=found["revision"], operation=actions.new_operation())


@pages.post("/t/<table>/<int:record_id>/unit/undo")
def unit_change_undo(table, record_id):
    """Undo one unit change while nothing changed since; otherwise say why, changing nothing."""
    info, store, record = _setup(table, record_id)
    try:
        unit_change.undo(store, table, record_id, request.form.get("operation", ""))
    except (records.ActionStale, records.ActionNotAvailable, records.RecordNotFound) as error:
        return _render(info, store, record, status=409, problem=str(error))
    record = store.get(table, record_id)
    return _render(info, store, record, step="undone")
