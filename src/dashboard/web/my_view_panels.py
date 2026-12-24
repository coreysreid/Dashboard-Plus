"""My views' panels (decision 0155): the declared displays and lists a household may choose, each saved panel checked against them, and drawn by the source's own code."""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from dashboard.core import bars_compare as compare, calendars, checklist, dates, my_views, records, records_ledger, \
    timeline, watch
from dashboard.core.schema import table_name, target_table
from dashboard.web import display

KIND_WORDS = {"chart": "dots", "calendar": "calendar", "bars": "bars", "compare": "two charts", "timeline": "list",
              "costs": "table"}
WIDTH = {"chart": 2, "calendar": 2, "compare": 2, "table": 2, "bars": 1, "timeline": 1, "costs": 1, "due": 2, "card": 1}
DUE_WORDS = "Due in one month, from every list (table)"
DUE_TITLE = {"this": "Due this month", "next": "Due next month"}
USE_BY = "Use by"  # a use-by date Needs attention watches (decision 0187): not a task, so never "late"
NOT_FOR = "This record has nothing of this kind to show. Choose another record or remove this panel."
PRIVATE_TITLE = "Private view"
PRIVATE_WORDS = "Private list — press Show details to see it. It is not printed."


def known_tables(loaded) -> set[str]:
    """Every table of every module found, switched on or not, so a switched-off one is told apart from one gone."""
    return {table_name(m.name, t) for m in loaded or [] for t in m.tables}


def display_sources(registry: dict) -> list[dict]:
    """Every declared display a panel may use, for one subject's records: dots (0109), calendars (0119), bars
    (0124), food and weight (0151) and the timeline (0126). Each lists its own allowed periods; nothing is typed."""
    from dashboard.web.bar_compare_pages import compare_rules
    from dashboard.web.bar_pages import bar_rules
    from dashboard.web.chart_pages import RANGE_WORDS, chart_tables
    found = []

    def add(kind, info, key, subject, words, periods):
        if subject not in registry or registry[subject].table.private:
            return
        found.append({"id": f"{kind}:{info.name}:{key}", "kind": kind, "table": info.name, "key": key,
                      "subject_table": subject, "words": f"{words} ({KIND_WORDS[kind]})", "periods": periods,
                      "private": bool(info.table.private), "group": info.module.title})

    for info in chart_tables(registry):
        rule = info.table.chart
        keys = list(dict.fromkeys([*(rule.get("ranges") or []), "all"]))
        add("chart", info, "", target_table(info.module.name, info.table.columns[rule["per"]]),
            f"Recorded {rule['what'][1]}", [(k, RANGE_WORDS[k]) for k in keys])
    for info in calendars.calendar_tables(registry):
        if not calendars.own(info):
            add("calendar", info, "", target_table(info.module.name, info.table.columns[info.table.calendar["per"]]),
                info.table.calendar["title"], [("this", "This month"), ("last", "Last month")])
    for info, rule in bar_rules(registry):
        if rule.get("per"):
            add("bars", info, rule["key"], target_table(info.module.name, info.table.columns[rule["per"]]),
                rule["title"], [(b, f"By {b}") for b in rule["by"]])
    for info in compare_rules(registry):
        bars_rule = compare.parts(registry, info)[1]
        add("compare", info, info.table.compare["key"], compare.subject_table(info, bars_rule),
            info.table.compare["title"], [(str(s), f"The last {s} weeks") for s in compare.SPANS])
    for led in records_ledger.ledgers(registry):  # decision 0166: one record's Money out, by category
        info = registry[led.table("transactions")]
        for cost in led.rule.get("costs") or []:
            subject = target_table(info.module.name, info.table.columns[cost["per"]])
            if subject in registry and not registry[subject].table.private:
                add("costs", info, cost["per"], subject, f"{cost['title']}: Money out for one of "
                    f"{display.table_title(registry[subject]).lower()}, by category", list(my_views.COST_PERIODS))
                found[-1]["title"] = cost["title"]
    due = due_source(registry)
    if due:
        found.append(due)
    for info in registry.values():
        if not info.table.private and timeline.sources(registry, info):
            found.append({"id": f"timeline:{info.name}:", "kind": "timeline", "table": info.name, "key": "",
                          "subject_table": info.name, "words": f"What happened, newest first: {display.table_title(info)} (list)",
                          "periods": [("latest", "Newest first")], "private": False, "group": info.module.title})
    found.sort(key=lambda s: (s["group"].lower(), s["words"].lower()))
    return found


