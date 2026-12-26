"""Money's Bring in from a bank file (decision 0150): Show first, choose a CSV for one account, check its columns, preview every row, bring the ticked ones in, Undo.

Only the household's own pages reach these addresses (the session cookie and page token, as every page); the
helper API has no way in. The upload is held in memory only (UploadRequest) and read once: what travels between the
steps inside the page is the screened sheet, never the file, and every step screens and checks it again. Every
step is a POST after a pressed Show, nothing private is put in an address, and no page is cached.
"""
from __future__ import annotations

import base64
import binascii

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from dashboard.core import dates, records, records_ledger as ledger, records_ledger_import as bank, settings
from dashboard.core.actions import new_operation
from dashboard.errors import PlainError
from dashboard.web.review import visible

ledger_import_pages = Blueprint("ledger_import", __name__)
PREFIX = "/ledger/<module>/account/<int:account_id>/bring-in"
# The upload, or the screened sheet carried back as text (about a third larger), plus a tick and a category per row.
REQUEST_LIMIT = 4 * bank.MAX_BYTES
FORM_PARTS = 3 * bank.MAX_ROWS + 50


@ledger_import_pages.after_request
def never_kept(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _where(store, module: str, account_id: int):
    led = ledger.of_module(store.registry, module)
    if led is None:
        abort(404)
    account = next((a for a in ledger.accounts(store.conn, led) if a["id"] == account_id), None)
    if account is None:
        abort(404)
    return led, account


def _base(led, account) -> str:
    return f"/ledger/{led.module}/account/{account['id']}/bring-in"


def _recent(store, led, account) -> list[dict]:
    style = dates.household_style(store.conn)
    return [{"id": item["id"], "day": dates.show(dates.saved_day(item["at"]), style), "count": item["count"],
             "undone": item["undone"], "can_undo": bank.undo_problem(store, led, item) is None}
            for item in bank.recent(store, led, account["id"])]


def _start(store, led, account, shown: bool, error: str | None = None, status: int = 200):
    return render_template("ledger_import.html", step="start", led=led, account=account, base=_base(led, account),
                           shown=shown, error=error, recent=_recent(store, led, account), limit=bank.LIMIT_TEXT,
                           max_rows=bank.MAX_ROWS,
                           remembered=bank.saved_layout(store.conn, led, account["id"]) is not None), status


@ledger_import_pages.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    store = _store()
    parts = request.path.split("/")  # /ledger/<module>/account/<id>/bring-in/...
    try:
        led, account = _where(store, parts[2], int(parts[4]))
    except (IndexError, ValueError):
        abort(404)
    return _start(store, led, account, shown=True,
                  error=f"This file is too large. The limit is {bank.LIMIT_TEXT}: download a shorter period from "
                        f"your bank, then bring in each file. Nothing was added.", status=413)


@ledger_import_pages.get(PREFIX)
def start(module, account_id):
    store = _store()
    return _start(store, *_where(store, module, account_id), shown=False)


@ledger_import_pages.post(PREFIX + "/show")
def show(module, account_id):
    store = _store()
    return _start(store, *_where(store, module, account_id), shown=True)


def _closed(store, led, account):
    if account["status"] == "closed":
        return _start(store, led, account, shown=True, error="This account is closed, so nothing can be brought "
                                                            "into it. Open it again on its page first.", status=409)
    return None


@ledger_import_pages.post(PREFIX + "/read")
def read(module, account_id):
    store = _store()
    led, account = _where(store, module, account_id)
    if request.form.get("shown") != "1":
        return _start(store, led, account, shown=False, error="Press Show first.", status=400)
    refused = _closed(store, led, account)
    if refused:
        return refused
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        return _start(store, led, account, shown=True, error="Choose the CSV file you downloaded from your bank.",
                      status=400)
    data = upload.stream.read()  # held in memory only (UploadRequest), at most the request limit
    upload.stream.close()
    try:
        sheet = bank.read(data)
    except bank.FileProblem as error:
        return _start(store, led, account, shown=True, error=str(error),
                      status=413 if len(data) > bank.MAX_BYTES else 400)
    finally:
        del data
    saved = bank.saved_layout(store.conn, led, account["id"])
    layout = bank.from_names(saved, sheet.headers) if saved else None
    notice = None
    if layout is None:
        layout = bank.guess(sheet, settings.get(store.conn, "household.country"))
        if saved:
            notice = "This file's columns are not the ones you used last time for this account, so check them below."
    return _page(store, led, account, sheet, layout, None, {}, notice=notice)


def _layout_from_form(width: int) -> bank.Layout:
    def column(name: str):
        value = request.form.get(name, "")
        return int(value) if value.isdigit() else None

    return bank.Layout(date=column("col_date"), description=column("col_description"),
                       amounts=request.form.get("amounts", "one"), amount=column("col_amount"),
                       money_in=column("col_in"), money_out=column("col_out"),
                       order=request.form.get("order", "dmy"), signs=request.form.get("signs", "minus_out"))


def _carried():
    """The screened sheet, layout, ticks and categories the page sent back."""
    try:
        text = base64.b64decode(request.form.get("data", ""), validate=True).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise PlainError("That page had expired. Choose the file again.") from None
    sheet = bank.Sheet.from_carried(text)
    layout = _layout_from_form(len(sheet.headers))
    same = request.form.get("layout_seen", "") == _layout_key(layout)
    ticks = {int(k[5:]) for k in request.form if k.startswith("take_") and k[5:].isdigit()} if same else None
    categories = {int(k[4:]): v for k, v in request.form.items() if k.startswith("cat_") and k[4:].isdigit()}
    return sheet, layout, ticks, categories


def _layout_key(layout: bank.Layout) -> str:
    return "|".join(str(getattr(layout, k)) for k in ("date", "description", "amounts", "amount", "money_in",
                                                     "money_out", "order", "signs"))


def _rows_words(store, plan, account, style) -> list[dict]:
    money = lambda cents: ledger.money_words(cents, account["currency"])  # noqa: E731
    found = []
    for row in plan.rows:
        notes = []
        if row.repeat:
            notes.append(row.repeat)
        if row.early:
            notes.append(f"Before this account's starting date ({dates.show(account['starting_on'], style)}), so it "
                         f"would be listed but not counted in the balance.")
        if row.same_in_file:
            notes.append(row.same_in_file)
        if row.masked:
            notes.append("A number or code was masked. Short account numbers and codes keep no digits; longer numbers may show only the last 4.")
        found.append({"number": row.number, "day": dates.show(row.day, style) if row.day else "",
                      "payee": visible(row.payee), "problem": row.problem, "notes": notes,
                      "money_in": money(row.cents) if row.direction == "in" else "",
                      "money_out": money(row.cents) if row.direction == "out" else "",
                      "ticked": row.ticked, "can_tick": row.can_tick, "category": visible(row.category_typed),
                      "category_problem": row.category_problem})
    return found


def _page(store, led, account, sheet, layout, ticks, categories, notice=None, status=200):
    style = dates.household_style(store.conn)
    problems = layout.problems(len(sheet.headers))
    today = current_app.config["TODAY"]()
    plan = None if problems else bank.plan(store, led, account, sheet, layout, today, ticks, categories)
    carried = sheet.carried()
    offered, _lookup = bank.category_choices(store.conn, led)
    chosen = plan.chosen if plan else []
    repeats = [r.number for r in plan.rows if r.repeat] if plan else []
    return render_template(
        "ledger_import.html", step="preview", led=led, account=account, base=_base(led, account),
        headers=[visible(h) for h in sheet.headers], left_out=[visible(h) for h in sheet.left_out],
        masked=sheet.masked, no_headings=sheet.no_headings, row_count=len(sheet.rows), layout=layout,
        problems=problems, notice=notice, plan=plan, rows=_rows_words(store, plan, account, style) if plan else [],
        sending=len(chosen), categories=offered, orders=bank.ORDER_WORDS, signs=bank.SIGN_WORDS,
        first_rows=[(n, [visible(c) for c in cells]) for n, cells in sheet.rows[:3]],
        data=base64.b64encode(carried.encode("utf-8")).decode("ascii"), layout_seen=_layout_key(layout),
        checked=bank.fingerprint(account["id"], carried, layout, repeats) if plan else "",
        counts={"repeat": plan.count("repeat"), "early": plan.count("early"),
                "problem": plan.count("problem"), "category": plan.count("category_problem")} if plan else {},
        operation=new_operation(), limit=bank.LIMIT_TEXT), status


@ledger_import_pages.post(PREFIX + "/check")
def check(module, account_id):
    store = _store()
    led, account = _where(store, module, account_id)
    if request.form.get("shown") != "1":
        return _start(store, led, account, shown=False, error="Press Show first.", status=400)
    try:
        sheet, layout, ticks, categories = _carried()
    except PlainError as error:
        return _start(store, led, account, shown=True, error=str(error), status=400)
    return _page(store, led, account, sheet, layout, ticks, categories)


@ledger_import_pages.post(PREFIX + "/add")
def add(module, account_id):
    store = _store()
    led, account = _where(store, module, account_id)
    if request.form.get("shown") != "1":
        return _start(store, led, account, shown=False, error="Press Show first.", status=400)
    refused = _closed(store, led, account)
    if refused:
        return refused
    earlier = bank.by_operation(store, led, request.form.get("operation", ""))
    if earlier is not None:  # the same page pressed twice: its rows were already added, once
        return redirect(url_for("ledger_import.done", module=module, account_id=account_id, audit_id=earlier["id"]))
    try:
        sheet, layout, ticks, categories = _carried()
    except PlainError as error:
        return _start(store, led, account, shown=True, error=str(error), status=400)
    again = lambda words: _page(store, led, account, sheet, layout, ticks, categories, notice=words)  # noqa: E731
    if layout.problems(len(sheet.headers)) or ticks is None:
        return again("The columns changed since the rows were checked. Look the rows over again, then bring them in.")
    run = bank.plan(store, led, account, sheet, layout, current_app.config["TODAY"](), ticks, categories)
    repeats = [r.number for r in run.rows if r.repeat]
    if request.form.get("checked", "") != bank.fingerprint(account["id"], sheet.carried(), layout, repeats):
        return again("Your records changed since the rows were checked. Here is the new check: look it over, then "
                     "bring them in.")
    rows = run.chosen
    if any(r.category_problem for r in run.rows if r.ticked):
        return again("A category on a ticked row is not on the list. Choose one, or leave it blank.")
    if not rows:
        return again("No rows are ticked to bring in.")
    operation = request.form.get("operation", "")
    if not records.OPERATION.match(operation):
        return again("That page had expired. Here is the check again.")
    try:
        audit_id = bank.add(store, led, account, rows, layout.names(sheet.headers), operation)
    except bank.StaleOrChanged as error:
        return again(str(error))
    return redirect(url_for("ledger_import.done", module=module, account_id=account_id, audit_id=audit_id))


def _done(store, led, account, audit_id: int, notice=None, error=None, status=200):
    found = bank.summary(store, led, audit_id)
    if found is None or found.get("account") != account["id"]:
        abort(404)
    problem = bank.undo_problem(store, led, found)
    return render_template("ledger_import.html", step="done", led=led, account=account, base=_base(led, account),
                           found=found, notice=notice, error=error, can_undo=problem is None, why_not=problem,
                           day=dates.show(dates.saved_day(found["at"]), dates.household_style(store.conn))), status


@ledger_import_pages.get(PREFIX + "/done/<int:audit_id>")
def done(module, account_id, audit_id):
    store = _store()
    return _done(store, *_where(store, module, account_id), audit_id)


@ledger_import_pages.post(PREFIX + "/undo")
def undo(module, account_id):
    store = _store()
    led, account = _where(store, module, account_id)
    audit_id = request.form.get("bring_in", 0, type=int)
    found = bank.summary(store, led, audit_id)
    if found is None or found.get("account") != account["id"]:
        abort(404)
    try:
        removed = bank.undo(store, led, audit_id)
    except PlainError as error:
        return _done(store, led, account, audit_id, error=str(error), status=409)
    return _done(store, led, account, audit_id,
                 notice=f"Undone: {removed} transaction{'' if removed == 1 else 's'} taken off again. They stay in "
                        f"each transaction's history.")
