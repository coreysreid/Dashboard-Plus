"""Compare two things (decision 0151): a pet's food put out per week and its recorded weights, two charts on one week axis with the same weeks in a table, a week checked complete by a person, and nothing side by side below the minimum."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from flask import Blueprint, abort, redirect, render_template, request

from dashboard.core import bars_compare as compare, dates, records
from dashboard.core.checklist import week_start
from dashboard.web import charts, display
from dashboard.web.bar_pages import _amount, _and, _store, today_for
from dashboard.web.bar_question_pages import question_part

compare_pages = Blueprint("compare_pages", __name__)

SPAN_WORDS = {26: "Half a year", 52: "A year"}
USED_WORDS = {
    compare.NONE: "No: no entries",
    compare.SO_FAR: "No: this week is still going on",
    compare.WAITING: "No: waiting on Review",
    compare.UNCHECKED: "Partial — not compared",
    compare.CHANGED: "No: changed since it was checked",
    compare.UNMEASURED: "No: an entry has no amount",
    compare.OTHER_UNITS: "No: nothing in this unit",
}
DONE_WORDS = {"checked": "Checked as complete: {week}. It can now be compared.",
              "unchecked": "Taken back: {week} is no longer checked as complete, so it is not compared."}


def compare_rules(registry: dict, subject=None) -> list:
    """Every table with a `compare` whose parts are switched on, or only those about `subject`'s list."""
    found = []
    for info in registry.values():
        got = compare.parts(registry, info)
        if got is None:
            continue
        if subject is None or compare.subject_table(info, got[1]) == subject.name:
            found.append(info)
    return found


def _find(registry: dict, table: str, key: str):
    return next((info for info in compare_rules(registry)
                 if info.name == table and info.table.compare["key"] == key), None)


def _link(info, subject_id: int, **args) -> str:
    rule = info.table.compare
    return f"/compare/{info.name}/{rule['key']}?" + urlencode(
        {"subject": subject_id, **{k: v for k, v in args.items() if v not in (None, "")}})


def _entries(n: int, rule: dict) -> str:
    one, many = rule["entry"]
    return f"{n:,} {one if n == 1 else many}"


def _week_words(week: compare.Week, style: str) -> str:
    return f"Week from {dates.show(week.start, style)} to {dates.show(week.end, style)}"


def _food_words(week: compare.Week, unit: str, bars_rule: dict) -> tuple[str, list[str]]:
    """The week's food put out in one unit, and what else is known: never a zero for a week with no entries."""
    if not week.entries:
        return ("Nothing accepted yet; " + f"{week.waiting} waiting on Review" if week.waiting else "No entries"), []
    part = week.amounts
    if part.added:
        text = f"{_amount(part.total, unit)} {bars_rule['verb']}" + (" so far" if week.so_far else "")
    else:
        text = f"none in {unit}" if part.others else f"no {bars_rule['missing']} recorded"
    more = []
    if part.unmeasured:
        more.append(f"{part.unmeasured} with no {bars_rule['missing']}")
    if part.others:
        more.append("also " + _and([_amount(v, u) for u, v in part.others.items()]) + ", not in this chart")
    if week.waiting:
        more.append(f"{week.waiting} waiting on Review, not counted yet")
    return text, more


def _runs(weeks: list[compare.Week], unit: str, style: str) -> str:
    """"420 g in each of 9 complete weeks from 18/05/26 to 19/07/26, and 350 g in each of 6 …", or the lowest and
    highest weeks when the amount changed more often."""
    runs: list[list[compare.Week]] = []
    for week in weeks:
        if runs and runs[-1][0].amounts.total == week.amounts.total:
            runs[-1].append(week)
        else:
            runs.append([week])
    if len(runs) <= 3:
        parts = []
        for run in runs:
            many = "week" if len(run) == 1 else "weeks"
            each = "in" if len(run) == 1 else "in each of"
            parts.append(f"{_amount(run[0].amounts.total, unit)} {each} {len(run)} complete {many} from "
                         f"{dates.show(run[0].start, style)} to {dates.show(run[-1].end, style)}")
        return _and(parts)
    low = min(w.amounts.total for w in weeks)
    high = max(w.amounts.total for w in weeks)
    return (f"between {_amount(low, unit)} and {_amount(high, unit)} a week in {len(weeks)} complete weeks from "
            f"{dates.show(weeks[0].start, style)} to {dates.show(weeks[-1].end, style)}")


