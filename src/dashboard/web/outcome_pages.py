"""Month by month (decision 0185): each declared count by month, a month's number only once the household said every entry is in through a date, with Take back and Undo; How worked out and a printable view (decision 0190); bars and a whole month against the one before (decision 0216)."""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import calendars, daily, dates, naming, outcomes
from dashboard.core.schema import target_table
from dashboard.web import charts, display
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
    found = outcomes.months(conn, measure, last, today)
    for m in found:
        if m.counted:
            words = measure.words(m.count)
        else:
            words = NOT_COUNTED
        rows.append({"key": f"{m.start:%Y-%m}", "name": _month_name(m.start), "counted": m.counted, "words": words,
                     "so_far": m.so_far, "notes": notes(m),
                     "how": f"/outcomes/{measure.key}/{m.start:%Y-%m}" if m.counted else None,
                     "waiting": m.waiting and waiting_words(m.waiting)})
    choices = _choices(measure)
    return {"key": measure.key, "anchor": _anchor(measure.key), "title": measure.title, "every": measure.every,
            "source": f"{module_title(measure.info.module.name)}, {measure.info.table.title}",
            "href": f"/t/{measure.info.name}", "choices": choices,
            "said": said and {"id": said["id"], "since": dates.long(said["since"], style),
                              "through": dates.long(said["through"], style),
                              "on": dates.long(daily.local_day(said["said_at"], daily.household_zone(conn)), style)},
            "since": since, "through": through, "error": errors.get(measure.key), "months": rows,
            "against": against_words(measure, found), "chart": _chart(measure, found)}


def against_words(measure: outcomes.Measure, found: list[outcomes.Month]) -> str:
    """Month against month (decision 0216): the newest whole counted month beside the one before, in counts only,
    never better or worse; until there are two in a row, what the baseline still needs."""
    pair = outcomes.against(found)
    if pair is None:
        have = outcomes.whole_counted(found)
        so_far = " You have one so far." if have == 1 else ""
        return ("Collecting your baseline: a month is set against the one before once two whole months in a row are "
                f"counted.{so_far}")
    month, before = _month_name(pair.month.start), _month_name(pair.before.start)
    now = measure.words(pair.month.count)
    if pair.difference == 0:
        return f"{month}: {now}, the same as {before}."
    more = "more" if pair.difference > 0 else "fewer"
    return f"{month}: {now}, {abs(pair.difference)} {more} than {before} ({measure.words(pair.before.count)})."


def _chart(measure: outcomes.Measure, found: list[outcomes.Month]):
    """The months as bars, oldest at the top (decision 0216): a counted month's bar and number, a month not counted
    an empty dashed box and its words, never a zero; each bar goes to its line in the list."""
    if not any(m.counted for m in found):
        return None
    anchor = _anchor(measure.key)
    bars = [charts.PeriodBar(f"{dates.MONTHS[m.start.month - 1][:3]} {m.start.year}", _month_name(m.start),
                             float(m.count) if m.counted else None,
                             measure.words(m.count) if m.counted else "not counted yet",
                             f"#{anchor}-{m.start:%Y-%m}", so_far=m.so_far and m.counted)
            for m in reversed(found)]
    return charts.period_chart(f"{anchor}-chart", "The same months as bars",
                               "One bar for each month counted; a month not counted yet has no bar.",
                               bars, "Entries", "", whole=True)


def _choices(measure: outcomes.Measure) -> list[str]:
    """The choice words a count is narrowed to, like ["Thrown away", "Expired"]."""
    choices = []
    for name, value in (measure.rule.get("where") or {}).items():
        column = measure.info.table.columns[name]
        if column.type == "choice":
            wanted = value if isinstance(value, list) else [value]
            choices += [c.label for c in column.choices if c.key in wanted]
    return choices


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def notes(m: outcomes.Month) -> list[str]:
    """What changed in a counted month after the household's word, in plain words, without judging it. A date moved
    in is one of the changes; a date moved out is said on its own, as it is no longer counted here (0190)."""
    if not m.counted:
        return []
    found = []
    if m.changed:
        words = f"{m.changed} added, changed or deleted after you said this"
        if m.moved_in:
            words += f" ({m.moved_in} moved here from another month)"
        found.append(words)
    if m.moved_out:
        found.append(f"{_plural(m.moved_out, 'entry', 'entries')} moved to another month after you said this")
    return found


def waiting_words(n: int) -> str:
    """Suggestions on Review that would fall in a month: said beside it, never counted (0190)."""
    return f"{n} suggestion{'' if n == 1 else 's'} waiting on Review {'is' if n == 1 else 'are'} not counted"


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


