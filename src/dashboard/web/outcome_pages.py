"""Month by month (decision 0185): each declared count by month, a month's number only once the household said every entry is in through a date, with Take back and Undo."""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import calendars, daily, dates, outcomes
from dashboard.web.display import module_title

outcome_pages = Blueprint("outcome_pages", __name__)
NOT_COUNTED = "Not counted yet: you haven't said every entry is in"


def _conn():
    return current_app.config["CONNECT"]()


def _anchor(key: str) -> str:
    return "m-" + key.replace(".", "-").replace("_", "-")


def _today() -> date:
    return current_app.config["TODAY"]()


def _month_name(day: date) -> str:
    return f"{dates.MONTHS[day.month - 1]} {day.year}"


def _last_month(param: str | None, today: date) -> date:
    """The newest month shown: ?to=2026-09 when given and not after this month, else this month."""
    try:
        year, month = (int(p) for p in (param or "").split("-"))
        chosen = date(year, month, 1)
    except ValueError:
        return today.replace(day=1)
    return min(chosen, today.replace(day=1))


def _defaults(said: dict | None, today: date) -> tuple[str, str]:
    """What the form starts with: the dates that hold now, else last month from its first day to its last."""
    last = today.replace(day=1) - timedelta(days=1)
    if said:
        return said["since"], max(said["through"], last.isoformat())
    return last.replace(day=1).isoformat(), last.isoformat()


def _section(conn, measure: outcomes.Measure, last: date, today: date, style: str, errors: dict, typed: dict) -> dict:
    said = outcomes.current(conn, measure.key)
    since, through = _defaults(said, today)
    if measure.key in typed:
        since, through = typed[measure.key]
    else:
        since, through = dates.show(since, style), dates.show(through, style)
    rows = []
    for m in outcomes.months(conn, measure, last, today):
        if m.counted:
            words = measure.words(m.count)
        else:
            words = NOT_COUNTED
        rows.append({"key": f"{m.start:%Y-%m}", "name": _month_name(m.start), "counted": m.counted, "words": words, "so_far": m.so_far,
                     "changed": m.changed})
    choices = []
    for name, value in (measure.rule.get("where") or {}).items():
        column = measure.info.table.columns[name]
        if column.type == "choice":
            wanted = value if isinstance(value, list) else [value]
            choices += [c.label for c in column.choices if c.key in wanted]
    return {"key": measure.key, "anchor": _anchor(measure.key), "title": measure.title, "every": measure.every,
            "source": f"{module_title(measure.info.module.name)}, {measure.info.table.title}",
            "href": f"/t/{measure.info.name}", "choices": choices,
            "said": said and {"id": said["id"], "since": dates.long(said["since"], style),
                              "through": dates.long(said["through"], style),
                              "on": dates.long(daily.local_day(said["said_at"], daily.household_zone(conn)), style)},
            "since": since, "through": through, "error": errors.get(measure.key), "months": rows}


@outcome_pages.get("/outcomes")
def page(errors: dict | None = None, typed: dict | None = None, status: int = 200):
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    today, style = _today(), dates.household_style(conn)
    last = _last_month(request.args.get("to"), today)
    measures = outcomes.measures(registry)
    sections = [_section(conn, m, last, today, style, errors or {}, typed or {}) for m in measures]
    earlier = date(*calendars.shift(last.year, last.month, -outcomes.SHOWN), 1)
    later = None
    if last < today.replace(day=1):
        later = min(date(*calendars.shift(last.year, last.month, outcomes.SHOWN), 1), today.replace(day=1))
    notice = _notice(registry)
    return render_template("outcomes.html", sections=sections, notice=notice, short=dates.SHORT[style],
                           earlier=f"{earlier:%Y-%m}", later=later and f"{later:%Y-%m}",
                           to=request.args.get("to", "")), status


def _notice(registry: dict) -> dict | None:
    """The line after a press, with its Undo: Saved (Undo takes it back) or Taken back (Undo puts it back)."""
    done, key, row = request.args.get("done"), request.args.get("measure", ""), request.args.get("row", type=int)
    measure = outcomes.find(registry, key)
    if measure is None or row is None:
        return {"words": "That changed while you were looking at it. Nothing was saved."} if done == "stale" else None
    if done == "said":
        return {"words": f"Saved: {measure.title}. Months inside those dates are now counted.", "key": key,
                "row": row, "undo": "/outcomes/take-back", "label": "Undo"}
    if done == "taken":
        return {"words": f"Taken back: {measure.title}. Those months are not counted until you say so again.",
                "key": key, "row": row, "undo": "/outcomes/put-back", "label": "Undo"}
    if done == "undone":
        return {"words": f"Put back as it was: {measure.title}."}
    return None


def _measure() -> outcomes.Measure:
    found = outcomes.find(current_app.config["REGISTRY_FOR_REQUEST"](), request.form.get("measure", ""))
    if found is None:
        abort(404)
    return found


def _back(**args) -> str:
    to = request.form.get("to", "")
    return "/outcomes?" + urlencode({**({"to": to} if to else {}), **args}) + "#" + _anchor(args.get("measure", "top"))


@outcome_pages.post("/outcomes/say")
def say():
    """The household's own press: every entry is in from one date through another. Only a person on this page can
    say it; helpers have no address for it."""
    measure = _measure()
    conn, style = _conn(), dates.household_style(_conn())
    typed = (request.form.get("since", ""), request.form.get("through", ""))
    try:
        since, through = (dates.parse(text, style) for text in typed)
        row = outcomes.say(conn, measure.key, since, through, _today())
    except ValueError as problem:
        return page(errors={measure.key: str(problem)}, typed={measure.key: typed}, status=400)
    return redirect(_back(done="said", measure=measure.key, row=row), 303)


@outcome_pages.post("/outcomes/take-back")
def take_back():
    """Take back the statement that holds now. Its months read "not counted yet" again; the statement stays in
    history, and Undo puts it back."""
    measure = _measure()
    row = request.form.get("row", type=int)
    if row is None or not outcomes.take_back(_conn(), measure.key, row):
        return redirect(_back(done="stale"), 303)
    return redirect(_back(done="taken", measure=measure.key, row=row), 303)


@outcome_pages.post("/outcomes/put-back")
def put_back():
    """Undo Take back, only while nothing was said since."""
    measure = _measure()
    row = request.form.get("row", type=int)
    if row is None or not outcomes.put_back(_conn(), measure.key, row):
        return redirect(_back(done="stale"), 303)
    return redirect(_back(done="undone", measure=measure.key, row=row), 303)
