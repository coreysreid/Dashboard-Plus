"""Fuel and distance (decision 0197): a vehicle's fuel put in and the distance between its odometer readings month by month, fuel economy in the household's chosen unit (decision 0322), three charts on one month axis with the same months in a table, a month checked complete by a person, the household's units converted exactly, and "Not enough to compare yet" otherwise."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urlencode

from flask import Blueprint, abort, redirect, render_template, request

from dashboard.core import compare_months as compare, dates, records
from dashboard.web import charts, display
from dashboard.web.bar_compare_pages import _fill
from dashboard.web.bar_pages import _store, today_for

compare_month_pages = Blueprint("compare_month_pages", __name__)

SPAN_WORDS = {6: "Half a year", 12: "A year"}
VOLUME_WORDS = {"litres": ("L", "litre", "litres"), "us_gallons": ("US gal", "US gallon", "US gallons"),
                "uk_gallons": ("UK gal", "UK gallon", "UK gallons")}
DISTANCE_WORDS = {"km": ("km", "km", "km"), "mi": ("mi", "mile", "miles")}
NOT_YET = "Not enough to compare yet"
USED_WORDS = {
    compare.NONE: "No: no fuel entries",
    compare.SO_FAR: "No: this month is still going on",
    compare.WAITING: "No: waiting on Review",
    compare.UNCHECKED: "Partial — not compared",
    compare.CHANGED: "No: changed since it was checked",
    compare.UNMEASURED: "No: an entry has no amount",
    compare.FEW_READINGS: f"{NOT_YET}: it needs two odometer readings in the month",
    compare.NOT_UP: f"{NOT_YET}: the last reading is not higher than the first",
    compare.NOTHING_BETWEEN: f"{NOT_YET}: no fuel put in between the first and last reading",
}
DONE_WORDS = {"checked": "Checked as complete: {month}. It can now be compared.",
              "unchecked": "Taken back: {month} is no longer checked as complete, so it is not compared."}


def month_rules(registry: dict, subject=None) -> list:
    """Every table with a month-by-month `compare` whose parts are switched on, or only those about `subject`."""
    found = []
    for info in registry.values():
        got = compare.parts(registry, info)
        if got is not None and (subject is None or compare.subject_table(info, got[1]) == subject.name):
            found.append(info)
    return found


def _find(registry: dict, table: str, key: str):
    return next((info for info in month_rules(registry)
                 if info.name == table and info.table.compare["key"] == key), None)


def _link(info, subject_id: int, **args) -> str:
    return f"/compare-months/{info.name}/{info.table.compare['key']}?" + urlencode(
        {"subject": subject_id, **{k: v for k, v in args.items() if v not in (None, "")}})


def number(value: Decimal, places: int = 1) -> str:
    """A converted value rounded only when shown, half up, with thousands separators: 7.4, 1,234, 556.3."""
    shown = value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    text = f"{shown:,.{places}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def volume(value: Decimal, unit: str) -> str:
    return f"{number(value)} {VOLUME_WORDS[unit][0]}"


def distance(value: Decimal, unit: str) -> str:
    return f"{number(value)} {DISTANCE_WORDS[unit][0]}"


ECONOMY_WORDS = {"l_per_100km": "L per 100 km", "km_per_l": "km per L", "mpg_us": "miles per US gallon",
                 "mpg_uk": "miles per UK gallon"}  # decision 0322: the household's own choice, whatever its units
ECONOMY_SHORT = {"l_per_100km": "L/100 km", "km_per_l": "km/L", "mpg_us": "mpg (US)", "mpg_uk": "mpg (UK)"}


def rate_words(found: compare.Comparison) -> str:
    """"L per 100 km", "km per L", "miles per US gallon" or "miles per UK gallon", as the household chose."""
    return ECONOMY_WORDS[found.economy]


def rate(value: Decimal, found: compare.Comparison) -> str:
    return f"{number(value)} {rate_words(found)}"


def month_name(month: compare.Month) -> str:
    return f"{dates.MONTHS[month.start.month - 1]} {month.start.year}"


def _reading(row: dict, style: str) -> str:
    """An odometer reading as written down, in its own unit, with its date: "48,500 km on 29/10/26"."""
    return f"{row['_value']:,} {row['_unit']} on {dates.show(row['_day'], style)}"


def _fuel_words(month: compare.Month, found: compare.Comparison, bars_rule: dict) -> str:
    if not month.entries:
        return f"Nothing accepted yet; {month.waiting} waiting on Review" if month.waiting else "No entries"
    if month.total is None:
        return f"An entry has no {bars_rule['missing']}"
    return f"{volume(month.total, found.volume_unit)} {bars_rule['verb']}" + (" so far" if month.so_far else "")


def _missing(found: compare.Comparison, count: int) -> list[str]:
    """Nothing compared yet: what is missing, in plain words with the real counts, never a zero."""
    full = sum(1 for m in found.months if m.checks and m.entries and not m.so_far)
    two = sum(1 for m in found.months if len(m.readings) >= 2 and not m.so_far)
    return [f"{NOT_YET}. Of the last {count} months, {full} {'has' if full == 1 else 'have'} a fuel log checked as "
            f"complete and {two} {'has' if two == 1 else 'have'} two odometer readings. A month is compared only "
            f"when it has both. Nothing is being counted as zero."]


def _summary(found: compare.Comparison, name: str, rule: dict, style: str) -> list[str]:
    """At least one month compared: each one, in the household's units, ending with what the records cannot say."""
    compared = found.compared
    words = [f"For {name}, recorded fuel put in and distance driven, month by month:"]
    for month in compared:
        words.append(f"{month_name(month)}: {rate(month.rate, found)}. "
                     f"{volume(month.between, found.volume_unit)} put in over "
                     f"{distance(month.distance, found.distance_unit)}, between the readings on "
                     f"{dates.show(month.first['_day'], style)} and {dates.show(month.last['_day'], style)}.")
    left = sum(1 for m in found.months if (m.entries or m.readings) and m.status != compare.COMPLETE and not m.so_far)
    if left:
        words.append(f"{left} other month{' has' if left == 1 else 's have'} records but {'is' if left == 1 else 'are'} "
                     f"not compared; the table says why.")
    words.append(_fill(rule["closing"], name))
    words.append(f"Based on {len(compared)} complete month{'' if len(compared) == 1 else 's'}.")
    return words