@outcome_pages.get("/outcomes/print")
def print_view():
    """A printable Month by month (decision 0190): the six months shown on the page, each count with what the
    household said, one page on A4 or Letter for the three counts, with no buttons printed."""
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    today, style = _today(), dates.household_style(conn)
    last = _last_month(request.args.get("to"), today)
    sections = [_section(conn, m, last, today, style, {}, {}) for m in outcomes.measures(registry)]
    first = date(*calendars.shift(last.year, last.month, -(outcomes.SHOWN - 1)), 1)
    return render_template("outcomes_print.html", sections=sections, to=request.args.get("to", ""),
                           period=f"{_month_name(first)} to {_month_name(last)}",
                           printed=dates.long(daily.today(conn).isoformat(), style))


def _what(conn, registry: dict, measure: outcomes.Measure, row: dict, style: str, choices: list[str]) -> str:
    """A short name for one entry on How worked out: the list's own record name when it has one, else its name
    column, else the record it belongs to, with the choice that made it count when there are several."""
    info = measure.info
    if info.table.record_name:
        return naming.record_name(conn, registry, info, row, style)
    column = display.name_column(info)
    if column is not None and column.required and row.get(column.name) not in (None, ""):
        return str(row[column.name])
    words = None
    for column in info.table.columns.values():
        if column.type == "link" and column.required and not column.sensitive and row.get(column.name):
            target = registry.get(target_table(info.module.name, column))
            if target is not None:
                found = conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (row[column.name],)).fetchone()
                if found is not None:
                    words = display.display_name(target, dict(found))
            break
    words = words or display.display_name(info, row)
    if len(choices) > 1:
        for name in (measure.rule.get("where") or {}):
            column = info.table.columns[name]
            if column.type == "choice":
                label = next((c.label for c in column.choices if c.key == row.get(name)), None)
                if label:
                    words += f": {label}"
    return words


@outcome_pages.get("/outcomes/<key>/<month>")
def how_worked_out(key: str, month: str):
    """How worked out (decision 0190): the entries that make one counted month's number, by the same rule as the
    count (accepted, not deleted, from a list that is not private), each with its date and a link to it. A month
    not counted yet lists nothing and says so."""
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    measure = outcomes.find(registry, key)
    try:
        year, number = (int(p) for p in month.split("-"))
        start = date(year, number, 1)
    except ValueError:
        abort(404)
    if measure is None:
        abort(404)
    today, style = _today(), dates.household_style(conn)
    end = outcomes.month_end(start)
    said = outcomes.current(conn, measure.key)
    counted = outcomes.covers(said, start, end)
    choices = _choices(measure)
    pending = outcomes.waiting(conn, measure).get(f"{start:%Y-%m}", 0)
    page_data = {"title": measure.title, "month": _month_name(start), "counted": counted, "key": measure.key,
                 "anchor": _anchor(measure.key), "to": f"{start:%Y-%m}",
                 "source": f"{module_title(measure.info.module.name)}, {measure.info.table.title}",
                 "href": f"/t/{measure.info.name}", "choices": choices,
                 "so_far": start <= today <= end, "not_counted": NOT_COUNTED,
                 "waiting": pending and waiting_words(pending), "entries": [], "moved_out": [], "deleted": []}
    if counted:
        when = measure.rule["when"]
        moves = outcomes.date_moves(conn, measure, said["said_at"])
        moved_in, moved_out = outcomes.moved(moves, start, end)
        changed = outcomes.changed_rows(conn, measure, start, end, said["said_at"])
        late = {r["id"] for r in changed}

        def shown(row, flag=None):
            return {"what": _what(conn, registry, measure, row, style, choices),
                    "date": dates.long(str(row[when])[:10], style) if row[when] else "No date",
                    "href": f"/t/{measure.info.name}/{row['id']}", "flag": flag}
        rows = outcomes.entries(conn, measure, start, end)
        page_data["entries"] = [shown(r, "Date moved here after you said this" if r["id"] in moved_in else
                                      "Added or changed after you said this" if r["id"] in late else None)
                                for r in rows]
        page_data["words"] = measure.words(len(rows))
        page_data["said"] = {"since": dates.long(said["since"], style), "through": dates.long(said["through"], style)}
        if moved_out:
            marks = ", ".join("?" for _ in moved_out)
            page_data["moved_out"] = [shown(dict(r), f"Now dated {dates.long(moves[r['id']][1], style)}"
                                            if moves[r["id"]][1] else "Its date was taken off") for r in
                                      conn.execute(f"SELECT * FROM {measure.info.name} WHERE id IN ({marks}) "
                                                   f"ORDER BY id", moved_out)]
        counted_ids = {r["id"] for r in rows}
        page_data["deleted"] = [shown(r) for r in changed if r["deleted_at"] and r["id"] not in counted_ids]
    return render_template("outcome_how.html", page=page_data)