def _fill(words: str, name: str) -> str:
    """A declared sentence with the subject's name: "Rex's weight", and "Whiskers' weight" for a name ending in s."""
    text = words.format(name=name)
    return text.replace(f"{name}'s", f"{name}'") if name.endswith("s") else text


def _weight(value: Decimal, unit: str) -> str:
    return f"{charts.number_text(float(value))}{' ' + unit if unit else ''}"


def _missing(found: compare.Comparison) -> list[str]:
    """Below the minimum: what is missing, in plain words, with the real counts."""
    gate = found.gate
    words = [f"Not enough complete weeks and dated weights to compare yet. Food: {min(gate.weeks, compare.MIN_WEEKS)} "
             f"of {compare.MIN_WEEKS} complete weeks; weight: {min(gate.readings, compare.MIN_READINGS)} of "
             f"{compare.MIN_READINGS} dated weigh-ins. Nothing is being counted as zero."]
    if not gate.overlap:
        words.append("The complete weeks and the weigh-ins do not cover the same dates yet.")
    elif gate.readings >= 2 and gate.span_days < compare.MIN_SPAN_DAYS:
        weeks = gate.span_days // 7
        words.append(f"The weigh-ins need to cover at least {compare.MIN_SPAN_DAYS // 7} weeks from first to last; "
                     f"these cover {weeks} week{'' if weeks == 1 else 's'}.")
    words += _left_out(found)
    if gate.overlap and gate.start is not None and gate.readings >= 2:
        if not gate.first_third:
            words.append("There is no weigh-in near the start of the complete weeks (their first third).")
        if not gate.last_third:
            words.append("There is no weigh-in near the end of the complete weeks (their last third).")
    return words


def _left_out(found: compare.Comparison) -> list[str]:
    """Weigh-ins in another unit than the latest one's (decision 0165): named and counted, never converted."""
    if not found.weight_left_out:
        return []
    parts = [f"{count} in {unit}" for unit, count in sorted(found.weight_left_out.items())]
    total = sum(found.weight_left_out.values())
    return [f"Only weigh-ins in {found.weight_unit}, the unit of the latest one, are compared. "
            f"{' and '.join(parts).capitalize()} {'is' if total == 1 else 'are'} left out; nothing is converted."]


def _summary(found: compare.Comparison, name: str, rule: dict, style: str) -> list[str]:
    """At or above the minimum: what the records say, in the household's units, ending with what they cannot say."""
    used = [w for w in found.weeks if w.used]
    gate = found.gate
    within = [r for r in found.readings if gate.start <= r["_day"] <= gate.end]
    first, last = within[0], within[-1]
    words = [f"For {name}, recorded food put out was {_runs(used, found.unit, style)}."]
    sentence = (f"{name} weighed {_weight(first['_value'], found.weight_unit)} on {dates.show(first['_day'], style)} "
                f"and {_weight(last['_value'], found.weight_unit)} on {dates.show(last['_day'], style)}.")
    whose = _fill("{name}'s", name)
    change = last["_value"] - first["_value"]
    if change:
        sentence += (f" {whose} recorded weight was {_weight(abs(change), found.weight_unit)} "
                     f"{'lower' if change < 0 else 'higher'} than on {dates.show(first['_day'], style)}.")
    words.append(sentence)
    partial = sum(1 for w in found.weeks if w.entries and w.status != compare.COMPLETE and not w.so_far)
    if partial:
        words.append(f"{partial} week{' is' if partial == 1 else 's are'} partial and not compared.")
    if any(w.entries and w.start > gate.end for w in found.weeks):
        words.append("Food entries continue after the last weight; there is no later weight to compare them with.")
    words += _left_out(found)
    words.append(_fill(rule["closing"], name))
    words.append(f"Based on {len(used)} complete weeks and {len(within)} weigh-ins.")
    return words


