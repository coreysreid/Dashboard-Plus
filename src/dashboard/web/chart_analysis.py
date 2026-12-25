"""Compare two measures (decision 0215): choose two day-by-day measures, see the days lined up as dots and in a table, how they moved together at the same day and up to a week later, and the guardrails in words; one measure by day of the week (decision 0217) or by month of the year (decision 0282) and when it shifted (decision 0219) and which way it tended to go (decision 0269); links from a chart, and a note about a shift (decision 0220)."""
from __future__ import annotations

import math
from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import analysis, chart_notes, checklist, daily, db, dates, outcomes
from dashboard.web import charts, display
from dashboard.web.display import module_title

analysis_pages = Blueprint("analysis_pages", __name__)
RANGES = {"3m": ("The last 3 months", 91), "1y": ("The last year", 365), "all": ("All dates", None)}


def linked_change(conn, chosen: list[dict], today: date) -> tuple[date, dict] | None:
    """The latest shift in one of these measures that the household said may be related to a note, and its
    measure (decision 0234): the day the new period began. A Yes taken back does not count."""
    from dashboard.web.chart_noticed import said_related  # the household's own answers (decision 0224)
    found = None
    for items in said_related(conn).values():
        for item in items:
            value, _, day = item["shift"].rpartition("@")
            choice = next((c for c in chosen if c["value"] == value), None)
            if item["taken_back"] or choice is None:
                continue
            try:
                began = date.fromisoformat(day)
            except ValueError:
                continue
            if began <= today and (found is None or began > found[0]):
                found = (began, choice)
    return found


def period(conn, chosen: list[dict], range_key: str, today: date) -> tuple[str, dict, date, str]:
    """The date range a page uses: (key, the choices to offer, first day, words for it). After a Yes to "Could
    they be related?", the days since that shift can be looked at on their own (DESIGN 10.2, decision 0234)."""
    ranges = dict(RANGES)
    linked = linked_change(conn, chosen, today)
    words = {}
    if linked:
        when = dates.long(linked[0].isoformat(), dates.household_style(conn))
        ranges["since"] = (f"Since the change you linked to a note or entry ({when})", None)
        words["since"] = f"Since {when}, when the change you linked to a note or entry began"
    key = range_key if range_key in ranges else "1y"
    if key == "since":
        return key, ranges, linked[0], words["since"]
    days = ranges[key][1]
    return key, ranges, today - timedelta(days=days - 1) if days else date(1900, 1, 1), ranges[key][0]
MONTH_CAVEAT = ("This shows how the months of the year differed in your records. It can't say why: the weather, a "
                "change over the years, or who writes things down can all make one month look different.")
WEEK_CAVEAT = ("This shows how the days of the week differed in your records. It can't say why: a different routine "
               "on some days, who writes things down, or chance over a few weeks can all make one day look different.")
CAVEAT = ("This shows how the two moved together in your records. It can't tell whether one caused the other: two "
          "things that both changed slowly over the same months can line up without being linked.")


def _choices(conn, registry: dict) -> list[dict]:
    """Every measure for every record it is kept for, like "Biscuit: Food put out", in a fixed order."""
    found = []
    for measure in analysis.measures(registry):
        source = f"{module_title(measure.info.module.name)}, {measure.info.table.title}"
        subject_table = measure.subject_table
        if subject_table is None:
            found.append({"value": f"{measure.key}:", "measure": measure, "subject": None,
                          "label": f"{measure.title} ({source})", "name": measure.title})
            continue
        info = registry.get(subject_table)
        if info is None:
            continue
        for row in db.kept_rows(conn, f"SELECT * FROM {info.name} WHERE deleted_at IS NULL ORDER BY id"):  # once a page (0392)
            name = display.display_name(info, dict(row))
            found.append({"value": f"{measure.key}:{row['id']}", "measure": measure, "subject": row["id"],
                          "label": f"{name}: {measure.title} ({source})", "name": f"{name}: {measure.title}"})
    return found


def look_links(registry: dict, key: str, subject_id) -> list[dict]:
    """The links under a chart to the Analysis pages about its own measure (decision 0220), or none when Analysis
    does not offer it (private, health, money or a running total). `part` is the detail level's name for it (0379)."""
    if analysis.find(registry, key) is None:
        return []
    value = f"{key}:{'' if subject_id is None else int(subject_id)}"
    return [{"words": "Days of the week", "part": "patterns", "href": "/analysis/days-of-the-week?" + urlencode({"first": value})},
            {"words": "When it changed", "part": "trends", "href": "/analysis/when-it-changed?" + urlencode({"first": value})},
            {"words": "Going up or down", "part": "trends", "href": "/analysis/up-or-down?" + urlencode({"first": value})},
            {"words": "Compare with something else", "part": "side_by_side", "href": "/analysis?" + urlencode({"first": value})}]