def due_source(registry: dict) -> dict | None:
    """Due in one month, from every list (decisions 0166 and 0187): the same due dates as Things to do and the
    use-by dates Needs attention watches, while any switched-on list keeps one. It is private when one of those
    lists, or the date it keeps, is."""
    found = [s.info for s in checklist.sources(registry)] + watch.other_tables(registry)
    if not found:
        return None
    return {"id": "due::", "kind": "due", "table": "", "key": "", "subject_table": None, "words": DUE_WORDS,
            "periods": list(my_views.DUE_PERIODS), "private": any(watch.kept_private(info) for info in found),
            "group": "Every list"}


def table_sources(registry: dict) -> list[dict]:
    """Every declared list a simple table may show."""
    found = [{"id": f"table:{info.name}:", "kind": "table", "table": info.name, "group": info.module.title,
              "words": display.table_title(info) + (" (private: shown only after Show details)"
                                                    if info.table.private else ""),
              "private": bool(info.table.private)}
             for info in registry.values() if my_views.table_columns(info)]
    found.sort(key=lambda s: (s["group"].lower(), s["words"].lower()))
    return found


def source_of(registry: dict, panel: dict) -> dict | None:
    wanted = f"{panel['kind']}:{panel['table']}:{panel.get('key') or ''}"
    pool = table_sources(registry) if panel["kind"] == "table" else display_sources(registry)
    return next((s for s in pool if s["id"] == wanted), None)


def subjects(store: records.Records, table: str) -> list[dict]:
    """The records a display may be about, by name: undeleted, never from a private list."""
    info = store.registry[table]
    found = [{"id": r["id"], "name": display.display_name(info, dict(r), store)} for r in store.conn.execute(
        f"SELECT * FROM {table} WHERE deleted_at IS NULL AND review_status = 'confirmed' ORDER BY id LIMIT 500")]
    return sorted(found, key=lambda s: (s["name"].lower(), s["id"]))


def _applies(store, panel: dict, subject_id: int) -> bool:
    """A private log that does not apply to someone (a neighbour with no medication) has no panel (0120)."""
    info = store.registry[panel["table"]]
    if panel["kind"] == "calendar":
        from dashboard.web.calendar_pages import _applies as applies
        return applies(store, info, subject_id)
    if panel["kind"] == "bars":
        from dashboard.web.bar_pages import _applies as applies
        return applies(store, info, subject_id)
    return True


def check(store: records.Records, panel: dict, known: set[str]) -> tuple[dict | None, str | None]:
    """(the declared source, None) if a saved panel can be shown now, or (None, why not) in the household's words.
    Run when a panel is saved and every time it is shown, so a stale view explains itself instead of guessing."""
    registry = store.registry
    if isinstance(panel, dict) and panel.get("kind") == "card":  # a reference to a Home card (decision 0341)
        from dashboard.web import my_view_tiles
        return my_view_tiles.check(panel)
    if not isinstance(panel, dict) or panel.get("kind") not in my_views.KINDS or not isinstance(panel.get("table"), str) \
            or (panel["kind"] == "table" and not isinstance(panel.get("columns"), list)) \
            or (panel["kind"] not in ("table", "due") and not isinstance(panel.get("subject"), dict)):
        return None, my_views.GONE_SOURCE  # not a shape this program saves: never guessed at
    if panel["kind"] == "due":
        source = due_source(registry)
        if source is None:
            return None, my_views.OFF  # every list that keeps a due date is switched off
        if panel.get("period") not in [k for k, _ in source["periods"]]:
            return None, my_views.GONE_CHOICE
        return source, None
    tables = [panel["table"]] + ([panel["subject"]["table"]] if panel.get("subject") else [])
    for name in tables:
        if name not in registry:
            return None, my_views.OFF if name in known else my_views.GONE_SOURCE
    source = source_of(registry, panel)
    if source is None:
        if panel["kind"] == "timeline":
            return None, my_views.OFF  # its lists are switched off: the record's timeline has nothing to read
        return None, my_views.GONE_SOURCE
    if panel["kind"] == "table":
        problem = my_views.check_table(store.conn, registry, panel, store.off_links(registry[panel["table"]]))
        return (None, problem) if problem else (source, None)
    if panel["subject"]["table"] != source["subject_table"]:
        return None, my_views.GONE_SOURCE
    subject_id = my_views.find_subject(store.conn, panel["subject"])
    if subject_id is None:
        return None, my_views.GONE_RECORD
    if panel["period"] not in [k for k, _ in source["periods"]]:
        return None, my_views.GONE_CHOICE
    if not _applies(store, panel, subject_id):
        return None, NOT_FOR
    return source, None