def compare_view(store: records.Records, info, subject_id: int, span: int | None = None, end: date | None = None,
                 unit: str | None = None, panel: bool = False, back: str | None = None) -> dict | None:
    """Everything one comparison shows for one subject: the plain words, what is missing or what the records say,
    the two charts (only once the minimum is met), and the same weeks in a table. With `back` (the page it is on),
    it also asks "Do you know why?" about a change and lists the answers given (decision 0171)."""
    rule = info.table.compare
    _rule, bars_rule, other, checks = compare.parts(store.registry, info)
    span = span if span in compare.SPANS else compare.SPANS[0]
    today = today_for(store, info, bars_rule)
    last_day = min(end or today, today)
    style = dates.household_style(store.conn)
    found = compare.build(store.conn, store.registry, info, subject_id, span, last_day, week_start(store.conn),
                          today, unit)
    subject_info = store.registry[compare.subject_table(info, bars_rule)]
    name = display.display_name(subject_info, store.get(subject_info.name, subject_id), store)
    whose = _fill("{name}'s", name)
    chart_id = f"compare-{info.name}-{rule['key']}-{subject_id}"
    weeks, unit = found.weeks, found.unit
    first, last = weeks[0], weeks[-1]
    span_end = "today" if last.so_far else dates.show(last.end, style)
    heading = f"{rule['title']} for {name} · {span} weeks, {dates.show(first.start, style)} to {span_end}"
    keep = dict(weeks=span, end=None if last.so_far else last.end.isoformat(), unit=unit or None)
    table_page = _link(info, subject_id, weeks=span, unit=unit or None) if panel else ""  # the table is there (0396)
    rows, marks = [], []
    for week in weeks:
        row_id = f"{chart_id}-row-{week.start.isoformat()}"
        food, more = _food_words(week, unit, bars_rule)
        entries = (f"{_entries(len(week.entries), bars_rule)} on "
                   f"{week.days} of 7 days") if week.entries else "No entries"
        if week.checks and week.changed and week.entries:  # decision 0162: edited after the check
            complete = (f"Needs checking again: an entry was added, changed or deleted after it was checked on "
                        f"{dates.show(dates.saved_day(week.checks[-1]['created_at']), style)}")
        elif week.checks:
            complete = f"Yes, checked on {dates.show(dates.saved_day(week.checks[0]['created_at']), style)}"
        elif not week.entries:
            complete = "No entries"
        elif week.so_far:
            complete = "This week is still going on"
        else:
            complete = "Not checked yet"
        used = ("Yes" if week.used else USED_WORDS.get(week.status) or (
            "Not yet: not enough records to compare" if not found.gate.met else "No: outside the dates with weigh-ins"))
        weights = "; ".join(f"{_weight(r['_value'], r.get('_label') or found.weight_unit)} on "
                            f"{dates.show(r['_day'], style)}" + (" (another unit, not compared)" if r.get("_left_out")
                                                                 else "")
                            for r in week.readings) or "No weigh-in recorded"
        rows.append({"id": row_id, "week": _week_words(week, style), "start": week.start.isoformat(),
                     "entries": entries, "food": food, "more": " · ".join(more), "complete": complete,
                     "can_check": bool(week.entries) and not week.so_far and (not week.checks or week.changed),
                     "again": bool(week.checks) and week.changed,
                     "can_uncheck": bool(week.checks), "weights": weights, "used": used,
                     "empty": not week.entries, "partial": bool(week.entries) and week.status != compare.COMPLETE})
        said = f"{_week_words(week, style)}: {food}" + (
            ", complete" if week.status == compare.COMPLETE else ", partial, not compared" if week.entries else "")
        marks.append(charts.WeekMark(week.start, float(week.amounts.total) if week.amounts.added else None,
                                     week.status == compare.COMPLETE, said, f"{table_page}#{row_id}"))
    food_chart = weight_chart = None
    if found.gate.met:
        axis = charts.WeekAxis(first.start, last.end)
        shown = lambda day: dates.show(day, style)  # noqa: E731 - the date as the household writes it
        food_chart = charts.week_columns_chart(
            f"{chart_id}-food", f"{bars_rule['title']} per week for {name}, in {unit}",
            f"{bars_rule['title']} for {name}, one column for each of {span} weeks, in {unit} only, on a scale "
            f"starting at 0. A striped column is a partial week, not compared; a dashed box is a week with no "
            f"entries. The table lists the same weeks.", marks, axis, f"{bars_rule['title']} per week ({unit})",
            unit, shown)
        what = other.table.chart["what"][1]
        dots = [charts.Dot(r["_day"], float(r["_value"]),
                           f"{_weight(r['_value'], found.weight_unit)} on {dates.show(r['_day'], style)}",
                           f"{table_page}#{chart_id}-row-{next(w.start for w in weeks if w.start <= r['_day'] <= w.end)}")
                for r in found.readings]
        weight_chart = charts.week_dots_chart(
            f"{chart_id}-weight", f"Recorded {what} for {name}, in {found.weight_unit}",
            f"{whose} recorded {what} on their actual dates, in {found.weight_unit}, on a scale starting at 0, on "
            f"the same weeks as the chart above. The line breaks across a gap of more than six weeks.", dots, axis,
            f"Recorded {what} ({found.weight_unit})", found.weight_unit, shown, compare.LINE_GAP_DAYS)
    earlier = _link(info, subject_id, weeks=span, end=(first.start - timedelta(days=1)).isoformat(), unit=unit or None)
    later = None
    if not last.so_far:
        ahead = last.end + timedelta(days=7 * span)
        later = _link(info, subject_id, weeks=span, end=None if ahead >= today else ahead.isoformat(),
                      unit=unit or None)
    view = {
        "id": chart_id, "table": info.name, "key": rule["key"], "title": rule["title"], "name": name,
        "subject_id": subject_id, "heading": heading, "span": span, "end": keep["end"] or "", "unit": unit,
        "explain": _fill(rule["explain"], name), "caption": _fill(rule["caption"], name),
        "advice": rule["advice"], "met": found.gate.met,
        "words": _summary(found, name, rule, style) if found.gate.met else _missing(found),
        "food_chart": food_chart, "weight_chart": weight_chart, "rows": rows,
        "food_label": f"{bars_rule['title']} ({unit})" if unit else bars_rule["title"],
        # with weigh-ins in two units, each cell says its own (decision 0165)
        "weight_label": ("Weigh-in" if not found.weight_unit else "Weigh-in date and weight" if found.weight_left_out
                         else f"Weigh-in date and weight ({found.weight_unit})"),
        "entries_label": f"{bars_rule['entry'][1][:1].upper()}{bars_rule['entry'][1][1:]}",
        "span_links": [{"words": SPAN_WORDS[s], "current": s == span,
                        "href": _link(info, subject_id, weeks=s, end=keep["end"], unit=unit or None)}
                       for s in compare.SPANS],
        "unit_links": [{"words": f"In {u}", "current": u == unit,
                        "href": _link(info, subject_id, weeks=span, end=keep["end"], unit=u)}
                       for u in found.units] if len(found.units) > 1 else [],
        "earlier": earlier, "later": later,
        "today_href": _link(info, subject_id, weeks=span, unit=unit or None) if later else None,
        "bars_href": f"/bars/{info.name}/{bars_rule['key']}?" + urlencode({"subject": subject_id, "by": "week"}),
        "weights_href": f"/charts/{other.name}?" + urlencode({"subject": subject_id}),
        "full": _link(info, subject_id) if panel else None,
        "action": f"/compare/{info.name}/{rule['key']}", "keep": keep,
        "ask": question_part(store, info, subject_id, name, whose, chart_id, back, _link(info, subject_id))
        if back and rule.get("ask") else None,
    }
    return view