def note_ask(registry: dict, choice: dict, day: date, style: str) -> dict | None:
    """"Add a note about" a day: the record's own note form with the record and day filled in (decision 0220), or
    None when the measure is not about one record or its record has no notes table."""
    if choice["subject"] is None:
        return None
    holders = chart_notes.tables_for(registry, choice["measure"].subject_table or "")
    link = chart_notes.add_link(registry, choice["measure"].subject_table or "", choice["subject"])
    if not holders or not link:
        return None
    return {"day": dates.show(day.isoformat(), style), "record": choice["name"].split(": ")[0],
            "href": link + "&" + urlencode({holders[0].table.chart_note["from"]: day.isoformat()})}


def near_notes(conn, registry: dict, choice: dict, day: date) -> list:
    """The household's notes on the measure's record within a week of a day (decision 0219)."""
    if not choice["measure"].subject_table or choice["subject"] is None:
        return []
    week = timedelta(days=7)
    return chart_notes.notes(conn, registry, choice["measure"].subject_table, choice["subject"],
                             (day - week).isoformat(), (day + week).isoformat())


def near_entries(conn, registry: dict, choice: dict, day: date) -> list:
    """The record's first entries, like a pet's first feeding of a new food, within a week of a day (decision 0268)."""
    if not choice["measure"].subject_table or choice["subject"] is None:
        return []
    week = timedelta(days=7)
    return chart_notes.entries(conn, registry, choice["measure"].subject_table, choice["subject"],
                               (day - week).isoformat(), (day + week).isoformat())


def near_words(record: str, note, style: str) -> str:
    """A note or first entry near a shift, as When it changed lists it: the day and the note's own words, or the
    program's words for the entry (decision 0268)."""
    when = _note_words(record, note, style).split(", as you asked")[0]
    return f"{when}: {record}'s {note.text}" if note.entry else f"{when}: “{note.text}”"


def _with_unit(name: str, unit: str) -> str:
    return f"{name} ({unit})" if unit else name


def _lag_words(days: int) -> str:
    return "the same day" if days == 0 else f"{days} day{'' if days == 1 else 's'} later"


def _p_words(lag: analysis.Lag) -> str:
    if lag.adjusted is None:
        return ""
    return "Clear after allowing for every lag tested" if lag.clear else "Could be chance"


def _note_words(record: str, note, style: str) -> str:
    """One note whose days the household asked to leave out, as the page lists it (decision 0218)."""
    when = (dates.show(note.start.isoformat(), style) if note.one_day else
            f"{dates.show(note.start.isoformat(), style)} to {dates.show(note.end.isoformat(), style)}")
    return f"{when}, as you asked in {record}'s note “{note.text}”"


def headline(first: str, second: str, lag: analysis.Lag | None, most: int, same: str | None = None) -> str:
    """The one sentence a household reads first: not enough days yet, nothing that changes, no clear association,
    or the direction and strength in words with the number beside them (decision 0385), always "tended to" and never a cause."""
    if lag is None and same:
        return (f"Nothing to compare yet: “{same}” was the same on every day it has. A day with nothing recorded is "
                f"left out, unless you say every entry is in for those dates.")
    if lag is None:
        short = analysis.MINIMUM_DAYS - most
        return (f"Not enough days to compare yet: {most} day{'' if most == 1 else 's'} {'has' if most == 1 else 'have'} "
                f"both. At least {analysis.MINIMUM_DAYS} are needed, so {short} more.")
    if not lag.clear:
        return (f"No clear association between {first} and {second} over {len(lag.pairs)} days: they did not move "
                f"together more than chance would allow (correlation {analysis.number_words(lag.rho)}).")
    way = "higher" if lag.rho > 0 else "lower"
    when = "on the same day" if lag.days == 0 else _lag_words(lag.days)
    return (f"When {first} was higher, {second} tended to be {way} {when}: a {analysis.strength(lag.rho)} "
            f"association (correlation {analysis.number_words(lag.rho)}) over {len(lag.pairs)} days.")


def _side(conn, which: str, choice: dict, part: analysis.Series, style: str, today: date, error: str | None,
          typed: tuple[str, str] | None) -> dict | None:
    """For a measure counted from a list's entries: what the household said about every entry being in, and the
    form to say it, so an empty day inside those dates counts as 0. A reading is never filled in."""
    measure = choice["measure"]
    if measure.kind != "bars":
        return None
    said = outcomes.current(conn, analysis.complete_key(measure, choice["subject"]))
    last = today - timedelta(days=1)
    since, through = typed or (dates.show(said["since"] if said else (last - timedelta(days=89)).isoformat(), style),
                               dates.show(said["through"] if said else last.isoformat(), style))
    return {"which": which, "name": choice["name"], "every": f"every {measure.rule['entry'][0]}",
            "zero_days": part.zero_days, "error": error, "since": since, "through": through,
            "said": said and {"id": said["id"], "since": dates.long(said["since"], style),
                              "through": dates.long(said["through"], style),
                              "on": dates.long(daily.local_day(said["said_at"], daily.household_zone(conn)), style)}}


