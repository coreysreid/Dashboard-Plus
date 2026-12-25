"""Erase for good (decision 0335): the page that says what goes and asks for the word ERASE, and what an erased record's page still shows."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import backups, dates, erase, naming, records, users
from dashboard.web import display
from dashboard.web.pages import _history_time, _info, _store

erase_pages = Blueprint("erase", __name__)
NAMED = 10  # records deleted with this one that the page names; the rest are counted


def href(store, info, record: dict) -> str | None:
    """Where the button on a deleted record's page leads, or None when it must not be there."""
    if not record.get("deleted_at") or not erase.offered(store, info, record):
        return None
    return f"/t/{info.name}/{record['id']}/erase"


def erased_page(store, info, record: dict, status: int = 200):
    """The whole page of a record erased for good, or None if it was not: when, and who did what, never a value."""
    at = naming.erased_at(store.conn, info.name, record["id"])
    if at is None:
        return None
    style, several = dates.household_style(store.conn), users.more_than_one(store.conn)
    history = [{"at": _history_time(e["at"], style), "who": display.actor_text(e["actor"], store.conn, several),
                "action": display.ACTION_TEXT.get(e["action"], "changed this"),
                "erased": bool(e["before"] or e["after"]) and e["action"] != erase.ACTION}
               for e in reversed(store.history(info.name, record["id"]))]
    return render_template("erased.html", info=info, title=display.table_title(info), history=history,
                           on=dates.show(dates.saved_day(at), style), traces=request.args.get("traces") == "1"), status


def _refused(info, words: str, status: int, back: str | None = None):
    return render_template("erase.html", info=info, title=display.table_title(info), refused=words, back=back), status


def _folders(conn) -> list[str]:
    """The folders on this computer that may hold older copies, as Settings names them."""
    data_dir = current_app.config["DATA_DIR"]
    second = backups.second_folder(conn, current_app.config.get("EXTRA_BACKUP_DIR"), make=False)
    return [str(folder) for folder in backups.backup_dirs(data_dir, second)]


def _confirm(store, info, record_id: int, problem: str | None = None, status: int = 200):
    """The confirmation page, or the plain refusal."""
    back = f"/t/{info.name}/{record_id}"
    try:
        found = erase.plan(store, info.name, record_id)
    except records.RecordNotFound:
        abort(404)
    except erase.EraseRefused as error:
        return _refused(info, str(error), 403 if not erase.allowed(store.conn) else 409, back)
    record = store.get(info.name, record_id, include_deleted=True)
    with_it = [{"href": f"/t/{other.name}/{number}", "list": display.table_title(other),
                "name": display.display_name(other, store.get(other.name, number, include_deleted=True), store)}
               for other, number in found.with_it[:NAMED]]
    return render_template("erase.html", info=info, title=display.table_title(info), refused=None, back=back,
                           name=display.display_name(info, record, store), plan=found, with_it=with_it,
                           more=len(found.with_it) - len(with_it), folders=_folders(store.conn), word=erase.WORD,
                           problem=problem), status


@erase_pages.get("/t/<table>/<int:record_id>/erase")
def confirm(table, record_id):
    return _confirm(_store(), _info(table), record_id)


@erase_pages.post("/t/<table>/<int:record_id>/erase")
def do(table, record_id):
    info, store = _info(table), _store()
    try:
        tidied = erase.erase(store, table, record_id, request.form.get("typed", ""))
    except records.RecordNotFound:
        abort(404)
    except erase.EraseRefused as error:  # shown on the page again while it can still be done, else as the refusal
        return _confirm(store, info, record_id, problem=str(error), status=422)
    return redirect(f"/t/{info.name}/{record_id}" + ("" if tidied else "?traces=1"), 303)
