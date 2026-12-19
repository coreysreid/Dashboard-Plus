"""The first charts (decision 0109): what makes up today's days of drinking water, and one pet's recorded weights."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, render_template, request

from dashboard.core import analysis, chart_notes, dates, records, watch
from dashboard.core.schema import target_table
from dashboard.core.units import unit_for
from dashboard.web import charts, display
from dashboard.web.chart_analysis import chart_trend, look_links

chart_pages = Blueprint("chart_pages", __name__)

MAX_BARS = 12  # bars drawn at most; every item is always in the table, and the page says when more exist
CAVEAT = "These daily figures are a starting point. Check your local authority's advice."


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _days_text(days: float) -> str:
    value = round(days, 1)
    return f"about {charts.number_text(value)} day{'' if value == 1 else 's'}"


def _who(home: watch.Household) -> str:
    who = f"{home.people} {'person' if home.people == 1 else 'people'}"
    if home.pets:
        who += f" and {home.pets} pet{'' if home.pets == 1 else 's'}"
    return who


def _local_time(stamp: str, style: str) -> str:
    """A stored UTC time as this computer's local date and time, like 21/11/26 14:05."""
    try:
        when = datetime.fromisoformat(stamp).astimezone()
    except ValueError:
        return ""
    return f"{dates.show(when.date(), style)} {when:%H:%M}"


# ----- 1. drinking water counted today ---------------------------------------------------------------------------

def _left_out(row: watch.SupplyRow, supply: watch.Supply) -> str:
    """The exact reason a record adds nothing to the total, or "" when it is counted."""
    if row.status == "not_counted":
        if row.answer is None:
            return f"Left out: not answered whether this is {supply.label}"
        return f"Left out: marked as not {supply.label}"
    if row.status == "wrong_unit":
        return f"Left out: recorded in {(row.unit or '').strip()}, not {supply.unit} or a size like bottles of 1.5 L"
    if row.status == "no_amount":
        return "Left out: no amount recorded (unknown, not zero)"
    return ""


def _place_column(store: records.Records, info: records.TableInfo):
    """The link column that says where a record is kept: one pointing at a nested table such as Places."""
    for column in info.table.columns.values():
        if column.type == "link" and not column.sensitive:
            target = store.registry.get(target_table(info.module.name, column))
            if target is not None and target.table.parent:
                return column
    return None


def _places(store: records.Records, info: records.TableInfo, formatter: display.Formatter, record_id: int) -> str:
    """Where a record's stock is: the full path of each batch's place that still holds some, else its own place."""
    found = []
    for other in store._totals_into(info):  # batches that add up into this record (DESIGN.md 5.7)
        rule, column = other.table.total, _place_column(store, other)
        if column is None:
            continue
        for (value,) in store.conn.execute(
                f"SELECT DISTINCT {column.name} FROM {other.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
                f"AND COALESCE({rule['amount']}, 0) > 0 AND {column.name} IS NOT NULL ORDER BY {column.name}",
                (record_id,)):
            text = formatter.text(other, column, value)
            if text and text not in found:
                found.append(text)
    own = _place_column(store, info)
    if not found and own is not None:
        value = store.conn.execute(f"SELECT {own.name} FROM {info.name} WHERE id = ?", (record_id,)).fetchone()[0]
        found = [formatter.text(info, own, value)] if value is not None else []
    return "; ".join(found)


