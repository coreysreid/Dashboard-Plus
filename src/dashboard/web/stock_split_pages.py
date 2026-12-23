"""Use across batches (decision 0370): the review step for a Stock out larger than the oldest batch, saving it in parts, and Undo."""
from __future__ import annotations

import secrets

from flask import abort, redirect, render_template, request, url_for

from dashboard.core import dates, records, schema, stock_split
from dashboard.web import display
from dashboard.web.pages import _back, _form_values, _info, _raw_form, _render_form, _store, pages

KEPT = ("_csrf",)  # not repeated by hand: the form adds its own token


def review(info, store, error: records.NeedsSplit, status: int = 200):
    """The reviewed step: what each batch gives, with Confirm and record and Go back. Nothing is saved yet."""
    rule = info.table.adjusts
    owner_col = rule["belongs_to"]
    owner_info = store.registry[schema.target_table(info.module.name, info.table.columns[owner_col])]
    owner = store.get(owner_info.name, int(request.form[owner_col]), include_deleted=True)
    unit = owner.get("unit") if "unit" in owner_info.table.columns else None
    style = dates.household_style(store.conn)
    fields = [(k, v) for k in request.form for v in request.form.getlist(k) if k not in KEPT]
    return render_template(
        "stock_split.html", title=display.table_title(info), info=info, fields=fields, table=info.name,
        name=display.display_name(owner_info, owner, store), words=stock_split.sentence(error.parts, unit, style),
        seen=stock_split.fingerprint(error.parts), op=secrets.token_urlsafe(18),
        back_href=_back(request.form) or f"/t/{info.name}"), status


@pages.post("/t/<table>/split")
def save_split(table):
    """Confirm and record: one Stock out per batch, oldest first, as one operation. A second press saves nothing more."""
    info, store = _info(table), _store()
    if not (info.table.adjusts or {}).get("oldest_first"):
        abort(404)
    try:
        values = _form_values(info, store, creating=True)
        result = stock_split.save(store, table, values, request.form.get("_split_seen", ""),
                                  request.form.get("_split_op", ""))
    except records.ValidationError as error:  # the use now fits one batch, or is wrong: the ordinary form says so
        return _render_form(info, store, _raw_form(info), error.problems, True, status=422, back=_back(request.form))
    except records.ActionNotAvailable as error:
        return _render_form(info, store, _raw_form(info), {"_form": str(error)}, True, status=409,
                            back=_back(request.form))
    return redirect(url_for("pages.split_done", table=table, op=result["operation"]), 303)


@pages.post("/t/<table>/split/back")
def split_back(table):
    """Go back: the Stock out form again, filled in as it was. Nothing was saved."""
    info, store = _info(table), _store()
    return _render_form(info, store, _raw_form(info), {}, True, back=_back(request.form))


def _done(info, store, op, status=200, error=None):
    found = stock_split.operation(store, op)
    if found is None or found["table"] != info.name:
        abort(404)
    style = dates.household_style(store.conn)
    return render_template("stock_split_done.html", title=display.table_title(info), info=info, found=found, op=op,
                           error=error, words=found["words"][0].upper() + found["words"][1:] + ".", style=style), status


@pages.get("/t/<table>/split/<op>")
def split_done(table, op):
    """What a use across batches saved, with Undo while nothing about its Stock outs changed since."""
    return _done(_info(table), _store(), op)


@pages.post("/t/<table>/split/<op>/undo")
def split_undo(table, op):
    """Undo every part together, or say plainly why not (nothing is changed then)."""
    info, store = _info(table), _store()
    try:
        stock_split.undo(store, op)
    except records.RecordNotFound:
        abort(404)
    except records.ActionNotAvailable as error:
        return _done(info, store, op, 409, str(error))
    return redirect(url_for("pages.split_done", table=table, op=op), 303)