def compare_view(store: records.Records, info, subject_id: int, span: int | None = None, end: date | None = None,
                 panel: bool = False) -> dict | None:
    """Everything Fuel and distance shows for one subject: the plain words, the compared months or what is missing,
    three charts on one month axis (once a month is compared), and the same months in a table."""
    rule = info.table.compare
    _rule, bars_rule, other, checks = compare.parts(store.registry, info)
    span = span if span in compare.SPANS else compare.SPANS[0]
    today = today_for(store, info, bars_rule)
    last_day = min(end or today, today)
    style = dates.household_style(store.conn)
    found = compare.build(store.conn, store.registry, info, subject_id, span, last_day, today)
    subject_info = store.registry[compare.subject_table(info, bars_rule)]
    name = display.display_name(subject_info, store.get(subject_info.name, subject_id), store)
    chart_id = f"compare-{info.name}-{rule['key']}-{subject_id}"
    months = found.months
    first, last = months[0], months[-1]
    heading = f"{rule['title']} for {name} · {span} months, {month_name(first)} to {month_name(last)}"
    keep = dict(months=span, end=None if last.so_far else last.end.isoformat())
    vol, dist = VOLUME_WORDS[found.volume_unit][0], DISTANCE_WORDS[found.distance_unit][0]
    table_page = _link(info, subject_id, months=span) if panel else ""  # a panel has no table of its own (0396)
    rows, fuel_marks, distance_marks, economy_dots = [], [], [], []
    for month in months:
        row_id = f"{chart_id}-row-{month.start.isoformat()}"
        if month.checks and month.changed and month.entries:
            complete = (f"Needs checking again: an entry was added, changed or deleted after it was checked on "
                        f"{dates.show(dates.saved_day(month.checks[-1]['created_at']), style)}")
        elif month.checks:
            complete = f"Yes, checked on {dates.show(dates.saved_day(month.checks[0]['created_at']), style)}"
        elif not month.entries:
            complete = "No entries"
        elif month.so_far:
            complete = "This month is still going on"
        else:
            complete = "Not checked yet"
        fills = len(month.entries)
        entries = f"{fills} {bars_rule['entry'][0 if fills == 1 else 1]}" if fills else "No entries"
        if len(month.readings) >= 2:
            between = (f"{_reading(month.first, style)} to {_reading(month.last, style)}"
                       + (f": {distance(month.distance, found.distance_unit)}" if month.distance > 0 else ""))
        elif month.readings:
            between = f"Only one reading: {_reading(month.first, style)}"
        else:
            between = "No odometer reading recorded"
        used = "Yes" if month.status == compare.COMPLETE else USED_WORDS[month.status]
        rows.append({"id": row_id, "month": month_name(month), "start": month.start.isoformat(),
                     "entries": entries, "fuel": _fuel_words(month, found, bars_rule),
                     "complete": complete, "between": between,
                     "fuel_between": volume(month.between, found.volume_unit)
                     if month.status == compare.COMPLETE else "—",
                     "rate": rate(month.rate, found) if month.status == compare.COMPLETE else used,
                     "can_check": bool(month.entries) and not month.so_far and (not month.checks or month.changed),
                     "again": bool(month.checks) and month.changed, "can_uncheck": bool(month.checks),
                     "empty": not month.entries and not month.readings,
                     "partial": bool(month.entries) and month.status != compare.COMPLETE})
        fuel_said = f"{month_name(month)}: {_fuel_words(month, found, bars_rule)}" + (
            ", complete" if month.checks and not month.changed and month.total is not None and not month.so_far
            else ", partial" if month.entries else "")
        fuel_marks.append(charts.WeekMark(
            month.start, float(month.total) if month.total else None,
            bool(month.checks) and not month.changed and not month.so_far, fuel_said, f"{table_page}#{row_id}", month.end))
        if month.status == compare.COMPLETE:  # a dot only for a compared month; the rest get none, never zero
            economy_dots.append(charts.Dot(month.start + (month.end - month.start) / 2, float(month.rate),
                                           f"{month_name(month)}: {rate(month.rate, found)}", f"{table_page}#{row_id}"))
        shown = month.distance if month.distance is not None and month.distance > 0 else None
        distance_marks.append(charts.WeekMark(
            month.start, float(shown) if shown else None, month.status == compare.COMPLETE,
            f"{month_name(month)}: " + (f"{distance(shown, found.distance_unit)} between the first and last reading"
                                        if shown else "no distance: fewer than two readings, or not higher"),
            f"{table_page}#{row_id}", month.end))
    fuel_chart = distance_chart = economy_chart = None
    if found.compared:
        axis = charts.WeekAxis(first.start, last.end)
        shown_day = lambda day: dates.show(day, style)  # noqa: E731
        fuel_chart = charts.week_columns_chart(
            f"{chart_id}-fuel", f"Fuel put in per month for {name}, in {vol}",
            f"Fuel put in for {name}, one column for each of {span} months, in {vol}, on a scale starting at 0. A "
            f"striped column is a month not checked as complete; a dashed box is a month with no entries. The table "
            f"lists the same months.", fuel_marks, axis, f"Fuel put in per month ({vol})", vol, shown_day)
        distance_chart = charts.week_columns_chart(
            f"{chart_id}-distance", f"Distance between the first and last odometer reading of each month for {name}, "
            f"in {dist}",
            f"For {name}, the distance between the first and last odometer reading written down in each month, in "
            f"{dist}, on a scale starting at 0, on the same months as the chart above. A dashed box is a month "
            f"without two readings. A striped column is a month not compared.", distance_marks, axis,
            f"Distance between readings ({dist})", dist, shown_day)
        words = rate_words(found)
        economy_chart = charts.week_dots_chart(
            f"{chart_id}-economy", f"Fuel economy for {name}, in {words}",
            f"Fuel economy for {name}, in {words}: one dot for each month that is compared, on a scale starting at "
            f"0, on the same months as the charts above. A month that is not compared, or has nothing recorded, has "
            f"no dot. The dots are not joined. The table lists the same months.", economy_dots, axis,
            f"Fuel economy ({words})", ECONOMY_SHORT[found.economy], shown_day, 0)
    earlier = _link(info, subject_id, months=span, end=(first.start - timedelta(days=1)).isoformat())
    later = None
    if not last.so_far:
        ahead = last.end
        for _ in range(span):
            ahead = compare.bars.period_end(ahead + timedelta(days=1), "month")
        later = _link(info, subject_id, months=span, end=None if ahead >= today else ahead.isoformat())
    return {
        "id": chart_id, "kind": "compare_month", "table": info.name, "key": rule["key"], "title": rule["title"],
        "name": name, "subject_id": subject_id, "heading": heading, "span": span, "end": keep["end"] or "",
        "explain": _fill(rule["explain"], name), "caption": _fill(rule["caption"], name), "advice": rule["advice"],
        "met": bool(found.compared),
        "words": _summary(found, name, rule, style) if found.compared else _missing(found, span),
        "units": (f"In your units: {dist} and {vol}. Readings and fuel in other units are converted exactly "
                  f"(1 mile = 1.609344 km, 1 US gallon = 3.785411784 L, 1 UK gallon = 4.54609 L) and rounded only "
                  f"when shown."),
        "fuel_chart": fuel_chart, "distance_chart": distance_chart, "economy_chart": economy_chart, "rows": rows,
        "fuel_label": f"Fuel put in ({vol})", "rate_label": rate_words(found)[:1].upper() + rate_words(found)[1:],
        "span_links": [{"words": SPAN_WORDS[s], "current": s == span,
                        "href": _link(info, subject_id, months=s, end=keep["end"])} for s in compare.SPANS],
        "earlier": earlier, "later": later,
        "today_href": _link(info, subject_id, months=span) if later else None,
        "bars_href": f"/bars/{info.name}/{bars_rule['key']}?" + urlencode({"subject": subject_id, "by": "month"}),
        "readings_href": f"/charts/{other.name}?" + urlencode({"subject": subject_id}),
        "full": _link(info, subject_id) if panel else None,
        "action": f"/compare-months/{info.name}/{rule['key']}",
    }