def _subject_name(store, panel: dict) -> str:
    info = store.registry[panel["subject"]["table"]]
    return display.display_name(info, store.get(info.name, panel["subject"]["id"]), store)


def title(store: records.Records, panel: dict, known: set[str]) -> str:
    """A panel's title from its source, never typed: "Recorded weights · Rex". A private source's title is
    neutral (decision 0123), and one that cannot be shown says so."""
    source, problem = check(store, panel, known)
    if problem:
        return "A panel that needs a look"
    if source["private"]:
        return PRIVATE_TITLE
    if panel["kind"] == "card":
        return source["words"]
    words = source["words"].rpartition(" (")[0] or source["words"]
    if panel["kind"] == "table":
        return words
    if panel["kind"] == "due":
        return DUE_TITLE[panel["period"]]
    if panel["kind"] == "costs":
        return f"{source['title']} · {_subject_name(store, panel)}"
    if panel["kind"] == "timeline":
        return f"What happened · {_subject_name(store, panel)}"
    return f"{words} · {_subject_name(store, panel)}"


def period_words(source: dict, panel: dict) -> str:
    return dict(source.get("periods") or []).get(panel.get("period"), "")


def render(store: records.Records, panel: dict, known: set[str], today: date, show: bool = False,
           private: frozenset | None = None) -> dict:
    """One panel ready for the page: its title, its width, and the source's own view of it, or why it cannot be
    shown. `show` is a person's pressed Show details: only a private list's table opens with it. `private` is what a
    confirmed detailed print may write out (decision 0383): the (list, column) pairs of a table's private details."""
    source, problem = check(store, panel, known)
    card = {"kind": panel["kind"], "width": WIDTH[panel["kind"]], "problem": problem,
            "title": title(store, panel, known), "period": period_words(source, panel) if source else "",
            "private": bool(source and source["private"])}
    if problem:
        card["kind"], card["width"] = "problem", 1
        return card
    if panel["kind"] == "card":  # the page fills in Home's card for this key (decision 0341)
        return card
    if panel["kind"] == "due":
        card.update(due_view(store, panel, today, show), period="")
        return card
    info = store.registry[panel["table"]]
    if panel["kind"] == "table":
        card.update(table_view(store, info, panel, today, show, private))
        return card
    if panel["kind"] == "costs":
        card.update(costs_view(store, info, panel, today, show))
        return card
    subject_id = panel["subject"]["id"]
    if panel["kind"] == "chart":
        from dashboard.web.chart_pages import dots_view, range_start
        view = dots_view(store, info, subject_id, start=range_start(panel["period"], today),
                         preset=panel["period"] if panel["period"] in ("3m", "1y") else None)
        view["presets"] = []  # the full chart page has the date choices
        card.update(item=view, full=f"/charts/{info.name}?" + urlencode({"subject": subject_id,
                                                                          "range": panel["period"]}))
    elif panel["kind"] == "calendar":
        from dashboard.web.calendar_pages import _href, month_view, today_for
        day = today_for(store, info)
        year, month = calendars.shift(day.year, day.month, -1 if panel["period"] == "last" else 0)
        path = f"/calendar/{info.name}"
        card["item"] = month_view(store, info, year, month, day, subject_id, link=_href(path, subject=subject_id),
                                  full_href=f"{path}?" + urlencode({"subject": subject_id}), show_action=path)
    elif panel["kind"] == "bars":
        from dashboard.web.bar_pages import bars_view
        rule = next(r for r in info.table.bars if r["key"] == panel["key"])
        card["item"] = bars_view(store, info, rule, subject_id, by=panel["period"], panel=True)
    elif panel["kind"] == "compare":
        from dashboard.web.bar_compare_pages import compare_view
        card["item"] = compare_view(store, info, subject_id, span=int(panel["period"]), panel=True)
    else:
        from dashboard.web.timeline_pages import timeline_view
        card["item"] = timeline_view(store, info, subject_id, panel=True)
    return card


def needs_show(store: records.Records, panel: dict) -> bool:
    """Whether a saved panel keeps something behind the view's Show details: a private list's table, a running
    costs panel's amounts, or a due table that reads a private list (decisions 0155 and 0166)."""
    kind, registry = panel.get("kind"), store.registry
    if kind == "table":
        return panel.get("table") in registry and registry[panel["table"]].table.private
    if kind == "costs":
        return panel.get("table") in registry
    if kind == "due":
        return bool((due_source(registry) or {}).get("private"))
    return False