def view(conn, registry: dict, first_value: str, second_value: str, range_key: str, today: date,
         error: tuple[str, str] | None = None, typed: tuple[str, str] | None = None) -> dict:
    """Everything the page shows for one choice of two measures and a date range. `error` is a refused "every entry
    is in" for one side ("first" or "second"), shown beside its form with what was `typed`."""
    choices = _choices(conn, registry)
    by_value = {c["value"]: c for c in choices}
    result = {"choices": choices, "first": first_value, "second": second_value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "1y", "error": None, "chosen": False}
    if not first_value and not second_value:
        return result
    if first_value in by_value and not second_value:  # from a chart (decision 0220): the second is theirs to choose
        return result
    first, second = by_value.get(first_value), by_value.get(second_value)
    if first is None or second is None:
        result["error"] = "Choose two things to compare from the lists."
        return result
    if first_value == second_value:
        result["error"] = "Choose two different things: the same measure always moves with itself."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [first, second], range_key, today)
    said = [outcomes.current(conn, analysis.complete_key(c["measure"], c["subject"])) for c in (first, second)]
    skips = [analysis.skipped_notes(conn, registry, c["measure"], c["subject"], start, today) for c in (first, second)]
    one = analysis.series(conn, first["measure"], first["subject"], start, today, said[0], skips[0][1])
    two = analysis.series(conn, second["measure"], second["subject"], start, today, said[1], skips[1][1])
    found = analysis.lags(one, two)
    chosen = analysis.best(found)
    same = next((c["name"] for c, part in ((first, one), (second, two))
                 if len(part.values) >= analysis.MINIMUM_DAYS and len(set(part.values.values())) == 1), None)
    first_name, second_name = _with_unit(first["name"], one.unit), _with_unit(second["name"], two.unit)
    most = max(len(lag.pairs) for lag in found)
    tested = [lag for lag in found if lag.tested]
    lag_rows = [{"words": _lag_words(lag.days), "pairs": len(lag.pairs),
                 "rho": None if lag.rho is None else f"{lag.rho:+.2f}",
                 "r": None if lag.r is None else f"{lag.r:+.2f}", "p": _p_words(lag),
                 "shown": chosen is not None and lag.days == chosen.days} for lag in found]
    left_out = []
    style = dates.household_style(conn)
    done = set()
    for choice, (notes, _) in ((first, skips[0]), (second, skips[1])):
        for note in notes:
            if (note.table, note.id) not in done:
                done.add((note.table, note.id))
                left_out.append(_note_words(choice["name"].split(": ")[0], note, style))
    for name, part in ((first["name"], one), (second["name"], two)):
        if part.other_units:
            left_out.append(f"{name}: {part.other_units} in another unit, not {part.unit}, and their days "
                            f"(never converted)")
        if part.no_amount:
            left_out.append(f"{name}: {part.no_amount} with no amount, and their days")
    result.update({"chosen": True, "first_name": first_name, "second_name": second_name, "same": same,
                   "headline": headline(f"“{first['name']}”", f"“{second['name']}”", chosen, most, same),
                   "sides": [side for side in (
                       _side(conn, "first", first, one, style, today, error and error[0] == "first" and error[1],
                             typed if error and error[0] == "first" else None),
                       _side(conn, "second", second, two, style, today, error and error[0] == "second" and error[1],
                             typed if error and error[0] == "second" else None)) if side],
                   "first_days": len(one.values), "second_days": len(two.values), "lags": lag_rows,
                   "tested": len(tested), "left_out": left_out, "caveat": CAVEAT,
                   "minimum": analysis.MINIMUM_DAYS, "period": period_words})
    if chosen is not None:
        chart_id = "analysis-pairs"
        rows, points = [], []
        for n, (day_one, x, day_two, y) in enumerate(chosen.pairs, start=1):
            when = dates.show(day_one.isoformat(), style)
            later = dates.show(day_two.isoformat(), style)
            text = (f"{when}: {charts.number_text(x)} {one.unit}; "
                    f"{'' if chosen.days == 0 else later + ': '}{charts.number_text(y)} {two.unit}").strip()
            rows.append({"id": f"{chart_id}-row-{n}", "first_day": when, "x": charts.number_text(x),
                         "second_day": later, "y": charts.number_text(y)})
            points.append(charts.Point(x, y, text, f"#{chart_id}-row-{n}"))
        description = (f"{len(points)} days, each a dot: {first_name} across, {second_name} up, the second "
                       f"{_lag_words(chosen.days)}. The same days are in the table below.")
        result.update({"chart_id": chart_id, "rows": rows, "lag_words": _lag_words(chosen.days),
                       "same_day": chosen.days == 0,
                       "chart": charts.scatter_chart(chart_id, f"{first_name} and {second_name}", description,
                                                     points, first_name, second_name)})
    return result


@analysis_pages.get("/analysis")
def page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = view(conn, registry, request.args.get("first", ""), request.args.get("second", ""),
                 request.args.get("range", "1y"), current_app.config["TODAY"]())
    shown["notice"] = notice(shown)
    return render_template("analysis.html", page=shown), 400 if shown["error"] else 200