def record_panels(store: records.Records, subject_info, record: dict) -> list[dict]:
    """On a subject's own page: each comparison about it, as a card that links to its full page."""
    return [compare_view(store, info, record["id"], panel=True, back=f"/t/{subject_info.name}/{record['id']}")
            for info in compare_rules(store.registry, subject_info)]


def _end(text: str | None) -> date | None:
    try:
        return max(date.fromisoformat(text), date(1900, 1, 1)) if text else None
    except ValueError:
        return None


def _span(text) -> int | None:
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


@compare_pages.get("/compare/<table>/<key>")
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
        return render_template("compare.html", title=rule["title"], view=None, subjects=[], chosen=None,
                               add_subject=f"/t/{subject_info.name}/new",
                               no_subject=f"Add a {bars_rule['subject']} before comparing its records.")
    wanted = request.args.get("subject", type=int)
    chosen = next((s for s in subjects if s["id"] == wanted), subjects[0])
    view = compare_view(store, info, chosen["id"], _span(request.args.get("weeks")), _end(request.args.get("end")),
                        request.args.get("unit"), back=_link(info, chosen["id"]))
    done = request.args.get("done")
    week = _end(request.args.get("week"))
    notice = DONE_WORDS[done].format(week=f"the week from {dates.show(week, dates.household_style(store.conn))}") \
        if done in DONE_WORDS and week else None
    return render_template("compare.html", title=rule["title"], view=view, subjects=subjects, chosen=chosen,
                           no_subject=None, subject_href=f"/t/{subject_info.name}/{chosen['id']}", notice=notice,
                           subject_word=bars_rule["subject"])