def printable(store: records.Records, panels: list[dict], known: set[str]) -> dict:
    """What a detailed print of a view would add to paper (decision 0383), by label only and before any value is read:
    `whole` panels kept behind Show details, `details` and `notes` as (list, column, words) of the tables' private
    columns. Notes are apart because they need a tick of their own."""
    whole, details, notes = [], [], []
    for panel in panels:
        source, problem = check(store, panel, known)
        if problem:
            continue
        kind = panel["kind"]
        if needs_show(store, panel):
            what = {"costs": "running costs, with the amounts", "due": "private items that are due"}.get(kind)
            whole.append(what or f"{display.table_title(store.registry[panel['table']])}, a private list")
        if kind == "table":
            info = store.registry[panel["table"]]
            for column in (info.table.columns[c] for c in panel["columns"]):
                if column.sensitive or column.name == "notes" and info.table.private:
                    found = (info.name, column.name, f"{display.column_label(info, column)} ({display.table_title(info)})")
                    (notes if column.name == "notes" else details).append(found)
    return {"whole": list(dict.fromkeys(whole)), "details": list(dict.fromkeys(details)), "notes": list(dict.fromkeys(notes))}


def _plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def costs_view(store: records.Records, info, panel: dict, today: date, show: bool) -> dict:
    """Running costs (decision 0166): Money out linked to one record in whole calendar months, by category and one
    block per currency. Before a pressed Show details only how many entries; never printed, even after Show."""
    led = records_ledger.role_of(store.registry, info)[0]
    first, last = my_views.cost_bounds(panel["period"], today)
    if panel["period"] == "by_month":
        return costs_by_month_view(store, led, panel, today, show, first, last)
    blocks = records_ledger.costs(store.conn, led, panel["key"], panel["subject"]["id"], first, last)
    style = dates.household_style(store.conn)
    count = sum(b["count"] for b in blocks)
    view = {"count": count, "count_words": _plural(count, "Money out entry", "Money out entries"),
            "range": f"{dates.show(first, style)} to {dates.show(last, style)}", "closed": not show,
            "shown": show, "blocks": [], "money": f"/ledger/{led.module}"}
    if show:
        view["blocks"] = [{"currency": b["currency"], "total": records_ledger.money_words(b["total"], b["currency"]),
                           "count": b["count"],
                           "rows": [{"name": c["name"], "count": c["count"],
                                     "total": records_ledger.money_words(c["total"], b["currency"])}
                                    for c in b["categories"]]} for b in blocks]
    return view


def costs_by_month_view(store: records.Records, led, panel: dict, today: date, show: bool, first: date,
                        last: date) -> dict:
    """Running costs month by month (decision 0187): the same Money out as the category table, one row per calendar
    month, oldest first, this month marked "so far". The same privacy: a count only until a pressed Show details,
    never printed. A month with nothing linked says so, never 0.00 or "missed"."""
    blocks = records_ledger.costs_by_month(store.conn, led, panel["key"], panel["subject"]["id"], first, last)
    style = dates.household_style(store.conn)
    count = sum(b["count"] for b in blocks)
    view = {"count": count, "count_words": _plural(count, "Money out entry", "Money out entries"),
            "range": f"{dates.show(first, style)} to {dates.show(last, style)}", "closed": not show,
            "shown": show, "blocks": [], "money": f"/ledger/{led.module}", "by_month": True}
    if show:
        this_month = date(today.year, today.month, 1)
        view["blocks"] = [{"currency": b["currency"], "count": b["count"],
                           "total": records_ledger.money_words(b["total"], b["currency"]),
                           "rows": [{"name": f"{dates.MONTHS[m['first'].month - 1]} {m['first'].year}"
                                             + (" (so far)" if m["first"] == this_month else ""),
                                     "count": m["count"],
                                     "total": records_ledger.money_words(m["total"], b["currency"]) if m["count"]
                                     else "Nothing recorded"} for m in b["months"]]} for b in blocks]
    return view