def _form_choice(registry: dict) -> tuple[dict, dict]:
    """The side a press is about and its choice, from the hidden fields; 404 for anything not on the page."""
    conn = current_app.config["CONNECT"]()
    which = request.form.get("which", "")
    if which not in ("first", "second"):
        abort(404)
    choice = next((c for c in _choices(conn, registry) if c["value"] == request.form.get(which, "")), None)
    if choice is None or choice["measure"].kind != "bars":
        abort(404)
    chosen = {"first": request.form.get("first", ""), "second": request.form.get("second", ""),
              "range": request.form.get("range", "1y") if request.form.get("range") in (*RANGES, "since") else "1y"}
    if request.form.get("look") in ONE_MEASURE:  # pressed on a page about one measure: go back there
        chosen = {"look": request.form["look"], "first": chosen["first"], "range": chosen["range"]}
    return choice, chosen


ONE_MEASURE = {"week": ("/analysis/days-of-the-week", "analysis_week.html"),
               "month": ("/analysis/months-of-the-year", "analysis_month.html"),
               "change": ("/analysis/when-it-changed", "analysis_change.html"),
               "trend": ("/analysis/up-or-down", "analysis_trend.html")}


def _back(chosen: dict, **args) -> str:
    if chosen.get("look") in ONE_MEASURE:
        rest = {k: v for k, v in chosen.items() if k != "look"}
        return ONE_MEASURE[chosen["look"]][0] + "?" + urlencode({**rest, **args}) + "#analysis-headline"
    return "/analysis?" + urlencode({**chosen, **args}) + "#analysis-headline"


@analysis_pages.post("/analysis/say")
def say():
    """The household's own press: every entry of one measure is in from one date through another, so an empty day
    inside them counts as 0. Only a person on this page can say it; helpers have no address for it."""
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    choice, chosen = _form_choice(registry)
    conn = current_app.config["CONNECT"]()
    style, today = dates.household_style(conn), current_app.config["TODAY"]()
    typed = (request.form.get("since", ""), request.form.get("through", ""))
    try:
        since, through = (dates.parse(text, style) for text in typed)
        row = outcomes.say(conn, analysis.complete_key(choice["measure"], choice["subject"]), since, through, today)
    except ValueError as problem:
        if chosen.get("look") in ONE_MEASURE:
            shown = ONE_MEASURE_VIEWS[chosen["look"]](
                conn, registry, chosen["first"], chosen["range"], today, str(problem), typed)
            return render_template(ONE_MEASURE[chosen["look"]][1], page=shown), 400
        shown = view(conn, registry, chosen["first"], chosen["second"], chosen["range"], today,
                     (request.form["which"], str(problem)), typed)
        return render_template("analysis.html", page=shown), 400
    return redirect(_back(chosen, done="said", which=request.form["which"], row=row), 303)


@analysis_pages.post("/analysis/take-back")
def take_back():
    """Take back what holds now: empty days are left out again. Kept in history; Undo puts it back."""
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    choice, chosen = _form_choice(registry)
    row = request.form.get("row", type=int)
    key = analysis.complete_key(choice["measure"], choice["subject"])
    if row is None or not outcomes.take_back(current_app.config["CONNECT"](), key, row):
        return redirect(_back(chosen, done="stale"), 303)
    return redirect(_back(chosen, done="taken", which=request.form["which"], row=row), 303)


@analysis_pages.post("/analysis/put-back")
def put_back():
    """Undo Take back, only while nothing was said since."""
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    choice, chosen = _form_choice(registry)
    row = request.form.get("row", type=int)
    key = analysis.complete_key(choice["measure"], choice["subject"])
    if row is None or not outcomes.put_back(current_app.config["CONNECT"](), key, row):
        return redirect(_back(chosen, done="stale"), 303)
    return redirect(_back(chosen, done="undone", which=request.form["which"], row=row), 303)


def notice(page: dict) -> dict | None:
    """The line after a press, with Undo after a take back."""
    done, which, row = request.args.get("done"), request.args.get("which"), request.args.get("row", type=int)
    if done == "stale":
        return {"words": "That changed while you were looking at it. Nothing was saved."}
    side = next((s for s in page.get("sides", []) if s["which"] == which), None)
    if side is None or row is None:
        return None
    if done == "said":
        return {"words": f"Saved: empty days for {side['name']} inside those dates now count as 0."}
    if done == "taken":
        return {"words": f"Taken back: empty days for {side['name']} are left out again.", "which": which,
                "row": row, "undo": "/analysis/put-back"}
    if done == "undone":
        return {"words": f"Put back: empty days for {side['name']} inside those dates count as 0 again."}
    return None


# ---- one measure by day of the week (decision 0217) ------------------------------------------------------------

def week_headline(name: str, found: analysis.ByWeekday, unit: str, same: bool) -> str:
    """The first sentence: not enough days on some day of the week yet, nothing that changes, no clear difference,
    or which day of the week was highest and lowest on average, always "tended to" and never a reason."""
    if found.short or found.days < analysis.MINIMUM_DAYS:
        short = ", ".join(f"{w.name} has {len(w.values)}" for w in found.short)
        return (f"Not enough days to compare the days of the week yet: each needs at least "
                f"{analysis.WEEKDAY_MINIMUM} days with a value" + (f", and {short}." if short else "."))
    if same:
        return (f"Nothing to compare yet: {name} was the same on every day it has. A day with nothing recorded is "
                f"left out, unless you say every entry is in for those dates.")
    if not found.clear:
        return (f"No clear difference between the days of the week for {name} over {found.days} days: the averages "
                f"below could be chance.")
    high = max(found.weekdays, key=lambda w: w.mean)
    low = min(found.weekdays, key=lambda w: w.mean)
    say = lambda w: f"{w.name}s ({charts.number_text(round(w.mean, 1))}{' ' + unit if unit else ''})"  # noqa: E731
    return (f"{name} tended to differ by day of the week over {found.days} days: highest on average on {say(high)} "
            f"and lowest on {say(low)}.")