def record_panels(store: records.Records, subject_info, record: dict) -> list[dict]:
    """On a subject's own page: each month-by-month comparison about it, as a card that links to its full page."""
    return [compare_view(store, info, record["id"], panel=True) for info in month_rules(store.registry, subject_info)]


def _end(text: str | None) -> date | None:
    try:
        return max(date.fromisoformat(text), date(1900, 1, 1)) if text else None
    except ValueError:
        return None


@compare_month_pages.get("/compare-months/<table>/<key>")
def compare_page(table, key):
    store = _store()
    info = _find(store.registry, table, key)
    if info is None:
        abort(404)
    bars_rule = compare.parts(store.registry, info)[1]
    subject_info = store.registry[compare.subject_table(info, bars_rule)]
    subjects = sorted(({"id": r["id"], "name": display.display_name(subject_info, dict(r), store)}
                       for r in store.conn.execute(f"SELECT * FROM {subject_info.name} WHERE deleted_at IS NULL")),
                      key=lambda s: (s["name"].lower(), s["id"]))
    rule = info.table.compare
    if not subjects:
        return render_template("compare_month.html", title=rule["title"], view=None, subjects=[], chosen=None,
                               add_subject=f"/t/{subject_info.name}/new",
                               no_subject=f"Add a {bars_rule['subject']} before comparing its records.")
    wanted = request.args.get("subject", type=int)
    chosen = next((s for s in subjects if s["id"] == wanted), subjects[0])
    view = compare_view(store, info, chosen["id"], request.args.get("months", type=int),
                        _end(request.args.get("end")))
    done, month = request.args.get("done"), _end(request.args.get("month"))
    notice = DONE_WORDS[done].format(month=f"{dates.MONTHS[month.month - 1]} {month.year}") \
        if done in DONE_WORDS and month else None
    return render_template("compare_month.html", title=rule["title"], view=view, subjects=subjects, chosen=chosen,
                           no_subject=None, subject_href=f"/t/{subject_info.name}/{chosen['id']}", notice=notice,
                           subject_word=bars_rule["subject"])