def due_view(store: records.Records, panel: dict, today: date, show: bool) -> dict:
    """Due in one month, from every list (decision 0166): the dates Things to do reads, kept to one calendar month,
    soonest first. A private list's rows are only counted until a pressed Show details, and never printed."""
    from dashboard.web.checklist import GENERIC_WHAT, _source_word
    conn, registry = store.conn, store.registry
    first, last = my_views.due_bounds(panel["period"], today)
    style = dates.household_style(conn)
    every = checklist.sources(registry)
    found = checklist.tasks(conn, registry, "month", max(first, today) if panel["period"] == "this" else first,
                            checklist.week_start(conn))
    rows, hidden, late = [], 0, 0
    for task in found:
        if task.due < first:
            late += 1
            continue
        if task.due > last:
            continue
        private = watch.kept_private(task.source.info)
        if private and not show:
            hidden += 1
            continue
        what = task.what or task.source.what
        rows.append({"due": dates.show(task.due, style) + (", late" if task.due < today else ""),
                     "name": task.name, "what": what[:1].upper() + what[1:] if what not in GENERIC_WHAT else "",
                     "from": _source_word(task.source, every), "private": private, "sort": (task.due, task.name.lower()),
                     "href": f"/t/{task.source.info.name}/{task.row['id']}"})
    for item in watch.other_dates(conn, registry, today, last, with_private=True):  # use-by dates (decision 0187)
        when = today + timedelta(days=int(item.sort_key))
        if when < first:
            continue  # used up before this month: Needs attention says so, this month's table does not
        info = registry[item.table]
        private = watch.kept_private(info)
        if private and not show:
            hidden += 1
            continue
        rows.append({"due": dates.show(when, style) + (", passed" if when < today else ""), "name": item.name,
                     "what": USE_BY, "from": info.module.title, "private": private, "sort": (when, item.name.lower()),
                     "href": f"/t/{item.table}/{item.record_id}"})
    rows.sort(key=lambda r: r["sort"])
    total = len(rows)
    return {"month": f"{dates.MONTHS[first.month - 1]} {first.year}", "rows": rows[:my_views.ROW_LIMIT],
            "total": total, "more": total > my_views.ROW_LIMIT, "hidden": hidden,
            "hidden_words": _plural(hidden, "private item", "private items"),
            "late": late if panel["period"] == "this" else 0,
            "late_words": _plural(late, "more is", "more are"), "closed": bool(hidden), "shown": show and any(
                r["private"] for r in rows), "list": "/to-do/month" if panel["period"] == "this" else "/to-do/year"}


# ----- simple tables -----------------------------------------------------------------------------------------

def _record_name(store, info, record_id) -> str:
    try:
        return display.display_name(info, store.get(info.name, int(record_id)), store)
    except (records.RecordNotFound, TypeError, ValueError):
        return "a record no longer available"


def filter_words(store, info, found: dict | None) -> str:
    """The saved filter in words: "Pet is Rex", "Next due in the next 30 days or earlier"."""
    if not found:
        return ""
    column = info.table.columns[found["column"]]
    label = display.column_label(info, column)
    value = found["value"]
    if column.type == "link":
        return f"{label} is {_record_name(store, store.registry[target_table(info.module.name, column)], value)}"
    if column.type == "choice":
        return f"{label} is " + next((c.label for c in column.choices if c.key == value), str(value))
    if column.type == "boolean":
        return f"{label} is {'Yes' if value == '1' else 'No'}"
    if found["op"] == "before":
        return f"{label}: today or earlier" if value == "0" else f"{label}: in the next {value} days or earlier"
    return f"{label}: in the last {value} days"


def filter_choices(store, info) -> list[tuple[str, str]]:
    """Every filter a table may have, as (choice, words): one declared column and one allowed value. A link
    offers the records it may point at; a date offers fixed day counts. Nothing is typed."""
    found = [("", "No filter: every record")]
    for column in my_views.filter_columns(store.registry, info, store.off_links(info)):
        label = display.column_label(info, column)
        if column.type == "link":
            target = target_table(info.module.name, column)
            found += [(f"{column.name}|is|{s['id']}", f"{label} is {s['name']}") for s in subjects(store, target)[:100]]
        elif column.type == "choice":
            found += [(f"{column.name}|is|{c.key}", f"{label} is {c.label}") for c in column.choices]
        elif column.type == "boolean":
            found += [(f"{column.name}|is|1", f"{label} is Yes"), (f"{column.name}|is|0", f"{label} is No")]
        else:
            for op, days in my_views.DAYS.items():
                found += [(f"{column.name}|{op}|{n}", filter_words(store, info, {"column": column.name, "op": op,
                                                                                  "value": str(n)})) for n in days]
    return found


ORDER_WORDS = {"date": ("earliest first", "latest first"), "datetime": ("earliest first", "latest first"),
               "integer": ("smallest first", "largest first"), "decimal": ("smallest first", "largest first"),
               "money": ("smallest first", "largest first"), "measure": ("smallest first", "largest first"),
               "text": ("A to Z", "Z to A")}


