"""Sample records (decision 0411): the page that marks invented records as samples, lists them, and removes them all in one step, with a backup first and one press to put them back."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import backups, dates, records, samples
from dashboard.errors import PlainError
from dashboard.web import display

sample_pages = Blueprint("samples", __name__)
HERE = "/settings/samples"
NAMED = 8  # how many names a line shows before "and 4 more"


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _line(store, info, row: dict) -> dict:
    return {"table": info.name, "id": row["id"], "list": display.table_title(info),
            "name": display.display_name(info, row, store), "href": f"/t/{info.name}/{row['id']}"}


def _n(count: int, what: str = "record") -> str:
    return f"{count} {what}{'' if count == 1 else 's'}"


def _notice(args) -> str | None:
    def number(name):
        value = args.get(name, "")
        return int(value) if value.isdecimal() and len(value) < 7 else 0
    result, count, missed = args.get("result"), number("n"), number("missed")
    if result == "marked":
        said = f"{_n(count)} marked as {'a sample' if count == 1 else 'samples'}, with what belongs to them."
        return said + (f" {_n(missed)} could not be: a Stock in or a batch of a real item stays real." if missed else "")
    if result == "removed":
        return f"{_n(count, 'sample record')} removed." + (f" {_n(missed)} could not be, and is still below."
                                                          if missed == 1 else f" {_n(missed)} could not be, and are still below." if missed else "")
    if result == "back":
        return "The sample records are back." + (f" {_n(missed)} could not be put back." if missed else "")
    return None


def _page(store, problem: str | None = None, status: int = 200):
    style = dates.household_style(store.conn)
    lists = [{"title": display.table_title(info), "rows": [_line(store, info, r) for r in rows]}
             for info, rows in samples.listed(store)]
    sends = [{"id": s["id"], "who": s["who"], "why": s["why"], "when": dates.show(dates.saved_day(s["at"]), style),
              "count": len(s["records"]), "names": [_line(store, *r)["name"] for r in s["records"][:NAMED]],
              "more": max(0, len(s["records"]) - NAMED)} for s in samples.sends(store)]
    return render_template("samples.html", lists=lists, total=sum(len(g["rows"]) for g in lists), sends=sends,
                           named=[_line(store, info, r) for info, r in samples.by_name(store)],
                           can_put_back=bool(samples.last_removed(store)), notice=_notice(request.args),
                           problem=problem), status


@sample_pages.get(HERE)
def page():
    return _page(_store())


@sample_pages.post(HERE + "/mark")
def mark():
    """Mark the ticked records, or everything in the ticked sends."""
    store = _store()
    picks = []
    for value in request.form.getlist("record"):
        table, _, number = value.rpartition(":")
        if table in store.registry and number.isdecimal():
            picks.append((table, int(number)))
    wanted = set(request.form.getlist("send"))
    picks += [(info.name, row["id"]) for s in samples.sends(store) if str(s["id"]) in wanted for info, row in s["records"]]
    if not picks:
        return _page(store, "Tick at least one first. Nothing was changed.", 400)
    done, missed = samples.mark_many(store, picks)
    return redirect(f"{HERE}?result=marked&n={done}&missed={missed}")


@sample_pages.post(HERE + "/record")
def one():
    """This is a sample, or Not a sample, on a record's own page."""
    store, table, number = _store(), request.form.get("table", ""), request.form.get("record", "")
    if table not in store.registry or not number.isdecimal():
        abort(404)
    from dashboard.core import db
    try:
        with db.transaction(store.conn):
            samples.set_mark(store, store.info(table), int(number), request.form.get("sample") == "yes")
    except records.RecordNotFound:
        abort(404)
    except PlainError as error:
        return _page(store, str(error), 409)
    return redirect(f"/t/{table}/{int(number)}")


@sample_pages.get(HERE + "/remove")
def confirm():
    """What removing them would do, before anything is pressed."""
    store = _store()
    plan = samples.look(store)
    if not plan.going and not plan.kept:
        return redirect(HERE)
    return render_template("samples_remove.html", going=len(plan.going),
                           kept=[dict(_line(store, info, row), why=why) for info, row, why in plan.kept],
                           emptied=[dict(_line(store, info, row), field=display.column_label(info, column))
                                    for info, row, column in plan.emptied])


@sample_pages.post(HERE + "/remove")
def remove():
    store, data_dir = _store(), current_app.config.get("DATA_DIR")
    if data_dir is not None:
        backups.before_tidy(data_dir, current_app.config.get("EXTRA_BACKUP_DIR"))
    plan = samples.remove(store)
    return redirect(f"{HERE}?result=removed&n={len(plan.going)}&missed={len(plan.kept)}")


@sample_pages.post(HERE + "/put-back")
def put_back():
    _, missed = samples.put_back(_store())
    return redirect(f"{HERE}?result=back&missed={missed}")