def supply_view(store: records.Records, supply: watch.Supply) -> dict:
    """Everything the drinking-water page shows, from the one `watch.supplies` result Home uses too."""
    info = store.registry[supply.table]
    rule = info.table.watch["supply"]
    formatter = display.Formatter(store)
    style = formatter.date_style
    columns = info.table.columns
    answer_column = columns.get(next(iter(rule.get("counts_only") or {}), ""))
    place_column = _place_column(store, info)
    unit = supply.unit
    rows = []
    for item in supply.items:
        place = _places(store, info, formatter, item.record_id) if place_column is not None else ""
        if item.amount is None:
            amount = "Not recorded"
        else:
            saved = (item.unit or "").strip()
            amount = charts.number_text(item.amount) + (f" {unit_for(item.amount, saved)}" if saved else "")
        answer = ""
        if answer_column is not None:
            answer = formatter.text(info, answer_column, item.answer) or "Not answered"
        if item.status == "counted":
            counted = f"{charts.number_text(item.counted)} {unit_for(item.counted, unit)} counted"
            if item.counted == 0:
                counted += " (recorded as none left)"
        else:
            counted = _left_out(item, supply)
        rows.append({"id": item.record_id, "href": f"/t/{info.name}/{item.record_id}", "name": item.name,
                     "place": place, "amount": amount, "unit": (item.unit or "").strip(), "answer": answer,
                     "counted": counted, "value": item.counted, "is_counted": item.status == "counted"})
    rows.sort(key=lambda r: (-r["value"], r["name"].lower(), r["id"]))
    bars_rows = [r for r in rows if r["is_counted"] and r["value"] > 0]
    total = charts.number_text(supply.total)
    chart_id = f"chart-{info.name}"
    bars = [charts.Bar(r["name"], r["value"], f"{charts.number_text(r['value'])} {unit_for(r['value'], unit)}",
                       f"#{chart_id}-row-{r['id']}") for r in bars_rows[:MAX_BARS]]
    home = supply.household
    where_value = next(iter(rule["where"].values()), "")
    empty = None
    if supply.rows == 0:
        empty = (f"No {supply.label} recorded yet. Add {unit} and answer whether each {where_value} item "
                 f"is safe to drink now.")
    elif not bars_rows:
        empty = f"No {unit} are counted as {supply.label} yet. Check each item's answer and unit."
    counted = f"{total} {unit_for(supply.total, unit)} counted"
    if supply.days is not None:
        headline = (f"{counted} · {_days_text(supply.days)} for {_who(home)} · "
                    f"aim {charts.number_text(supply.target_days)} days")
    elif supply.needs_household:
        headline = f"{counted}. Tell Dashboard Plus how many people live here to work out days."
    else:
        headline = f"{counted}. {supply.working}"
    latest = max((i.updated_at for i in supply.items), default="")
    chart = None
    if bars:
        description = (f"Bars for each item counted as {supply.label}, in {unit}, on a scale starting at 0. "
                       f"Items left out are listed in the table with the reason.")
        chart = charts.bar_chart(chart_id, f"{supply.label.capitalize()} counted now, by item", description, bars,
                                 f"{unit.capitalize()} counted now", unit)
    if home.people is not None:
        people = f"{_who(home)} ({home.source})"
    else:
        people = "people living here: not set yet" + (f"; {home.pets} pet{'' if home.pets == 1 else 's'}"
                                                       if home.pets else "")
    return {"supply": supply, "rows": rows, "chart": chart, "chart_id": chart_id, "empty": empty,
            "headline": headline, "caveat": CAVEAT, "total": total, "unit": unit, "people": people,
            "bar_count": len(bars), "counted_count": len(bars_rows),
            "answer_label": display.column_label(info, answer_column) if answer_column is not None else "",
            "place_label": display.column_label(info, place_column) if place_column is not None else "",
            "latest": _local_time(latest, style) if latest else "",
            "days": _days_text(supply.days) if supply.days is not None else None,
            "title": f"{supply.label.capitalize()} counted today", "add": display.add_words(info)}


@chart_pages.get("/supplies/<table>")
def supply_page(table):
    store = _store()
    if table not in store.registry or not store.registry[table].table.watch.get("supply"):
        abort(404)
    conn = store.conn
    conn.execute("BEGIN")  # one read: the bars, the left-out list and the total come from the same moment
    try:
        supply = next(s for s in watch.supplies(conn, store.registry) if s.table == table)
        view = supply_view(store, supply)
    finally:
        conn.execute("COMMIT")
    view["kept"] = kept_view(store, supply, current_app.config["TODAY"]())
    return render_template("supply_chart.html", **view)


KEPT_DAYS = 90  # the kept figures shown under a supply's working (decision 0235)


def kept_view(store: records.Records, supply: watch.Supply, today: date) -> dict | None:
    """The days of cover kept each day over the last KEPT_DAYS days (decision 0235): dots joined where the days are
    next to each other, and the same figures in a table, newest first. None when nothing was kept."""
    from dashboard.core.outcomes import cover_kept
    kept = cover_kept(store.conn, supply.table, today - timedelta(days=KEPT_DAYS - 1), today)
    if not kept:
        return None
    style = display.Formatter(store).date_style
    chart_id = f"kept-{supply.table}"
    rows, dots = [], []
    for k in kept:
        anchor = f"{chart_id}-{k.day.isoformat()}"
        days = charts.number_text(round(k.days, 1))
        text = f"{dates.show(k.day.isoformat(), style)}: about {days} day{'' if days == '1' else 's'}"
        dots.append(charts.Dot(k.day, k.days, text, f"#{anchor}"))
        who = f"{k.people} {'person' if k.people == 1 else 'people'}" if k.people is not None else "people not set"
        if k.pets and "per pet" in supply.basis:
            who += f" and {k.pets} pet{'' if k.pets == 1 else 's'}"
        rows.append({"id": anchor, "day": dates.show(k.day.isoformat(), style), "days": days,
                     "aim": charts.number_text(k.target_days), "who": who, "under": k.days < k.target_days})
    description = (f"Dots for each day a figure was kept, on a scale starting at 0, joined where days are next to each "
                   f"other. Days with no dot were not kept. The same days are in the table below.")
    chart = charts.dot_chart(chart_id, f"Days of {supply.label} kept each day", description, dots, "Day", "days",
                             lambda d: dates.show(d, style), line=True, gap_days=1)
    low = min(kept, key=lambda k: (k.days, k.day))
    return {"chart": chart, "rows": list(reversed(rows)), "count": len(kept), "period": KEPT_DAYS,
            "lowest": f"about {charts.number_text(round(low.days, 1))} days on {dates.show(low.day.isoformat(), style)}",
            "under": sum(1 for r in rows if r["under"])}