def sort_choices(info, off: set) -> list[tuple[str, str]]:
    found = [("id|1", "Newest added first"), ("id|0", "Oldest added first")]
    for column in my_views.sort_columns(info, off):
        up, down = ORDER_WORDS.get(column.type, ("first to last", "last to first"))
        label = display.column_label(info, column)
        found += [(f"{column.name}|0", f"{label}, {up}"), (f"{column.name}|1", f"{label}, {down}")]
    return found


def sort_words(info, sort: dict | None) -> str:
    token = f"{(sort or {}).get('column', 'id')}|{1 if (sort or {'desc': True}).get('desc') else 0}"
    return dict(sort_choices(info, set())).get(token, "")


def table_view(store: records.Records, info, panel: dict, today: date, show: bool,
               private: frozenset | None = None) -> dict:
    """A simple table: the chosen columns of the list's accepted records, filtered and sorted as saved. A private
    column is a Show button for that one value (decision 0123); a private list shows only how many until a
    pressed Show details (decision 0121)."""
    rows, total = my_views.table_rows(store.conn, info, panel, today)
    columns = [info.table.columns[c] for c in panel["columns"]]
    view = {"table": info.name, "total": total, "list": f"/t/{info.name}", "more": total > len(rows),
            "list_title": display.table_title(info),
            "filter": filter_words(store, info, panel.get("filter")), "sort": sort_words(info, panel.get("sort")),
            "labels": [display.column_label(info, c) for c in columns], "rows": [],
            "closed": bool(info.table.private and not show), "shown": bool(info.table.private and show)}
    if view["closed"]:
        view.update(filter="", sort="", labels=[], more=False)  # nothing of a private list until Show (0121)
        return view
    formatter = display.Formatter(store)
    for row in rows:
        cells = []
        for c in columns:
            text = formatter.text(info, c, row.get(c.name))
            label = display.column_label(info, c)
            hidden = c.sensitive and (info.name, c.name) not in (private or ())  # written out only in a detailed print (0383)
            if private is not None and c.name == "notes" and info.table.private and (info.name, "notes") not in private:
                hidden, text = True, ""  # a private list's Notes were not ticked for this print
            cells.append({"sensitive": True, "saved": bool(text), "column": c.name, "label": label} if hidden
                         else {"sensitive": False, "text": text, "label": label})
        view["rows"].append({"id": row["id"], "href": f"/t/{info.name}/{row['id']}", "cells": cells,
                             "name": display.display_name(info, row, store)})
    return view


def parse_table(store, info, form) -> tuple[dict | None, str | None]:
    """A table panel from the builder's form: only declared columns, one offered filter and one offered sort."""
    offered = {c.name for c in my_views.table_columns(info)}
    columns = [c for c in form.getlist("column") if c in offered]
    if len(columns) != len(form.getlist("column")) or len(set(columns)) != len(columns):
        return None, my_views.GONE_CHOICE
    if not 1 <= len(columns) <= my_views.MAX_COLUMNS:
        return None, f"Choose from 1 to {my_views.MAX_COLUMNS} columns."
    chosen_filter = form.get("filter", "")
    if chosen_filter and chosen_filter not in dict(filter_choices(store, info)):
        return None, my_views.GONE_CHOICE
    chosen_sort = form.get("sort", "id|1")
    if chosen_sort not in dict(sort_choices(info, store.off_links(info))):
        return None, my_views.GONE_CHOICE
    found = None
    if chosen_filter:
        column, op, value = chosen_filter.split("|", 2)
        found = {"column": column, "op": op, "value": value}
        if info.table.columns[column].type == "link":
            found["gid"] = my_views.subject_ref(store.conn, target_table(info.module.name, info.table.columns[column]),
                                                int(value))["gid"]
    sort_column, _, desc = chosen_sort.partition("|")
    return {"kind": "table", "table": info.name, "columns": columns, "filter": found,
            "sort": {"column": sort_column, "desc": desc == "1"}}, None


def table_tokens(panel: dict) -> dict:
    """A saved table panel as the builder's choices, to change it."""
    found = panel.get("filter")
    sort = panel.get("sort") or {"column": "id", "desc": True}
    return {"columns": panel["columns"],
            "filter": f"{found['column']}|{found['op']}|{found['value']}" if found else "",
            "sort": f"{sort['column']}|{1 if sort.get('desc') else 0}"}
