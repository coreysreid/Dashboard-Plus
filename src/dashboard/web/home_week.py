"""This week at a glance (decision 0179): today and the six days after, from dates the app already keeps, by day."""
from __future__ import annotations

from datetime import date, timedelta

from dashboard.core import checklist, dates, watch
from dashboard.web.calendar_pages import DAY_NAMES

DAYS = 7
SHOWN_PER_DAY = 3  # on Home; the words under the card list every line
PRIVATE_NOTE = "Private lists, such as medicine doses, are not listed here. Open them from their own page."


def _usable(info, column: str) -> bool:
    """A private list, or a date kept as a private detail, never feeds this card (decisions 0120 and 0121)."""
    return not info.table.private and not info.table.columns[column].sensitive


def _phrase(task, style: str) -> str:
    """"registration due", "kit check due today" or "job due since 18/11/26": the row's words without its date,
    which the day it sits under already gives."""
    what = task.what or task.source.what
    due = f"{what[:1].upper()}{what[1:]} due" if what and what not in ("job", "routine", "") else "Due"
    if task.group in ("late", "earlier"):
        return f"{due} since {dates.show(task.due, style)}"
    return f"{due} today" if task.group == "today" else due


def week_glance(conn, registry: dict, today: date) -> dict | None:
    """The next seven days, each with its lines (a link to the record), or None when nothing at all falls in them.

    Only existing facts are read: Things to do's due dates and Needs attention's watched dates, never a private
    list. A late date is shown once, on today, as "due since"; a day with nothing says so quietly and nothing is
    ever called missed."""
    first_day, style = checklist.week_start(conn), dates.household_style(conn)
    last = today + timedelta(days=DAYS - 1)
    week_end = checklist.bounds("week", today, first_day)[1]
    from dashboard.web.checklist import _day, _source_word
    by_day: dict[date, list[dict]] = {today + timedelta(days=i): [] for i in range(DAYS)}
    all_sources = checklist.sources(registry)
    listed = set()
    for task in checklist.tasks(conn, registry, "week", today, first_day, until=last):
        if not _usable(task.source.info, task.source.date):
            continue
        listed.add((task.source.info.name, task.row["id"]))
        by_day[max(task.due, today)].append({
            "words": f"{_source_word(task.source, all_sources)} · {task.name}", "when": _phrase(task, style),
            "href": f"/t/{task.source.info.name}/{task.row['id']}", "sort": (task.source.info.module.title, task.name)})
    due_tables = {s.info.name for s in all_sources}
    for item in watch.expiring(conn, registry, today):  # use-by dates and the like, as Needs attention has them
        info = registry[item.table]
        rule = info.table.watch["expiring"]
        if (item.table in due_tables or not _usable(info, rule["date"]) or item.sort_key > DAYS - 1
                or (item.table, item.record_id) in listed):
            continue
        by_day[today + timedelta(days=max(int(item.sort_key), 0))].append({
            "words": f"{info.module.title} · {item.name}", "when": item.detail.split(" (")[0],
            "href": f"/t/{item.table}/{item.record_id}", "sort": (info.module.title, item.name)})
    days, total = [], 0
    for day, lines in by_day.items():
        lines.sort(key=lambda line: (line["sort"][0].lower(), line["sort"][1].lower()))
        total += len(lines)
        short, name = _day(day, style), DAY_NAMES[day.weekday()]
        days.append({"iso": day.isoformat(), "today": day == today, "short": short, "lines": lines,
                     "shown": lines[:SHOWN_PER_DAY], "more": max(len(lines) - SHOWN_PER_DAY, 0),
                     "long": f"{name} {dates.long(day, style)}", "group": "This week" if day <= week_end else "Next week"})
    if not total:
        return None
    groups = []
    for day in days:  # the household's week start decides where "Next week" begins
        if not groups or groups[-1]["title"] != day["group"]:
            groups.append({"title": day["group"], "days": []})
        groups[-1]["days"].append(day)
    private = any(info.table.private for info in registry.values())
    return {"groups": groups, "days": days, "total": total, "private_note": PRIVATE_NOTE if private else None,
            "href": "/to-do/week", "first_day": first_day}