def _has_running_low(registry: dict) -> bool:
    return any(info.table.watch.get("running_low") for info in registry.values())


@chart_pages.app_context_processor
def _running_low_link():
    """Whether Needs attention links to Running low by day: only while some loaded list declares running_low."""
    try:
        return {"low_by_day_link": _has_running_low(current_app.config["REGISTRY_FOR_REQUEST"]())}
    except RuntimeError:  # no request: a page rendered outside one
        return {"low_by_day_link": False}


def low_kept_view(conn, registry: dict, today: date, style: str) -> dict | None:
    """The Running low lists kept each day over the last KEPT_DAYS days (decision 0321): the count below Keep at
    least on each saved day as dots joined only across next-door days, and the same days in a table, newest first.
    Counts only. Records from a list marked health or private, or from a list no longer loaded, are not counted, and
    a day with one of those has its "none left" cell read "not shown". None when no loaded list declares
    running_low."""
    from dashboard.core.outcomes import low_kept
    if not _has_running_low(registry):
        return None
    kept = low_kept(conn, today - timedelta(days=KEPT_DAYS - 1), today)
    chart_id = "low-kept"
    rows, dots = [], []
    for k in kept:
        shown = [i for i in k.items if i.get("table") in registry
                 and not registry[i["table"]].table.private and not registry[i["table"]].table.health]
        filtered = len(shown) != len(k.items)
        anchor = f"{chart_id}-{k.day.isoformat()}"
        day = dates.show(k.day.isoformat(), style)
        count = len(shown)
        dots.append(charts.Dot(k.day, count, f"{day}: {count} below Keep at least", f"#{anchor}"))
        rows.append({"id": anchor, "day": day, "low": count,
                     "none_left": "not shown" if filtered else k.none_left})
    description = ("Dots for the number of Stock items below their Keep at least on each day the list was saved, on a "
                   "scale starting at 0, joined only where days are next to each other. Days with no dot were not "
                   "saved because the dashboard was not opened that day. The same days are in the table below.")
    chart = None
    if len(kept) >= 2:
        chart = charts.dot_chart(chart_id, "Stock items below Keep at least, by day", description, dots, "Day",
                                 "items", lambda d: dates.show(d, style), line=True, gap_days=1)
    return {"chart": chart, "description": description, "rows": list(reversed(rows)), "count": len(kept),
            "period": KEPT_DAYS}


@chart_pages.get("/attention/running-low-by-day")
def running_low_by_day():
    store = _store()
    view = low_kept_view(store.conn, store.registry, current_app.config["TODAY"](),
                         display.Formatter(store).date_style)
    if view is None:
        abort(404)
    return render_template("running_low_kept.html", **view)


# ----- 2. one subject's recorded readings, such as a pet's weigh-ins ---------------------------------------------

def chart_tables(registry: dict, subject: records.TableInfo | None = None) -> list[records.TableInfo]:
    """Tables that declare a dots chart, or only those whose `per` link points at `subject`."""
    found = []
    for info in registry.values():
        rule = info.table.chart
        if not rule:
            continue
        target = target_table(info.module.name, info.table.columns[rule["per"]])
        if target in registry and (subject is None or target == subject.name):
            found.append(info)
    return found


def _changed(store: records.Records, info: records.TableInfo, ids: list[int], watched: tuple[str, ...],
             style: str) -> dict[int, str]:
    """"Corrected on 20/11/26" for a reading whose date or value was changed, "Restored on" for one brought back."""
    marks: dict[int, str] = {}
    if not ids:
        return marks
    holes = ",".join("?" * len(ids))
    for row in store.conn.execute(
            f"SELECT record_id, at, action, after FROM core__audit WHERE table_name = ? AND record_id IN ({holes}) "
            f"AND action IN ('update', 'restore') ORDER BY id", [info.name, *ids]):
        after = row["after"] or ""
        if row["action"] == "update" and not any(f'"{name}"' in after for name in watched):
            continue
        word = "Corrected" if row["action"] == "update" else "Restored"
        marks[row["record_id"]] = f"{word} on {_local_time(row['at'], style).partition(' ')[0]}"
    return marks