def _month_change(table: str, key: str, check: bool):
    """Check a month as complete, or take a check back: a pressed button with the session check, one record saved
    (or deleted, with its history kept) by a person, never by a helper or an address."""
    store = _store()
    info = _find(store.registry, table, key)
    if info is None:
        abort(404)
    rule = info.table.compare
    _rule, bars_rule, _other, checks = compare.parts(store.registry, info)
    subject_info = store.registry[compare.subject_table(info, bars_rule)]
    subject_id = request.form.get("subject", type=int)
    start = _end(request.form.get("month"))
    try:
        store.get(subject_info.name, subject_id or 0)
    except records.RecordNotFound:
        abort(404)
    if start is None:
        abort(400)
    today = today_for(store, info, bars_rule)
    found = compare.build(store.conn, store.registry, info, subject_id, 1, start, today)
    month = found.months[0]
    if check and month.entries and not month.so_far and (not month.checks or month.changed):
        store.create(checks.name, {rule["confirm"]["per"]: subject_id, rule["confirm"]["month"]: month.start.isoformat()})
    elif not check:
        for row in month.checks:
            store.delete(checks.name, row["id"])
    back = {"subject": subject_id, "done": "checked" if check else "unchecked", "month": month.start.isoformat()}
    for name in ("months", "end"):
        if request.form.get(name):
            back[name] = request.form[name]
    row = f"compare-{info.name}-{rule['key']}-{subject_id}-row-{month.start.isoformat()}"
    return redirect(f"/compare-months/{info.name}/{rule['key']}?{urlencode(back)}#{row}")


@compare_month_pages.post("/compare-months/<table>/<key>/check")
def check_month(table, key):
    return _month_change(table, key, check=True)


@compare_month_pages.post("/compare-months/<table>/<key>/uncheck")
def uncheck_month(table, key):
    return _month_change(table, key, check=False)
