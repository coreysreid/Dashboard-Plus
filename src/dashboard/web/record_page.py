"""The read view at the top of a record's page: latest measures, what is due, key facts, and the rest of its details (decisions 0148, 0157)."""
from __future__ import annotations

from datetime import date

from dashboard.core import evidence, watch
from dashboard.core.records import Records, TableInfo
from dashboard.web import display

EDIT = "edit"  # ?mode=edit opens the form; every other address reads first
ARRANGE = "arrange"  # ?mode=arrange adds Arrange this page's buttons to every card (decision 0149)
COMING = 3  # linked dates the summary lists by name; the rest are counted, "and 6 more" (decision 0168)


def _plain_cell(store: Records, info: TableInfo, formatter: display.Formatter, column, record: dict) -> dict:
    """One saved value as read-only words. A private value is never in the page: only whether one is saved, and a
    Show button that fetches it (decisions 0123 and 0134)."""
    value = record.get(column.name)
    saved = value not in (None, "", [])
    return {"column": column.name, "label": display.column_label(info, column), "sensitive": column.sensitive,
            "saved": saved, "long": column.type == "longtext",
            "text": "" if column.sensitive or not saved else formatter.text(info, column, value)}


def summary(store: Records, info: TableInfo, record: dict, today: date, charts: list) -> dict:
    """Everything the read view shows above the panels, in reading order: what a household checks most comes first
    (decision 0157).

    - `measures`: the latest value of each dots chart that links here ("Weight: 3.8 kg on 29/10/26 (down 0.3 kg)").
    - `watched`: the record's own watched date, such as Vaccinations due by, saying how far off it is.
    - `coming`: the soonest dates of records that link here, such as a pet's next flea treatment, at most COMING;
      `more` counts the rest. The record's own date is picked from every date, so linked ones never crowd it out
      (decision 0168).
    - `facts`: the list's own columns (labels.toml `list`, the same ones the grid shows), filled in ones only.
    - `details`: every other filled-in detail, short ones first and notes last; `missing` names the empty ones."""
    from dashboard.web.chart_pages import latest_fact
    formatter = display.Formatter(store)
    named = display.name_column(info)
    skip = {named.name if named else None} | display.batch_columns(store, info)
    off = store.off_links(info)
    shown = [c for c in display.list_columns(info) if c.name not in skip]
    rest = [c for c in display.form_columns(info) if c.name not in skip and c not in shown]
    due = watch.coming_up(store.conn, store.registry, info, record["id"], today, limit=None)
    own = {i.record_id: i for i in due if i.table == info.name}
    linked = [i for i in due if i.table != info.name]  # soonest first, so the most urgent is always listed
    rule = info.table.watch.get("expiring")
    facts, watched, missing = [], [], []
    chosen = info.table.weight_watch  # an optional choice, so never nagged as "not filled in" (decision 0183)
    optional = {chosen[k] for k in ("below", "above", "bounds_unit")} if chosen else set()
    unbacked = evidence.check(store, info, record)  # a Last done no entry backs (decision 0163)

    def _cell(*args):
        cell = _plain_cell(*args)
        if cell["column"] in unbacked and cell["saved"]:
            cell["note"] = unbacked[cell["column"]][1]
        return cell
    for column in shown:
        cell = _cell(store, info, formatter, column, record)
        if not cell["saved"]:
            if column.name not in off and column.name not in optional:
                missing.append(cell["label"])
            continue
        if rule and column.name == rule["date"] and record["id"] in own:
            words = own[record["id"]].detail
            cell["text"] = words[:1].upper() + words[1:]  # "Vaccinations overdue since 23/11/26 (5 days ago)"
            watched.append(cell)
            continue
        facts.append(cell)
    details = []
    for column in rest:
        cell = _cell(store, info, formatter, column, record)
        if cell["saved"]:
            details.append(cell)
        elif column.name not in off and column.name not in optional:
            missing.append(cell["label"])
    details.sort(key=lambda c: c["long"])  # notes and other long text last
    measures = []
    for index, chart in enumerate(charts, start=1):
        fact = latest_fact(store, chart["info"], record["id"])
        if fact:
            measures.append(dict(fact, href=f"#sec-chart-{index}"))
    coming = [{"name": i.name, "detail": i.detail, "href": f"/t/{i.table}/{i.record_id}"} for i in linked[:COMING]]
    return {"measures": measures, "watched": watched, "coming": coming, "more": len(linked) - len(coming),
            "facts": facts, "details": details, "missing": missing}


def cards(batches: list, count_href, charts: list, feeding: list, calendars: list, bars: list, what_happened,
          under: list, history: list, comparisons: list = ()) -> list[dict]:
    """The read view's cards in the program's own order (decision 0148), each with a stable key that a saved
    arrangement refers to (decision 0149), its id on the page, its title and its own width in grid columns."""
    found = [{"key": "summary", "kind": "summary", "id": "sec-summary", "title": "Summary", "width": 2}]
    found += [{"key": f"batch:{b['table']}", "kind": "batch", "id": f"sec-batch-{i}", "title": b["title"],
               "width": 1, "item": b} for i, b in enumerate(batches, start=1)]
    if count_href:
        found.append({"key": "stocktake", "kind": "stocktake", "id": "sec-stocktake", "title": "Stocktake",
                      "width": 1})
    found += [{"key": f"chart:{c['table']}", "kind": "chart", "id": f"sec-chart-{i}", "title": c["title"],
               "width": 2, "item": c} for i, c in enumerate(charts, start=1)]
    found += [{"key": f"daily:{v['table']}", "kind": "feeding", "id": f"sec-feeding-{i}",
               "title": f"{v['rule']['what']} today", "width": 1, "item": v} for i, v in enumerate(feeding, start=1)]
    found += [{"key": c.get("card") or f"calendar:{i}", "kind": "calendar", "id": f"sec-calendar-{i}",
               "title": c["title"], "width": 2, "item": c} for i, c in enumerate(calendars, start=1)]
    found += [{"key": f"bars:{b['table']}:{b['key']}", "kind": "bars", "id": f"sec-bars-{i}", "title": b["title"],
               "width": 1, "item": b} for i, b in enumerate(bars, start=1)]
    # Food and weight (decision 0151): one card per comparison, keyed by its list and measure; two columns once
    # there is enough to draw the charts.
    found += [{"key": f"compare:{c['table']}:{c['key']}", "kind": c.get("kind", "compare"),
               "id": f"sec-compare-{i}",
               "title": c["title"], "width": 2 if c["met"] else 1, "item": c} for i, c in enumerate(comparisons, start=1)]
    if what_happened:
        found.append({"key": "timeline", "kind": "timeline", "id": "sec-what-happened",
                      "title": what_happened["title"], "width": 1, "item": what_happened})
    found += [{"key": f"under:{u['table']}", "kind": "under", "id": f"under-{u['table']}", "title": u["title"],
               "width": 2, "item": u} for u in under]
    found.append({"key": "details", "kind": "details", "id": "sec-details", "title": "Details", "width": 1})
    if history:
        found.append({"key": "history", "kind": "history", "id": "sec-history", "title": "History", "width": 1})
    return found