DOTS_CAVEAT = "These are the values written down, not a health check. Nothing here says why a value changed."
# Date range presets a chart may offer (decision 0119), in the order the page lists them.
RANGE_WORDS = {"3m": "Last 3 months", "1y": "Last year", "all": "All dates"}


def range_start(key: str, today: date) -> str | None:
    """The first day of a preset range ending today: 3 months or a year back on the same day of the month (the
    month's last day when it has no such day, so 31 May gives 28 or 29 February), or None for all dates."""
    if key not in ("3m", "1y"):
        return None
    back = 3 if key == "3m" else 12
    index = today.year * 12 + today.month - 1 - back
    year, month = index // 12, index % 12 + 1
    last = (date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)).day
    return date(year, month, min(today.day, last)).isoformat()


def change_words(column, before: dict, after: dict, unit: str) -> str:
    """"up 0.3 kg, from 4.4 kg to 4.7 kg", "down 1,200 km ...", "no change (4.7 kg both times)": a difference in
    the recorded values, in words with the unit. It says nothing about why, or whether it matters."""
    old, new = Decimal(str(before["value"])), Decimal(str(after["value"]))
    if old == new:
        return f"no change ({_value_text(column, after['value'], unit)} both times)"
    gap = abs(new - old)
    return (f"{'up' if new > old else 'down'} {_value_text(column, gap, unit)}, from "
            f"{_value_text(column, before['value'], unit)} to {_value_text(column, after['value'], unit)}")


def per_day_words(before: dict, after: dict, unit: str) -> str | None:
    """For a running total such as a meter (decision 0244): "That is about 11.27 kWh a day on average over those 16
    days, not the amount on any one day." Only when the number went up between two different days."""
    try:
        days = (date.fromisoformat(str(after["day"])[:10]) - date.fromisoformat(str(before["day"])[:10])).days
    except ValueError:
        return None
    gap = Decimal(str(after["value"])) - Decimal(str(before["value"]))
    if days < 1 or gap <= 0:
        return None
    each = charts.number_text(float(gap / days))
    return (f"That is about {each} {unit} a day on average over those {days} day{'s' if days != 1 else ''}, "
            f"not the amount on any one day.").replace("  ", " ")


def _short_day(day: date, style: str) -> str:
    """The start of a pair drawn beside its bar, with the year, since a meter's readings can span years: "16 Nov 26"."""
    month = dates.MONTHS[day.month - 1][:3]
    return f"{month} {day.day} {day:%y}" if style == dates.MONTH_FIRST else f"{day.day} {month} {day:%y}"


def between_view(shown: list[dict], unit: str, style: str, chart_id: str, name: str) -> dict | None:
    """For a running total such as a meter (decision 0248): one bar for each pair of readings next to each other, the
    rise divided by the days between them, oldest first, with the same values in a table. A pair on the same day has
    no bar; a reading lower than the one before, or no change, is said in words with no bar, never averaged or
    explained. None when no pair gives an average."""
    pairs, averaged = [], 0
    for before, after in zip(shown, shown[1:]):
        try:
            days = (date.fromisoformat(str(after["day"])[:10]) - date.fromisoformat(str(before["day"])[:10])).days
        except ValueError:
            continue
        if days < 1:
            continue
        gap = Decimal(str(after["value"])) - Decimal(str(before["value"]))
        if gap > 0:
            each = float(gap / days)
            text = f"{charts.number_text(each)} {unit} a day".replace("  ", " ")
            averaged += 1
        else:
            each, text = None, "no change" if gap == 0 else "lower than the reading before: not averaged"
        start, end = dates.show(before["day"], style), dates.show(after["day"], style)
        pairs.append({"from": start, "to": end, "days": days, "value": each, "text": text,
                      "short": _short_day(date.fromisoformat(str(before["day"])[:10]), style),
                      "anchor": f"{chart_id}-avg-{len(pairs) + 1}"})
    if not averaged:
        return None
    bars = [charts.PeriodBar(p["short"], f"{p['from']} to {p['to']}, {p['days']} day{'s' if p['days'] != 1 else ''}",
                             p["value"], p["text"], f"#{p['anchor']}") for p in pairs]
    description = (f"One bar for each pair of {name}'s readings next to each other in time, oldest first: the rise "
                   f"between them divided by the days between them, in {unit or 'the recorded unit'} a day, on a "
                   f"scale starting at 0. It is an average, not the amount on any one day. The table lists the same "
                   f"values.")
    return {"chart": charts.period_chart(f"{chart_id}-avg", f"{name}: average a day between readings", description,
                                         bars, f"{unit} a day".strip(), unit),
            "rows": pairs, "id": f"{chart_id}-avg"}