def week_view(conn, registry: dict, value: str, range_key: str, today: date, error: str | None = None,
              typed: tuple[str, str] | None = None) -> dict:
    """Everything Days of the week shows for one measure and a date range. `error` is a refused "every entry is
    in", shown beside its form with what was `typed`."""
    choices = _choices(conn, registry)
    result = {"choices": choices, "first": value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "1y", "error": None, "chosen": False}
    if not value:
        return result
    choice = next((c for c in choices if c["value"] == value), None)
    if choice is None:
        result["error"] = "Choose something to look at from the list."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [choice], range_key, today)
    said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
    notes, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
    part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
    found = analysis.by_weekday(part, checklist.week_start(conn))
    enough = not found.short and found.days >= analysis.MINIMUM_DAYS
    same = enough and len(set(part.values.values())) == 1
    name = _with_unit(choice["name"], part.unit)
    style = dates.household_style(conn)
    unit = part.unit
    rows = []
    for w in found.weekdays:
        rows.append({"id": f"analysis-week-{w.name.lower()}", "name": w.name, "days": len(w.values),
                     "mean": charts.number_text(round(w.mean, 2)) if enough else None,
                     "median": charts.number_text(round(w.median, 2)) if enough else None,
                     "low": charts.number_text(min(w.values)) if enough else None,
                     "high": charts.number_text(max(w.values)) if enough else None})
    left_out = [_note_words(choice["name"].split(": ")[0], note, style) for note in notes]
    if part.other_units:
        left_out.append(f"{part.other_units} in another unit, not {part.unit}, and their days (never converted)")
    if part.no_amount:
        left_out.append(f"{part.no_amount} with no amount, and their days")
    result.update({"chosen": True, "name": name, "unit": unit, "rows": rows, "enough": enough,
                   "headline": week_headline(f"“{choice['name']}”", found, unit, same),
                   "days": found.days, "minimum": analysis.WEEKDAY_MINIMUM, "period": period_words,
                   "tested": found.tested, "clear": found.clear, "left_out": left_out, "caveat": WEEK_CAVEAT,
                   "sides": [side for side in (_side(conn, "first", choice, part, style, today, error, typed),) if side]})
    if enough:
        chart_id = "analysis-week"
        bars = [charts.PeriodBar(w.name[:3], w.name, w.mean,
                                 f"{charts.number_text(round(w.mean, 1))}{' ' + unit if unit else ''} on average",
                                 f"#analysis-week-{w.name.lower()}") for w in found.weekdays]
        description = (f"One bar for each day of the week: the average of {name} over the {found.days} days with a "
                       f"value. The same averages are in the table below.")
        result["chart"] = charts.period_chart(chart_id, f"{name} by day of the week", description, bars,
                                              f"Average {unit}".strip(), "")
    return result


@analysis_pages.get("/analysis/days-of-the-week")
def week_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = week_view(conn, registry, request.args.get("first", ""), request.args.get("range", "1y"),
                      current_app.config["TODAY"]())
    shown["notice"] = notice(shown)
    return render_template("analysis_week.html", page=shown), 400 if shown["error"] else 200


# ---- one measure by month of the year (decision 0282) ----------------------------------------------------------

def month_headline(name: str, found: analysis.ByMonthOfYear, unit: str, same: bool) -> str:
    """The first sentence: not enough days or years in some month yet, nothing that changes, no clear difference,
    or which month of the year was highest and lowest on average, always "tended to" and never a reason."""
    if found.short or found.days < analysis.MINIMUM_DAYS:
        short = len(found.short)
        return (f"Not enough days to compare the months of the year yet: each month needs at least "
                f"{analysis.MONTH_MINIMUM} days with a value, from at least {analysis.MONTH_YEARS} different years, "
                f"and {short} month{'' if short == 1 else 's'} {'does' if short == 1 else 'do'} not have them.")
    if same:
        return (f"Nothing to compare yet: {name} was the same on every day it has. A day with nothing recorded is "
                f"left out, unless you say every entry is in for those dates.")
    if not found.clear:
        return (f"No clear difference between the months of the year for {name} over {found.days} days: the "
                f"averages below could be chance.")
    high = max(found.months, key=lambda m: m.mean)
    low = min(found.months, key=lambda m: m.mean)
    say = lambda m: f"{m.name} ({charts.number_text(round(m.mean, 1))}{' ' + unit if unit else ''})"  # noqa: E731
    return (f"{name} tended to differ by month of the year over {found.days} days: highest on average in "
            f"{say(high)} and lowest in {say(low)}.")