def _week_change(table: str, key: str, check: bool):
    """Check a week as complete, or take a check back: a pressed button with the session check, one record saved
    (or deleted, with its history kept) by a person, never by a helper or an address."""
    store = _store()
    info = _find(store.registry, table, key)
    if info is None:
        abort(404)
    rule = info.table.compare
    _rule, bars_rule, _other, checks = compare.parts(store.registry, info)
    subject_info = store.registry[compare.subject_table(info, bars_rule)]
    subject_id = request.form.get("subject", type=int)
    start = _end(request.form.get("week"))
    try:
        store.get(subject_info.name, subject_id or 0)
    except records.RecordNotFound:
        abort(404)
    if start is None:
        abort(400)
    today = today_for(store, info, bars_rule)
    found = compare.build(store.conn, store.registry, info, subject_id, 1, start, week_start(store.conn), today)
    week = found.weeks[0]
    if check and week.entries and not week.so_far and (not week.checks or week.changed):  # again after a change (0162)
        store.create(checks.name, {rule["confirm"]["per"]: subject_id, rule["confirm"]["week"]: week.start.isoformat()})
    elif not check:
        for row in week.checks:
            store.delete(checks.name, row["id"])
    back = {"subject": subject_id, "done": "checked" if check else "unchecked", "week": week.start.isoformat()}
    for name in ("weeks", "end", "unit"):
        if request.form.get(name):
            back[name] = request.form[name]
    return redirect(f"/compare/{info.name}/{rule['key']}?{urlencode(back)}#{compare_id(info, subject_id, week)}")


def compare_id(info, subject_id: int, week: compare.Week) -> str:
    return f"compare-{info.name}-{info.table.compare['key']}-{subject_id}-row-{week.start.isoformat()}"


@compare_pages.post("/compare/<table>/<key>/check")
def check_week(table, key):
    return _week_change(table, key, check=True)


@compare_pages.post("/compare/<table>/<key>/uncheck")
def uncheck_week(table, key):
    return _week_change(table, key, check=False)