def latest_fact(store: records.Records, info: records.TableInfo, subject_id: int) -> dict | None:
    """The latest reading of one subject in a line of plain words, for the summary at the top of its page (decision
    0148): "3.8 kg on 29/10/26 (down 0.3 kg)". The change is said only where the chart asks for it, and only against
    the reading before in the same unit; nothing is converted. None when nothing is recorded yet."""
    rule = info.table.chart
    columns = info.table.columns
    x, y, per = columns[rule["x"]], columns[rule["y"]], columns[rule["per"]]
    unit_column = columns.get(rule.get("unit") or "")
    rows = [dict(r) for r in store.conn.execute(
        f"SELECT substr({x.name}, 1, 10) AS day, {y.name} AS value"
        + (f", {unit_column.name} AS unit" if unit_column is not None else "")
        + f" FROM {info.name} WHERE deleted_at IS NULL AND {per.name} = ? AND {y.name} IS NOT NULL "
          f"ORDER BY {x.name} DESC, id DESC LIMIT 2", (subject_id,))]
    if not rows:
        return None
    formatter = display.Formatter(store)

    def unit_of(r) -> str:
        return formatter.text(info, unit_column, r["unit"]) if unit_column is not None else (y.unit or "")

    last = rows[0]
    unit = unit_of(last)
    text = f"{_value_text(y, last['value'], unit)} on {dates.show(last['day'], formatter.date_style)}"
    if rule.get("change") and len(rows) > 1 and unit_of(rows[1]) == unit:
        old, new = Decimal(str(rows[1]["value"])), Decimal(str(last["value"]))
        text += (" (no change)" if old == new else
                 f" ({'up' if new > old else 'down'} {_value_text(y, abs(new - old), unit)})")
    return {"label": display.column_label(info, y), "text": text}


def _value_text(column, value, unit: str) -> str:
    """"48,500 km" for a whole-number reading, "12.4 kg" for a decimal one."""
    number = f"{int(value):,}" if column.type == "integer" else charts.number_text(float(value))
    return f"{number}{' ' + unit if unit else ''}"