def month_view(conn, registry: dict, value: str, range_key: str, today: date, error: str | None = None,
               typed: tuple[str, str] | None = None) -> dict:
    """Everything Months of the year shows for one measure, over all dates unless another range is chosen. `error`
    is a refused "every entry is in", shown beside its form with what was `typed`."""
    choices = _choices(conn, registry)
    range_key = range_key or "all"
    result = {"choices": choices, "first": value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "all", "error": None, "chosen": False}
    if not value:
        return result
    choice = next((c for c in choices if c["value"] == value), None)
    if choice is None:
        result["error"] = "Choose something to look at from the list."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [choice], range_key, today)
    said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
    notes, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
    part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
    found = analysis.by_month_of_year(part)
    enough = not found.short and found.days >= analysis.MINIMUM_DAYS
    same = enough and len(set(part.values.values())) == 1
    name = _with_unit(choice["name"], part.unit)
    style, unit = dates.household_style(conn), part.unit
    rows = [{"id": f"analysis-month-{m.name.lower()}", "name": m.name, "days": len(m.values), "years": len(m.years),
             "mean": charts.number_text(round(m.mean, 2)) if enough else None,
             "median": charts.number_text(round(m.median, 2)) if enough else None,
             "low": charts.number_text(min(m.values)) if enough else None,
             "high": charts.number_text(max(m.values)) if enough else None} for m in found.months]
    left_out = [_note_words(choice["name"].split(": ")[0], note, style) for note in notes]
    if part.other_units:
        left_out.append(f"{part.other_units} in another unit, not {part.unit}, and their days (never converted)")
    if part.no_amount:
        left_out.append(f"{part.no_amount} with no amount, and their days")
    result.update({"chosen": True, "name": name, "unit": unit, "rows": rows, "enough": enough,
                   "headline": month_headline(f"“{choice['name']}”", found, unit, same),
                   "days": found.days, "minimum": analysis.MONTH_MINIMUM, "years": analysis.MONTH_YEARS,
                   "period": period_words, "tested": found.tested, "clear": found.clear, "left_out": left_out,
                   "caveat": MONTH_CAVEAT,
                   "sides": [side for side in (_side(conn, "first", choice, part, style, today, error, typed),) if side]})
    if enough:
        bars = [charts.PeriodBar(m.name[:3], m.name, m.mean,
                                 f"{charts.number_text(round(m.mean, 1))}{' ' + unit if unit else ''} on average",
                                 f"#analysis-month-{m.name.lower()}") for m in found.months]
        description = (f"One bar for each month of the year: the average of {name} over the {found.days} days with "
                       f"a value, every year together. The same averages are in the table below.")
        result["chart"] = charts.period_chart("analysis-month", f"{name} by month of the year", description, bars,
                                              f"Average {unit}".strip(), "")
    return result


@analysis_pages.get("/analysis/months-of-the-year")
def month_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = month_view(conn, registry, request.args.get("first", ""), request.args.get("range", "all"),
                       current_app.config["TODAY"]())
    shown["notice"] = notice(shown)
    return render_template("analysis_month.html", page=shown), 400 if shown["error"] else 200


# ---- when one measure shifted (decision 0219) ------------------------------------------------------------------

CHANGE_CAVEAT = ("This finds the one day where the level shifted most in your records. It can't say why: a new routine, "
                 "who writes things down, or a slow drift can all look like a shift.")


def change_headline(name: str, found: analysis.Change | None, days: int, unit: str, style: str) -> str:
    """The first sentence: not enough days yet, nothing that changes, no clear shift, or the day it shifted with the
    middle value on each side, always "around" and never a reason."""
    if days < analysis.MINIMUM_DAYS:
        return (f"Not enough days to look for a shift yet: {days} day{'' if days == 1 else 's'} "
                f"{'has' if days == 1 else 'have'} a value. At least {analysis.MINIMUM_DAYS} are needed, so "
                f"{analysis.MINIMUM_DAYS - days} more.")
    if found is None:
        return (f"Nothing to compare yet: {name} was the same on every day it has. A day with nothing recorded is "
                f"left out, unless you say every entry is in for those dates.")
    if not found.clear:
        return f"No clear shift in {name} over {days} days: it moved up and down without settling at a new level."
    each = lambda values: charts.number_text(round(analysis.Weekday(0, values).median, 1))  # noqa: E731
    unit_words = f" {unit}" if unit else ""
    return (f"{name} shifted {'up' if found.up else 'down'} around {dates.long(found.day.isoformat(), style)}: "
            f"a middle value of {each(found.before)}{unit_words} over {len(found.before)} days before, and "
            f"{each(found.after)}{unit_words} over {len(found.after)} days from then.")


def by_month(part: analysis.Series, unit: str, prefix: str, marked: date | None = None) -> tuple[list, list]:
    """Each month with a value, as table rows and bars: its days and its average a day; `marked` is the month a
    shift was found in, if any."""
    months: dict[date, list[float]] = {}
    for day, amount in sorted(part.values.items()):
        months.setdefault(day.replace(day=1), []).append(amount)
    rows, bars = [], []
    for month, values in sorted(months.items()):
        average = sum(values) / len(values)
        anchor = f"{prefix}-{month:%Y-%m}"
        text = f"{charts.number_text(round(average, 1))}{' ' + unit if unit else ''} a day on average"
        rows.append({"id": anchor, "month": f"{month:%B %Y}", "days": len(values),
                     "mean": charts.number_text(round(average, 2)), "shift": month == marked})
        bars.append(charts.PeriodBar(f"{month:%b %Y}", f"{month:%B %Y}", average, text, f"#{anchor}"))
    return rows, bars


