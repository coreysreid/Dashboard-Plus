"""Replace this detail (decision 0303): a detail held on this computer after its kind changed is listed by name on the sharing page and its record's page, and replaced only by new text typed on purpose."""
from __future__ import annotations

from flask import abort, redirect, render_template, request

from dashboard.core import dates, fraud_guard, records, sync
from dashboard.core import sync_sharing as sharing
from dashboard.core.schema import target_table
from dashboard.web import display
from dashboard.web.pages import _info, _store, pages

MAX_TEXT = 2000  # an Important detail is a sentence or two; a pasted page is not read further
SAME_TEXT = ("That is the same text as before, so nothing was changed and it is still held. Type the new text, or "
             "leave it held.")
NOT_HELD = "Nothing is held for this detail any more, so nothing was changed."
EMPTY = "Type the new text, or leave it held."


def _kind_words(info, item: dict) -> str:
    """The kind the record has now, in the module's own words: "Medication"."""
    choices = info.table.columns[item["choice"]].choices
    return next((c.label for c in choices if c.key == item["kind"]), str(item["kind"]))


def _href(item: dict) -> str:
    return f"/t/{item['table']}/{item['id']}/replace/{item['column']}"


def _owner_name(store: records.Records, info, record: dict) -> str | None:
    """Whose detail it is, "Sofia Garcia", when the record belongs to a named one (a person); never the detail."""
    from dashboard.web.sharing_page import _name_of, _owner
    owner = _owner(info)
    if owner is None or record.get(owner.name) in (None, ""):
        return None
    target = store.registry.get(target_table(info.module.name, owner))
    if target is None:
        return None
    try:
        return _name_of(store, target, store.get(target.name, int(record[owner.name]), include_deleted=True))
    except (records.RecordNotFound, TypeError, ValueError):
        return None


def summary(store: records.Records) -> list[dict]:
    """Every held detail for the sharing page: list, detail, kind now, the record's ordinary title and whose it
    is, with links to its page and to Replace this detail. Never the held text."""
    style = dates.household_style(store.conn)
    found = []
    for item in sync.held_details(store.conn, store.registry):
        info = store.registry[item["table"]]
        record = store.get(item["table"], item["id"])
        found.append({"list": display.table_title(info),
                      "detail": display.column_label(info, info.table.columns[item["column"]]),
                      "kind": _kind_words(info, item), "title": display.display_name(info, record, store),
                      "owner": _owner_name(store, info, record), "since": dates.show(dates.saved_day(item["since"]), style),
                      "record_href": f"/t/{item['table']}/{item['id']}", "href": _href(item)})
    return found


def record_notices(store: records.Records, info, record: dict) -> list[dict]:
    """The held details of one record, for a line on its own page with Replace this detail."""
    if record.get("deleted_at"):
        return []
    return [{"column": item["column"], "detail": display.column_label(info, info.table.columns[item["column"]]),
             "kind": _kind_words(info, item), "href": _href(item)}
            for item in sync.held_details(store.conn, store.registry, info.name, record["id"])]


def _setup(table: str, record_id: int, column: str):
    info, store = _info(table), _store()
    found = info.table.columns.get(column)
    if found is None or found.travels != "when":
        abort(404)
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    held = next(iter(sync.held_details(store.conn, store.registry, table, record_id)), None)
    if held is not None and held["column"] != column:
        held = None
    return info, store, record, found, held


def _render(info, store, record, column, held, problem=None, typed="", status=200, done=False):
    rules = sharing.rules(store.conn, info)
    # Where the new text would go, by the list's sharing choice as it is now, for the record's kind as it is now.
    goes = sync.travels(column, record, held=False, rules=rules)
    return render_template("held_detail.html", info=info, title=display.table_title(info), record=record,
                           record_name=display.display_name(info, record, store),
                           record_href=f"/t/{info.name}/{record['id']}",
                           label=display.column_label(info, column), held=held, done=done,
                           kind=_kind_words(info, held) if held else None, goes=goes, problem=problem,
                           typed=typed, href=f"/t/{info.name}/{record['id']}/replace/{column.name}"), status


@pages.get("/t/<table>/<int:record_id>/replace/<column>")
def replace_detail_form(table, record_id, column):
    """The held detail named, why it is held, where new text would go, an empty box and Replace this detail. The
    held text is never on this page; it can still be read on the record's own page with Show."""
    info, store, record, found, held = _setup(table, record_id, column)
    return _render(info, store, record, found, held, done=request.args.get("done") == "1" and held is None)


@pages.post("/t/<table>/<int:record_id>/replace/<column>")
def replace_detail_save(table, record_id, column):
    """Save the newly typed text through the one checked write path (decision 0032): the hold ends only because the
    text changed, so only the new text can reach the change log. The same text again changes nothing."""
    info, store, record, found, held = _setup(table, record_id, column)
    if held is None:
        return _render(info, store, record, found, None, problem=NOT_HELD, status=409)
    text = request.form.get("text", "")[:MAX_TEXT].strip()
    if not text:
        return _render(info, store, record, found, held, problem=EMPTY, status=422)
    try:
        changed = store.update(table, record_id, {column: text})
    except records.ValidationError as error:
        problem = error.problems.get(column) or next(iter(error.problems.values()), EMPTY)
        typed = fraud_guard.unechoed({column: text}, error.problems)[column]  # a refused code is not sent back
        if typed == record.get(column):
            typed = ""  # the held text is never put on a page
        return _render(info, store, record, found, held, problem=f"{display.column_label(info, found)} {problem}"
                       if column in error.problems else problem, typed=typed, status=422)
    if not changed:
        return _render(info, store, record, found, held, problem=SAME_TEXT, status=422)
    return redirect(f"/t/{table}/{record_id}/replace/{column}?done=1", 303)