def dots_view(store: records.Records, info: records.TableInfo, subject_id: int, start: str | None = None,
              end: str | None = None, chosen_period: bool = False, latest_only: int | None = None,
              preset: str | None = None) -> dict:
    """One subject's readings in a date range: the plain sentence, the dots and the equal table.

    `latest_only` keeps a record's own page short: only that many latest readings are read, the count is of all
    of them. A reading may carry its own unit (`chart.unit`, decision 0111): only readings in the latest one's unit
    are drawn, never converted, and the others stay in the table saying why."""
    rule = info.table.chart
    columns = info.table.columns
    x, y, per = columns[rule["x"]], columns[rule["y"]], columns[rule["per"]]
    unit_column = columns.get(rule.get("unit") or "")
    subject_info = store.registry[target_table(info.module.name, per)]
    subject = store.get(subject_info.name, subject_id)
    name = display.display_name(subject_info, subject, store)
    formatter = display.Formatter(store)
    style = formatter.date_style
    what_one, what_many = rule["what"]
    entry_one, entry_many = rule["entry"]
    recorded = store.conn.execute(f"SELECT COUNT(*) FROM {info.name} WHERE deleted_at IS NULL AND {per.name} = ?",
                                  (subject_id,)).fetchone()[0]
    day_sql = f"substr({x.name}, 1, 10)"  # a reading with a time counts on its own day
    clause, params = "", [subject_id]
    if start:
        clause, params = clause + f" AND {day_sql} >= ?", params + [start]
    if end:
        clause, params = clause + f" AND {day_sql} <= ?", params + [end]
    select = (f"SELECT id, {day_sql} AS day, {x.name} AS at, {y.name} AS value"
              + (f", {unit_column.name} AS unit" if unit_column is not None else "")
              + f" FROM {info.name} WHERE deleted_at IS NULL AND {per.name} = ?{clause}")
    if latest_only:
        found = [dict(r) for r in store.conn.execute(f"{select} ORDER BY {x.name} DESC, id DESC LIMIT ?",
                                                     params + [latest_only])][::-1]
    else:
        found = [dict(r) for r in store.conn.execute(f"{select} ORDER BY {x.name}, id", params)]
    marks = _changed(store, info, [r["id"] for r in found], (x.name, y.name), style)

    def unit_of(r) -> str:
        return formatter.text(info, unit_column, r["unit"]) if unit_column is not None else (y.unit or "")

    unit = unit_of(found[-1]) if found else (y.unit or "")
    drawn = {r["id"] for r in found if unit_column is None or r["unit"] == found[-1]["unit"]}
    chart_id = f"chart-{info.name}-{subject_id}"
    per_day: dict[str, int] = {}
    for r in found:
        per_day[r["day"]] = per_day.get(r["day"], 0) + 1
    seen: dict[str, int] = {}
    rows, dots = [], []
    for r in found:
        seen[r["day"]] = seen.get(r["day"], 0) + 1
        value_text = _value_text(y, r["value"], unit_of(r))
        day_text = dates.show(r["day"], style)
        when_text = formatter.text(info, x, r["at"]) if x.type == "datetime" else day_text
        same = f"reading {seen[r['day']]} of {per_day[r['day']]} that day" if per_day[r["day"]] > 1 else ""
        mark = marks.get(r["id"], "")
        if r["id"] not in drawn:
            mark = "; ".join(m for m in (f"Not drawn: recorded in {unit_of(r)}, not {unit}", mark) if m)
        rows.append({"id": r["id"], "day": when_text, "value": value_text, "same": same, "mark": mark,
                     "href": f"/t/{info.name}/{r['id']}"})
        if r["id"] in drawn:
            dots.append(charts.Dot(date.fromisoformat(r["day"]), float(r["value"]),
                                   f"{when_text}: {value_text}" + (f", {same}" if same else ""),
                                   f"#{chart_id}-row-{r['id']}"))
    if found:
        first, last = dates.show(found[0]['day'], style), dates.show(found[-1]['day'], style)
        span = f"{first} to {last}" if first != last else f"on {first}"
    else:
        span = ""
    if preset in ("3m", "1y") and start:
        period = (f"{dates.show(start, style)} to {dates.show(end, style) if end else 'today'} "
                  f"(the {RANGE_WORDS[preset].lower()})")
    elif chosen_period and (start or end):
        period = (f"{dates.show(start, style) if start else 'the first reading'} to "
                  f"{dates.show(end, style) if end else 'the latest reading'}")
    else:
        period = f"all dates ({span})" if span else "all dates"
    empty, note = None, None
    if not recorded:
        empty = f"No {what_many} recorded for {name} yet."
    elif not found:
        empty = f"No {what_many} recorded in this period."
    elif len(found) == 1:
        note = f"One {what_one} recorded. Add another dated reading to compare, if you choose to track this."
    elif latest_only and recorded > len(found):
        note = f"The latest {len(found)} of {recorded:,} {entry_many} are shown here; the chart page has them all."
        period = f"the latest {len(found)} ({span})"
    summary = None
    if found:
        last = found[-1]
        count = recorded if latest_only else len(found)
        said = f"{count:,} {entry_one if count == 1 else entry_many} recorded"
        latest = _value_text(y, last["value"], unit) + f" on {dates.show(last['day'], style)}"
        if rule.get("latest"):  # "Last recorded: 48,500 km on 20/11/26 · 3 readings recorded"
            summary = f"{rule['latest']}: {latest} · {said}"
        else:
            summary = f"{name} · {latest} · {said}" + (f" from {period}" if chosen_period and (start or end) else "")
    chart = None
    marked, marks_drawn = notes_part(store, subject_info.name, subject_id, chart_id, style,
                                     found[0]["day"] if latest_only and found else start, end)
    notes = [n for n in marked if not n.get("event")]
    events = [n for n in marked if n.get("event")]
    line = bool(rule.get("line")) and len(dots) > 1
    gap = rule.get("gap_days")
    joined = ("A line joins readings next to each other in time" + (
        f", broken where they are more than {gap} days apart" if gap else "") +
        "; it does not show values between them." if line else
        "The dots are not joined: nothing was measured between them.")
    floor = 0.0
    if rule.get("scale") == "fitted" and dots:
        floor = charts.fitted_steps(min(d.value for d in dots), max(d.value for d in dots))[0]
    scale = (f"on a scale starting at {charts.number_text(floor)} {unit}, not 0" if floor else
             "on a scale starting at 0")
    if dots:
        left_out = len(found) - len(drawn)
        description = (f"One dot for each recorded {what_one} of {name}, {span}, in {unit or 'the recorded unit'}, "
                       f"{scale}. {joined} The table lists the same values"
                       + (f", and {left_out} in another unit that is not drawn." if left_out else ".")
                       + (f" {notes_sentence(len(notes))}" if notes else "")
                       + (f" {events_sentence(len(events))}" if events else ""))
        chart = charts.dot_chart(chart_id, f"{name}'s recorded {what_many}", description, dots,
                                 display.column_label(info, x), unit, lambda d: dates.show(d, style),
                                 line=line, gap_days=gap, fitted=rule.get("scale") == "fitted", notes=marks_drawn)
    changes = []  # the change since the reading before and since the start of the range, in words (0119)
    shown = [r for r in found if r["id"] in drawn]
    if rule.get("change") and len(shown) > 1:
        last, before, first = shown[-1], shown[-2], shown[0]
        changes.append(f"Since the reading before, on {dates.show(before['day'], style)}: "
                       f"{change_words(y, before, last, unit)}.")
        if rule.get("running") and (words := per_day_words(before, last, unit)):
            changes.append(words)
        if first is not before:
            where = ("the start of this period" if (chosen_period and (start or end)) or preset in ("3m", "1y")
                     else f"the first of these {len(shown)}" if latest_only and recorded > len(found)
                     else "the first reading")
            changes.append(f"Since {where}, on {dates.show(first['day'], style)}: "
                           f"{change_words(y, first, last, unit)}.")
        if len(shown) < len(found):
            changes.append("Readings in another unit are left out of these changes; nothing is converted.")
    between = between_view(shown, unit, style, chart_id, name) if rule.get("running") else None
    trend = None  # which way the readings tended to go over these dates, only when clear (decision 0255)
    if shown and not latest_only and not rule.get("running"):
        trend = chart_trend(store.conn, store.registry, f"dots.{info.name}", subject_id,
                            date.fromisoformat(start or shown[0]["day"]),
                            date.fromisoformat(end or shown[-1]["day"]), preset or "all")
    presets = [{"key": key, "words": RANGE_WORDS[key], "current": key == (preset or ("all" if not chosen_period
                                                                                     and not latest_only else None)),
                "href": f"/charts/{info.name}?" + urlencode({"subject": subject_id, "range": key})}
               for key in rule.get("ranges") or []]
    fixed = "" if unit_column is not None else (y.unit or "")
    return {"name": name, "subject_id": subject_id, "table": info.name, "chart": chart, "chart_id": chart_id,
            "rows": rows, "empty": empty, "note": note, "summary": summary, "period": period,
            "caveat": rule.get("caveat") or DOTS_CAVEAT,
            "heading": f"{name}'s recorded {what_many} · {period}", "x_label": display.column_label(info, x),
            "y_label": display.column_label(info, y) + (f" ({fixed})" if fixed else ""),
            "entry_one": entry_one, "add": f"/t/{info.name}/new?{per.name}={subject_id}",
            "changes": changes, "trend": trend, "presets": presets, "between": between, "caption": joined + " Choose a dot to go to its row.",
            "notes": notes, "events": events, "add_note": chart_notes.add_link(store.registry, subject_info.name, subject_id),
            "note_tables": [t.name for t in chart_notes.tables_for(store.registry, subject_info.name)],
            "analysis": look_links(store.registry, f"dots.{info.name}", subject_id)}