def change_view(conn, registry: dict, value: str, range_key: str, today: date, error: str | None = None,
                typed: tuple[str, str] | None = None) -> dict:
    """Everything When it changed shows for one measure and a date range: the sentence, the months as bars and in a
    table, and the household's notes within a week of the shift."""
    choices = _choices(conn, registry)
    result = {"choices": choices, "first": value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "1y", "error": None, "chosen": False}
    if not value:
        return result
    choice = next((c for c in choices if c["value"] == value), None)
    if choice is None:
        result["error"] = "Choose something to look at from the list."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [choice], range_key, today)
    said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
    skipped, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
    part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
    found = analysis.change_point(part)
    style = dates.household_style(conn)
    name, unit = _with_unit(choice["name"], part.unit), part.unit
    left_out = [_note_words(choice["name"].split(": ")[0], note, style) for note in skipped]
    if part.other_units:
        left_out.append(f"{part.other_units} in another unit, not {part.unit}, and their days (never converted)")
    if part.no_amount:
        left_out.append(f"{part.no_amount} with no amount, and their days")
    shift = found.day.replace(day=1) if found is not None and found.clear else None
    rows, bars = by_month(part, unit, "analysis-change", shift)
    near, entries = [], False
    if found is not None and found.clear:
        from dashboard.web.chart_noticed import related_yes  # the household's own answers (decision 0224)
        said = related_yes(conn, f"{choice['value']}@{found.day.isoformat()}")
        for note in near_notes(conn, registry, choice, found.day) + near_entries(conn, registry, choice, found.day):
            entries = entries or note.entry
            near.append(near_words(choice["name"].split(": ")[0], note, style)
                        + (" (you said they may be related)" if f"{note.table}:{note.id}" in said else ""))
    linked = linked_change(conn, [choice], today) if near else None
    since = (f"/analysis/days-of-the-week?{urlencode({'first': choice['value'], 'range': 'since'})}"
             if linked and linked[0] == found.day and result["range"] != "since" else None)
    # a clear shift with no note near it: offer a note on that day, never a reason (decision 0220)
    ask = note_ask(registry, choice, found.day, style) if found is not None and found.clear and not near else None
    result.update({"chosen": True, "name": name, "unit": unit, "rows": rows, "days": len(part.values),
                   "headline": change_headline(f"“{choice['name']}”", found, len(part.values), unit, style),
                   "clear": bool(found and found.clear), "near": near, "near_entries": entries, "ask": ask,
                   "since": since, "left_out": left_out,
                   "caveat": CHANGE_CAVEAT, "period": period_words, "minimum": analysis.MINIMUM_DAYS,
                   "side": analysis.CHANGE_SIDE_MINIMUM,
                   "sides": [side for side in (_side(conn, "first", choice, part, style, today, error, typed),) if side]})
    if len(part.values) >= analysis.MINIMUM_DAYS and bars:
        description = (f"One bar for each month: the average a day of {name} over the days with a value"
                       + (f"; the shift was found in {found.day:%B %Y}" if shift else "")
                       + ". The same months are in the table below.")
        result["chart"] = charts.period_chart("analysis-change", f"{name} by month", description, bars,
                                              f"Average {unit} a day".replace("  ", " "), "")
    return result


@analysis_pages.get("/analysis/when-it-changed")
def change_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = change_view(conn, registry, request.args.get("first", ""), request.args.get("range", "1y"),
                        current_app.config["TODAY"]())
    shown["notice"] = notice(shown)
    return render_template("analysis_change.html", page=shown), 400 if shown["error"] else 200


# ---- which way one measure tended to go (decision 0269) --------------------------------------------------------

TREND_CAVEAT = ("This says which way your records tended to go over these dates. It can't say why, or that it will "
                "carry on: a change in who writes things down, one shift in level, or days next to each other being "
                "alike can all look like a steady rise or fall.")


def about(value: float) -> str:
    """A number to about three significant figures, for a rate or a value along the trend line."""
    if value == 0:
        return "0"
    digits = max(0, min(4, 2 - math.floor(math.log10(abs(value)))))
    text = f"{value:.{digits}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("", "-0") else text


def trend_headline(name: str, found: analysis.Trend | None, days: int, unit: str) -> str:
    """The first sentence: not enough days yet, not long enough, nothing that changes, no clear direction, or which
    way it tended to go, about how fast and along the trend line from what to what, never a reason."""
    if days < analysis.MINIMUM_DAYS:
        return (f"Not enough days to look for a direction yet: {days} day{'' if days == 1 else 's'} "
                f"{'has' if days == 1 else 'have'} a value. At least {analysis.MINIMUM_DAYS} are needed, so "
                f"{analysis.MINIMUM_DAYS - days} more.")
    if found is None:
        return (f"Nothing to compare yet: {name} was the same on every day it has. A day with nothing recorded is "
                f"left out, unless you say every entry is in for those dates.")
    if found.span < analysis.TREND_SPAN_MINIMUM:
        return (f"Not long enough to look for a direction yet: the days with a value cover {found.span} days from "
                f"first to last, and at least {analysis.TREND_SPAN_MINIMUM} are needed.")
    if not found.clear:
        return (f"No clear direction in {name} over {found.days} days: it went up and down without tending one "
                f"way.")
    return f"{name} tended to go {trend_words(found, unit)}"


def trend_words(found: analysis.Trend, unit: str, over: bool = True) -> str:
    """"down across 64 days with a value: about 0.12 kg a month, from about 4.6 kg to about 4.35 kg along the trend
    line." A rate a month once the days cover 60 or more, otherwise a week."""
    unit_words = f" {unit}" if unit else ""
    month = found.span >= 60
    rate = abs(found.per_day) * (30 if month else 7)
    return (f"{'up' if found.up else 'down'}{f' across {found.days} days with a value' if over else ''}: about "
            f"{about(rate)}{unit_words} a {'month' if month else 'week'}, from about {about(found.start)}{unit_words} "
            f"to about {about(found.end)}{unit_words} along the trend line.")


def chart_trend(conn, registry: dict, key: str, subject_id, first: date, last: date, range_key: str) -> dict | None:
    """The direction under a chart (decision 0255): the same test as Going up or down over the days the chart
    shows, said only when it is clear, with a link to that page. None when Analysis does not offer the measure,
    there are too few days, or no clear direction."""
    measure = analysis.find(registry, key)
    if measure is None or last < first:
        return None
    _, skip = analysis.skipped_notes(conn, registry, measure, subject_id, first, last)
    part = analysis.series(conn, measure, subject_id, first, last, None, skip)
    found = analysis.trend(part)
    if found is None or not found.clear:
        return None
    value = f"{key}:{'' if subject_id is None else int(subject_id)}"
    words = trend_words(found, part.unit, over=False)
    return {"words": f"Across the {found.days} days with a reading here, it tended to go {words}",
            "href": "/analysis/up-or-down?" + urlencode({"first": value,
                                                          "range": range_key if range_key in RANGES else "all"})}


def trend_view(conn, registry: dict, value: str, range_key: str, today: date, error: str | None = None,
               typed: tuple[str, str] | None = None) -> dict:
    """Everything Going up or down shows for one measure and a date range: the sentence, the months as bars and in a
    table, and the guardrails in words."""
    choices = _choices(conn, registry)
    result = {"choices": choices, "first": value, "ranges": RANGES,
              "range": range_key if range_key in RANGES else "1y", "error": None, "chosen": False}
    if not value:
        return result
    choice = next((c for c in choices if c["value"] == value), None)
    if choice is None:
        result["error"] = "Choose something to look at from the list."
        return result
    result["range"], result["ranges"], start, period_words = period(conn, [choice], range_key, today)
    said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
    skipped, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
    part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
    found = analysis.trend(part)
    style = dates.household_style(conn)
    name, unit = _with_unit(choice["name"], part.unit), part.unit
    left_out = [_note_words(choice["name"].split(": ")[0], note, style) for note in skipped]
    if part.other_units:
        left_out.append(f"{part.other_units} in another unit, not {part.unit}, and their days (never converted)")
    if part.no_amount:
        left_out.append(f"{part.no_amount} with no amount, and their days")
    rows, bars = by_month(part, unit, "analysis-trend")
    change = "/analysis/when-it-changed?" + urlencode({"first": choice["value"], "range": result["range"]})
    result.update({"chosen": True, "name": name, "unit": unit, "rows": rows, "days": len(part.values),
                   "headline": trend_headline(f"“{choice['name']}”", found, len(part.values), unit),
                   "clear": bool(found and found.clear), "change": change, "left_out": left_out,
                   "caveat": TREND_CAVEAT, "period": period_words, "minimum": analysis.MINIMUM_DAYS,
                   "span": analysis.TREND_SPAN_MINIMUM,
                   "sides": [side for side in (_side(conn, "first", choice, part, style, today, error, typed),) if side]})
    if len(part.values) >= analysis.MINIMUM_DAYS and bars:
        description = (f"One bar for each month: the average a day of {name} over the days with a value. The same "
                       f"months are in the table below.")
        result["chart"] = charts.period_chart("analysis-trend", f"{name} by month", description, bars,
                                              f"Average {unit} a day".replace("  ", " "), "")
    return result


@analysis_pages.get("/analysis/up-or-down")
def trend_page():
    conn = current_app.config["CONNECT"]()
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    shown = trend_view(conn, registry, request.args.get("first", ""), request.args.get("range", "1y"),
                       current_app.config["TODAY"]())
    shown["notice"] = notice(shown)
    return render_template("analysis_trend.html", page=shown), 400 if shown["error"] else 200


ONE_MEASURE_VIEWS = {"week": week_view, "month": month_view, "change": change_view, "trend": trend_view}

from dashboard.web import chart_scatter  # noqa: E402,F401  (Scatter plot, decision 0339: adds its page to this blueprint)