def notes_sentence(count: int) -> str:
    """What a screen reader hears about the notes on a chart (decision 0214)."""
    return (f"{count} note{'' if count == 1 else 's'} you wrote {'is' if count == 1 else 'are'} marked with a number: "
            f"a dashed line for one day, a light band for several days. The notes are listed under the chart.")


def events_sentence(count: int) -> str:
    """What a screen reader hears about the entries marked on a chart, such as vet visits (decision 0288)."""
    return (f"{count} other entr{'y is' if count == 1 else 'ies are'} marked with a number and a dotted line, and "
            f"listed under the chart.")


def related_words(store: records.Records, shifts: list[dict], subject_table: str, subject_id: int,
                  style: str) -> list[dict]:
    """What the household said about one note (decision 0228): each shift of this record's measures they said it may
    be related to, in their words' terms, with a link to When it changed. Never a reason the program found."""
    out, today = [], current_app.config["TODAY"]().isoformat()
    for said in shifts:
        if said["taken_back"] and said["taken_back"] != today:
            continue  # taken back on an earlier day: nothing more to say, and no Undo
        value, _, day = said["shift"].rpartition("@")
        key, _, subject = value.rpartition(":")
        measure = analysis.find(store.registry, key)
        if measure is None or measure.subject_table != subject_table or subject != str(subject_id):
            continue  # its list switched off since, or about another record: nothing to say here
        try:
            shown = dates.show(date.fromisoformat(day).isoformat(), style)
        except ValueError:
            continue
        out.append({"shift": said["shift"], "what": f"a change in {measure.title.lower()}", "day": shown,
                    "taken_back": said["taken_back"],
                    "see": "/analysis/when-it-changed?" + urlencode({"first": value, "range": "1y"})
                           + "#analysis-headline"})
    return out


def notes_part(store: records.Records, subject_table: str, subject_id: int, chart_id: str, style: str,
               start: str | None, end: str | None) -> tuple[list[dict], list[charts.NoteMark]]:
    """The household's notes about one record that touch the dates shown (decision 0214): numbered oldest first, as
    rows for the list under the chart and as marks on the drawing, then its entries such as vet visits (decision
    0288), each in the module's own words. Nothing here says a note or an entry explains a reading."""
    from dashboard.web.chart_noticed import said_related  # the household's own answers (decisions 0224, 0228)
    rows, marks = [], []
    found = chart_notes.notes(store.conn, store.registry, subject_table, subject_id, start, end)
    said = said_related(store.conn) if found else {}
    for number, note in enumerate(found, start=1):
        when = (dates.show(note.start.isoformat(), style) if note.one_day else
                f"{dates.show(note.start.isoformat(), style)} to {dates.show(note.end.isoformat(), style)}")
        anchor = f"{chart_id}-note-{number}"
        related = related_words(store, said.get(f"{note.table}:{note.id}", []), subject_table, subject_id, style)
        rows.append({"number": number, "when": when, "text": note.text, "anchor": anchor, "leave_out": note.leave_out,
                     "href": f"/t/{note.table}/{note.id}", "ref": f"{note.table}:{note.id}", "related": related})
        also = "".join(f" You said it may be related to {r['what']} around {r['day']}." for r in related
                       if not r["taken_back"])
        marks.append(charts.NoteMark(number, note.start, note.end, f"Note {number}, {when}: {note.text}.{also}"
                                     if also else f"Note {number}, {when}: {note.text}", f"#{anchor}"))
    first = len(found) + 1  # entries such as vet visits are numbered after the notes, in their own list (0288)
    for number, event in enumerate(chart_notes.events(store.conn, store.registry, subject_table, subject_id, start,
                                                      end), start=first):
        when, anchor = dates.show(event.start.isoformat(), style), f"{chart_id}-note-{number}"
        rows.append({"number": number, "when": when, "text": event.text, "anchor": anchor, "event": True,
                     "href": f"/t/{event.table}/{event.id}"})
        marks.append(charts.NoteMark(number, event.start, event.end, f"{event.text} {number}, {when}", f"#{anchor}",
                                     event=True))
    return rows, marks


@chart_pages.get("/charts/<table>")
def dots_page(table):
    store = _store()
    info = store.registry.get(table)
    if info is None or not info.table.chart or info not in chart_tables(store.registry):
        abort(404)
    rule = info.table.chart
    subject_info = store.registry[target_table(info.module.name, info.table.columns[rule["per"]])]
    style = dates.household_style(store.conn)
    subjects = [{"id": r["id"], "name": display.display_name(subject_info, r, store)} for r in
                (dict(row) for row in store.conn.execute(f"SELECT * FROM {subject_info.name} WHERE deleted_at IS NULL "
                                                          f"ORDER BY id"))]
    subjects.sort(key=lambda s: (s["name"].lower(), s["id"]))
    title = f"Recorded {rule['what'][1]}"
    if not subjects:
        return render_template("dot_chart.html", title=title, subjects=[], view=None, problems=[],
                               no_subject=f"Add a {rule['subject']} before showing its {rule['what'][0]} history.",
                               add_subject=f"/t/{subject_info.name}/new", table=table, typed={}, style=style)
    wanted = request.args.get("subject", type=int)
    chosen = next((s for s in subjects if s["id"] == wanted), subjects[0])
    typed = {"from": request.args.get("from", "").strip(), "to": request.args.get("to", "").strip()}
    preset = request.args.get("range") if request.args.get("range") in (rule.get("ranges") or []) else None
    bounds, problems = {}, []
    for key, words in (("from", "From"), ("to", "To")):
        if typed[key]:
            try:
                bounds[key] = dates.parse(typed[key], style)
            except ValueError as problem:
                problems.append(f"{words}: {problem}")
    if bounds.get("from") and bounds.get("to") and bounds["from"] > bounds["to"]:
        problems.append("From must not be after To.")
    if problems:
        bounds = {}  # the page says it shows all dates instead
    if bounds or problems:
        preset = None  # dates typed in win over a preset
    elif preset in ("3m", "1y"):
        bounds = {"from": range_start(preset, current_app.config["TODAY"]())}
    view = dots_view(store, info, chosen["id"], bounds.get("from"), bounds.get("to"), chosen_period=bool(bounds),
                     preset=preset)
    return render_template("dot_chart.html", title=title, subjects=subjects, chosen=chosen, view=view,
                           problems=problems, no_subject=None, table=table, typed=typed, style=style,
                           subject_word=rule["subject"], hint=dates.SHORT[style])
