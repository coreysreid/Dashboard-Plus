"""Pages built from module declarations: the record grid, add and edit forms, and history."""
from __future__ import annotations

from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, jsonify, make_response, redirect, render_template, request, url_for

from dashboard.core import actions, confirm, dates, calendars_corrections, evidence, fraud_guard, on_order, records, \
    schema, settings, suggest, takes_from, users
from dashboard.core.units import unit_for
from dashboard.web import cell_links, display, edit_conflict, record_page
from dashboard.web.settings_detail_page import shows

pages = Blueprint("pages", __name__)
PAGE_SIZE = 50
UNDER_LIMIT = 50  # records listed under another record's page, latest first; the rest are on their own list


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _info(table: str) -> records.TableInfo:
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    if table not in registry:
        abort(404)
    return registry[table]


def guided(store, info, record: dict | None = None) -> dict | None:
    """Where a guided list's records are made and changed instead of the generic form (decision 0162): a module's
    answers to its questions on the question's own page, and its practice runs on Think it through. These pages
    supply the rules the generic form cannot (one answer per known question, a look-again date, a known step), so
    the generic Add, form and Save lead there and save nothing. Reading a record, its history and Delete stay."""
    from dashboard.core import drills, questions
    for module, prompt_set in questions.prompt_sets(store.registry).items():
        if info.name == questions.answers_table(prompt_set):
            prompt = (record or {}).get("prompt")
            known = prompt if isinstance(prompt, str) and prompt_set.get(prompt) is not None else None
            return {"href": f"/questions/{module}/{known}" if known else f"/questions/{module}",
                    "words": "Answer on the question's page" if known else "Go to the questions"}
        runs = [schema.table_name(module, t) for t in (prompt_set.runs, prompt_set.run_steps) if t]
        if info.name in runs and module in drills.drill_sets(store.registry):  # both its lists are there to see (0393)
            return {"href": f"/drills/{module}", "words": "Go to Think it through"}
    return None


def _paths(store, info) -> dict[int, str]:
    """Every record's full path ("Kitchen › Pantry › Shelf 3"), for a table whose records nest."""
    rows = {r["id"]: r for r in store.every(info.name)}  # all of them, not the first 500 (decision 0202)
    return {rid: display.path_name(info, rows, row) for rid, row in rows.items()}


def _rows(store, info, offset, found, kept=None):
    """One page of the list. `kept` is the ids that passed the filters (decision 0394), None for no filter."""
    formatter = display.Formatter(store)
    columns = display.list_columns(info)
    name_col = display.name_column(info)
    paths = _paths(store, info) if info.table.parent else {}
    checked = bool(evidence.columns(info) & {c.name for c in columns})
    if paths and not found:
        # Nested records are listed by full path, so each room is followed by what is inside it.
        ordered = sorted((rid for rid in paths if kept is None or rid in kept),
                         key=lambda rid: paths[rid].lower())[offset:offset + PAGE_SIZE]
        store.prime(info, ordered)  # the page's rows in one go (decision 0202)
        rows = [store.get(info.name, rid) for rid in ordered]
    elif kept is not None:
        ordered = list_filter_pages.ordered_ids(info, store, found, kept)[offset:offset + PAGE_SIZE]
        store.prime(info, ordered)
        rows = [store.get(info.name, rid) for rid in ordered]
    else:
        rows = store.page(info.name, offset=offset, limit=PAGE_SIZE, order=found or [("id", False)])
    formatter.prime(info, rows)  # what the rows link to, once per list rather than once per row (decision 0202)
    ordered = on_order_pages.grid_cells(store, info, [r["id"] for r in rows])  # decision 0324
    at = _on_order_at(info, columns) if ordered is not None else None
    out = []
    for r in rows:
        label = paths.get(r["id"]) or display.display_name(info, dict(r), store)
        unbacked = evidence.check(store, info, r) if checked else {}  # decision 0163
        cells = []
        for c in columns:
            text = paths[r["id"]] if paths and name_col is not None and c.name == name_col.name \
                else formatter.text(info, c, r.get(c.name))
            if c.sensitive:  # the private value is never in the page; "Show" fetches it (privacy audit)
                cells.append({"text": "", "sensitive": True, "saved": bool(text), "column": c.name,
                              "label": display.column_label(info, c)})
                continue
            cells.append({"text": text, "sensitive": False, "label": display.column_label(info, c),
                          "note": unbacked[c.name][0] if c.name in unbacked and text else None,
                          "href": cell_links.href(store, info, c, r.get(c.name))})
        if at is not None:
            cells.insert(at, {"text": ordered.get(r["id"], ""), "sensitive": False, "label": on_order_pages.COLUMN,
                              "note": None})
        out.append({"id": r["id"], "review": r["review_status"], "label": label, "cells": cells})
    return out


def _on_order_at(info, columns) -> int:
    """Where the On order column goes in the list (decision 0324): just after the amount on hand and its unit."""
    names = [c.name for c in columns]
    rule = info.table.level or {}
    for name in (rule.get("unit"), rule.get("amount")):
        if name in names:
            return names.index(name) + 1
    return len(names)


PRIVATE_WORDS = "Private history — press Show to see it."


def _empty(info) -> dict:
    """What an empty list says (decision 0198): "Nothing in <list> yet.", the module's own first-step words if it
    declares them (labels.toml `empty`), and the list's add words."""
    return {"words": display.empty_words(display.table_title(info)), "hint": display.empty_hint(info),
            "add": display.add_words(info)}


def _private_grid(info, store, show: bool):
    """A private table's list (decision 0121): before Show only how many and the private words; after a pressed
    Show (a POST with the session check, never a link, as in decision 0071) one page of rows, unsorted, with the
    next page behind another pressed button. The rows are never fetched by an address."""
    total = store.count(info.name)
    offset = max(0, request.form.get("offset", 0, type=int)) if show else 0
    rows = _rows(store, info, offset, [("id", True)]) if show else []
    columns = [{"name": c.name, "label": display.column_label(info, c), "sortable": False}
               for c in display.list_columns(info)] if show else []
    after = offset + len(rows)
    return render_template("grid.html", info=info, title=display.table_title(info), columns=columns, rows=rows,
                           total=total, next_offset=None, sorting=None, filtering=None, moves_choice=None, moves_review=None,
                           empty=_empty(info),
                           private={"show": show, "words": PRIVATE_WORDS, "offset": offset,
                                    "next": after if show and after < total else None,
                                    "range": f"{offset + 1} to {after}" if rows else None})


@pages.get("/t/<table>")
def grid(table):
    info, store = _info(table), _store()
    if info.table.private:
        return _private_grid(info, store, show=False)
    return _grid(info, store)


def grid_with_problem(info, problem: str):
    """The list page again after a saved view was refused, with the reason and nothing saved (decision 0380)."""
    return _grid(info, _store(), problem), 422


def _grid(info, store, problem: str | None = None):
    found = list_sort_pages.levels(info, store)
    table = info.name
    total = store.count(table)
    conditions, left_out = list_filter_pages.asked(info, store)
    kept = list_filter_pages.keep(info, store, conditions)
    shown = total if kept is None else len(kept)
    rows = _rows(store, info, 0, found, kept)
    off = store.off_links(info)  # a link into a list that is switched off is not sorted by (decision 0115)
    columns = [{"name": c.name, "label": display.column_label(info, c), "sortable": c.name not in off and not c.sensitive}
               for c in display.list_columns(info)]
    if on_order.order_tables(store.registry, info):  # its own column beside on hand (decision 0324)
        columns.insert(_on_order_at(info, display.list_columns(info)),
                       {"name": "on_order", "label": on_order_pages.COLUMN, "sortable": False})
    from dashboard.web import moves_pages  # one reminder per policy: the household's choice (decision 0117)
    from dashboard.web.receipt_pages import offered as receipt_offered  # Bring in a receipt (decision 0170)
    from dashboard.web import stock_pages  # the Stock page's views above its table (decision 0412)
    return render_template("grid.html", info=info, title=display.table_title(info), columns=columns, rows=rows,
                           stock=stock_pages.on_table(store, info, conditions), row_query=_row_query(info),
                           total=total, next_offset=len(rows) if len(rows) < shown else None,
                           receipt_link=receipt_offered(store.registry, info),
                           sorting=list_sort_pages.panel(info, store, found, problem, conditions,
                                                         list_filter_pages.filterable(info, store)),
                           filtering=list_filter_pages.panel(info, store, conditions, left_out, found, shown, total),
                           moves_choice=moves_pages.choice_box(store, info),
                           moves_review=moves_pages.review_link(store, info), see_also=_see_also(store, info),
                           guided=guided(store, info), empty=_empty(info))


def _row_query(info) -> str:
    """What a Stock item's link carries so its page leads back to this table, filters and sort included (decision 0412)."""
    from dashboard.web import stock_pages
    if f"/t/{info.name}" != stock_pages.TABLE:
        return ""
    asked = urlencode([(k, v) for k, v in request.args.items(multi=True) if k not in ("offset", "added")])
    return "?" + urlencode({"from": stock_pages.TABLE + (f"?{asked}" if asked else "")})


def _see_also(store, info) -> list[dict]:
    """Links from a list to its own calendar (decision 0122) and its whole-list bars, such as Spent per month or
    Jobs done per month (decisions 0128 and 0129), if it has them."""
    from dashboard.web.bar_pages import whole_list_links
    found = []
    if info.table.calendar and not info.table.calendar.get("per") and shows("calendars"):
        found.append({"href": f"/calendar/{info.name}", "words": info.table.calendar["title"]})
    from dashboard.core import records_ledger as ledger  # a money ledger's own pages (decision 0147)
    part = ledger.role_of(store.registry, info)
    if part is not None:
        found += [{"href": f"/ledger/{part[0].module}", "words": "Accounts and balances"},
                  {"href": f"/ledger/{part[0].module}/month", "words": "Money in and out this month"},
                  {"href": f"/ledger/{part[0].module}/year", "words": "A year in Money"},  # decision 0172
                  {"href": f"/ledger/{part[0].module}/categories", "words": "Categories"}]
        if part[0].rule.get("budgets"):  # decision 0154
            found.append({"href": f"/ledger/{part[0].module}/plan", "words": "Money plan this month"})
    if info.table.estimate_total:  # the private total of the household's own estimates (decision 0267)
        found.append({"href": f"/t/{info.name}/total", "words": info.table.estimate_total["title"]})
    charts = whole_list_links(store.registry, table=info.name)
    return found + (charts if charts and shows("charts") else [])


@pages.post("/t/<table>/show")
def show_private_grid(table):
    """Show on a private table's list (decision 0121): only a pressed button opens its rows. Others have no Show."""
    info = _info(table)
    if not info.table.private:
        abort(404)
    return _private_grid(info, _store(), show=True)


def _estimate_total(info, store, show: bool):
    """A list's private estimates added up on their own page (decision 0267), such as Your value now of owned
    collection items: before Show only the words; after a pressed Show the total in the household's currency and
    how many of the kept records have no estimate, never counted as zero. Nothing else reads or keeps the sum."""
    rule = info.table.estimate_total
    found = None
    if show:
        amount = rule["amount"]
        keep = "".join(f" AND {column} = ?" for column in rule["where"])
        sql = (f"SELECT COUNT({amount}), COALESCE(SUM({amount}), 0), COUNT(*) FROM {info.name} "
               f"WHERE deleted_at IS NULL{keep}")
        counted, cents, kept = store.conn.execute(sql, tuple(rule["where"].values())).fetchone()
        from dashboard.core import records_ledger, settings
        found = {"total": records_ledger.money_words(cents, settings.household_choice(store.conn, "currency")),
                 "counted": counted, "missing": kept - counted, "kept": kept}
    column = info.table.columns[rule["amount"]]
    which = [next((c.label for c in info.table.columns[name].choices if c.key == value), value).lower()
             for name, value in rule["where"].items()]
    return render_template("estimate_total.html", info=info, title=display.table_title(info), rule=rule,
                           amount_label=display.column_label(info, column), which=which, found=found)


@pages.get("/t/<table>/total")
def estimate_total(table):
    """A list's private estimates added up (decision 0267): only the words and a Show button until it is pressed."""
    info = _info(table)
    if not info.table.estimate_total:
        abort(404)
    return _estimate_total(info, _store(), show=False)


@pages.post("/t/<table>/total")
def show_estimate_total(table):
    """Show on the total of a list's private estimates (decision 0267): a POST with the session check, this time only."""
    info = _info(table)
    if not info.table.estimate_total:
        abort(404)
    return _estimate_total(info, _store(), show=True)


@pages.get("/t/<table>/rows")
def more_rows(table):
    """The next page of rows, loaded by the grid as you scroll. A private table's rows never come from an address."""
    info, store = _info(table), _store()
    if info.table.private:
        abort(404)
    offset = max(0, request.args.get("offset", 0, type=int))
    kept = list_filter_pages.keep(info, store, list_filter_pages.asked(info, store)[0])
    rows = _rows(store, info, offset, list_sort_pages.levels(info, store), kept)
    total = store.count(table) if kept is None else len(kept)
    next_offset = offset + len(rows) if offset + len(rows) < total else None
    return render_template("rows.html", info=info, rows=rows, next_offset=next_offset, row_query=_row_query(info))


@pages.get("/t/<table>/suggest")
def suggest_names(table):
    """What to offer while someone types a name: their own records first, then the module's list."""
    info = _info(table)
    column = request.args.get("column", "")
    if info.table.private:  # private history is never offered while typing (decision 0121)
        abort(404)
    if column not in info.table.columns or info.table.columns[column].type != "text" or \
            info.table.columns[column].sensitive:  # private details are never offered as suggestions
        abort(404)
    typed = request.args.get("q", "")[:80]
    query = suggest.normalise(typed)
    own = []
    if query:
        conn = current_app.config["CONNECT"]()
        words = query.split()
        # Every word typed narrows the search, so "supply 1234" finds it among 2,000 supplies (decision 0202).
        rows = conn.execute(f"SELECT id, {column} AS name FROM {info.name} WHERE deleted_at IS NULL "
                            f"AND {column} IS NOT NULL" + f" AND lower({column}) LIKE ?" * len(words[:4]) + " LIMIT 50",
                            [f"%{word[:3]}%" for word in words[:4]]).fetchall()
        own = [{"id": r["id"], "name": r["name"]} for r in rows]
    if info.table.parent and query:
        # Nested records are found and shown by full path ("kitchen" finds Kitchen › Pantry › Shelf 3).
        own = [{"id": rid, "name": path} for rid, path in _paths(_store(), info).items()]
    catalogue = info.module.catalogues.get((info.table.name, column), [])
    return jsonify(suggest.suggestions(typed, own, catalogue))


def _under(store, info, record) -> list[dict]:
    """Records of other tables listed on this record's page, like a service's quotes (labels.toml `under`, 0111).
    Private cells are never in the page: each is a Show button that fetches it, as on the list."""
    found = []
    formatter = display.Formatter(store)
    for other in store.registry.values():
        rule = display.labels_for(other).get("under")
        if not rule or other.table.private or schema.target_table(other.module.name, other.table.columns[rule["link"]]) != info.name:
            continue
        columns = [other.table.columns[c] for c in rule["columns"]]
        order = rule.get("order", "id")
        total = store.conn.execute(f"SELECT COUNT(*) FROM {other.name} WHERE deleted_at IS NULL AND {rule['link']} = ?",
                                   (record["id"],)).fetchone()[0]
        rows = store.conn.execute(
            f"SELECT * FROM {other.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
            f"ORDER BY {order} DESC, id DESC LIMIT ?", (record["id"], UNDER_LIMIT)).fetchall()
        listed = []
        for row in rows:
            row = dict(row)
            cells = [{"label": display.column_label(other, c), "sensitive": c.sensitive, "column": c.name,
                      "saved": row.get(c.name) not in (None, ""),
                      "text": "" if c.sensitive else formatter.text(other, c, row.get(c.name))} for c in columns]
            listed.append({"id": row["id"], "href": f"/t/{other.name}/{row['id']}", "cells": cells,
                           "name": display.display_name(other, row, store),
                           "private": any(c["sensitive"] and c["saved"] for c in cells)})
        found.append({"table": other.name, "title": rule["title"], "intro": rule.get("intro"),
                      "reveal": rule.get("reveal"), "labels": [display.column_label(other, c) for c in columns],
                      "rows": listed, "total": total, "more": total - len(listed),
                      "list": f"/t/{other.name}", "list_title": display.table_title(other)})
    return found


def _history_time(stamp: str, style: str) -> str:
    """A history line's time the household's way ("27/11/26, 3:38 pm"), not as 2026-11-27 15:38 (decision 0144)."""
    when = dates.saved_at(stamp)  # on this computer's clock, not in UTC (decision 0399)
    if when is None:
        return str(stamp)[:16]
    return f"{dates.show(when.date(), style)}, {when.hour % 12 or 12}:{when:%M} {'pm' if when.hour >= 12 else 'am'}"


def _batches(store, info, record) -> list[dict]:
    """An item's batches, each with its amount, use-by date and place (DESIGN.md 5.7)."""
    batches = []
    for other in store._totals_into(info):
        rule = other.table.total
        rows = store.conn.execute(
            f"SELECT * FROM {other.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
            f"ORDER BY {rule['amount']} = 0, "
            + (f"{rule['earliest']['date']} IS NULL, {rule['earliest']['date']}, " if rule["earliest"] else "")
            + "id", (record["id"],)).fetchall()
        into = info.table.columns[rule["into"]]
        amount = display.Formatter(store).text(info, into, record.get(rule["into"])) or "0"
        unit = record.get("unit") if "unit" in info.table.columns else None
        unit = unit_for(record.get(rule["into"]), unit) if unit else unit
        held = sum(1 for r in rows if r[rule["amount"]])
        summary = (f"{display.column_label(info, into)}: {amount}{' ' + unit if unit else ''}, "
                   f"in {held} batch{'es' if held != 1 else ''}")
        countable = store.count_table(other.name) is not None and not record.get("deleted_at")
        batches.append({"title": display.table_title(other), "table": other.name, "summary": summary,
                        "add": f"/t/{other.name}/new?{rule['link']}={record['id']}",
                        "rows": [{"href": f"/t/{other.name}/{r['id']}",
                                  "count": f"/t/{other.name}/{r['id']}/count" if countable else None,
                                  "name": display.display_name(other, dict(r), store)} for r in rows]})
    return batches


def _count_href(store, info, record) -> str | None:
    """"Count this batch": a stocktake saved as one correction (decision 0070)."""
    if record and not record.get("deleted_at") and store.count_table(info.name) is not None:
        return f"/t/{info.name}/{record['id']}/count"
    return None


PANELS = ("charts", "feeding", "month_calendars", "period_bars", "comparisons", "what_happened", "under", "level",
          "on_order", "set_aside", "clinic")


def _read_panels(store, info, record, changes: list[dict], showing_set_aside: bool = False) -> dict:
    """The read view's panels for one record: its charts (0109), today's log (0110), calendars (0119), bars (0124),
    food and weight (0151), fuel and distance (0197), timeline (0126), the lists shown under it (0111) and the amount
    on hand by day (0320), read from `changes`, the record's history the page already has."""
    from dashboard.web.bar_pages import record_panels as bar_panels
    from dashboard.web.calendar_pages import record_panels as calendar_panels
    from dashboard.web.chart_pages import chart_tables, dots_view
    from dashboard.web.bar_compare_pages import record_panels as compare_panels
    from dashboard.web.compare_month_pages import record_panels as month_panels
    from dashboard.web.daily_pages import record_panels
    from dashboard.web.timeline_pages import record_panel
    from dashboard.web.timeline_clinic import record_panel as clinic_panel
    charts = [{"title": f"Recorded {other.table.chart['what'][1]}", "info": other, "table": other.name,
               "view": dots_view(store, other, record["id"], latest_only=UNDER_LIMIT),
               "href": f"/charts/{other.name}?subject={record['id']}"} for other in chart_tables(store.registry, info)]
    return {"charts": charts, "feeding": record_panels(store, info, record),
            "month_calendars": calendar_panels(store, info, record), "period_bars": bar_panels(store, info, record),
            "comparisons": compare_panels(store, info, record) + month_panels(store, info, record),
            "what_happened": None if info.table.private else record_panel(store, info, record),
            "under": _under(store, info, record),
            "level": record_page.level_panel(store, info, record, changes, current_app.config["TODAY"]()),
            "on_order": on_order_pages.item_panel(store, info, record),  # decision 0324
            "set_aside": ledger_set_aside.record_panel(store, info, record, current_app.config["TODAY"](),
                                                       show=showing_set_aside),  # decision 0326
            "clinic": clinic_panel(store, info, record)}  # decision 0330


# The panels a detail level may leave out (decision 0379), and the feature each belongs to.
PANEL_FEATURES = {"charts": "charts", "period_bars": "charts", "level": "charts", "month_calendars": "calendars",
                  "comparisons": "side_by_side", "what_happened": "history"}


def _at_level(panels: dict) -> dict:
    """The panels this person's detail level shows. The Add buttons of a chart left out move beside Edit."""
    return {k: v if not v or k not in PANEL_FEATURES or shows(PANEL_FEATURES[k]) else type(v)() for k, v in panels.items()}


def record_cards(store, info, record) -> list[dict]:
    """The cards one record's read view has, in the program's own order (decisions 0148 and 0149)."""
    changes = store.history(info.name, record["id"])
    panels = _at_level(_read_panels(store, info, record, changes))
    changes = changes if changes and shows("history") else []
    return record_page.cards(_batches(store, info, record), _count_href(store, info, record), panels["charts"],
                             panels["feeding"], panels["month_calendars"], panels["period_bars"],
                             panels["what_happened"], panels["under"], changes,
                             comparisons=panels["comparisons"], level=panels["level"],
                             on_order=panels["on_order"], set_aside=panels["set_aside"], clinic=panels["clinic"])


def clinic_visit_link(store, info, record):
    """On a visit's own page, a link to its clinic or doctor's page (decision 0330)."""
    from dashboard.web.timeline_clinic import visit_link
    return visit_link(store, info, record)


def plan_change_link(store, info, record):
    """On a plan's own page, a link to change its dose or times from a day on (decision 0349)."""
    from dashboard.web.plan_change import link
    return link(store, info, record)


def _render_form(info, store, values, errors, from_form, record=None, status=200, saved=None, back=None,
                 done=None, notice=None, confirm_warnings=None, then=None, editing=False, arranging=False,
                 stock_question=None, showing_set_aside=False, opened=None, changed=None):
    """A record's page. An existing record reads first (decision 0148): its summary and panels, with Edit opening
    the form (`editing`); a new record, a refused save and a private record after Show are always the form.
    `arranging` adds Arrange this page's buttons to each card (decision 0149). `opened` is what the form said was saved
    when it was first opened, kept while its mistakes are put right; `changed` is what somebody else saved since (0404)."""
    reading = record is not None and not editing
    arranging = arranging and reading
    fields = display.build_fields(store, info, values, errors, from_form, editing=record is not None, saved=record)
    history = []
    entries = store.history(info.name, record["id"]) if record else []  # read once: History and 0320 use it
    if record:
        formatter = display.Formatter(store)
        columns = info.table.columns
        style = dates.household_style(store.conn)
        taken_off = set(calendars_corrections.removed(store.conn, info.name).values())  # still off the calendar (0132)
        several = None
        for entry in reversed(entries):
            changes = []
            for name, after in (entry["after"] or {}).items():
                if entry["action"] == "update" and name in columns and "_words" not in entry["after"]:
                    before = (entry["before"] or {}).get(name)
                    changes.append({"label": display.column_label(info, columns[name]),
                                    "before": formatter.text(info, columns[name], before),
                                    "after": formatter.text(info, columns[name], after),
                                    "sensitive": columns[name].sensitive})
            op = (entry["after"] or {}).get("operation") if entry["action"] == calendars_corrections.OFF else None
            action = (display.operation_text(store, info, entry) or calendars_corrections.history_words(store.conn, entry)
                      or display.ACTION_TEXT.get(entry["action"], entry["action"]))
            added = bool(changes) and all(not c["sensitive"] and c["before"] == "" for c in changes)
            if several is None and entry["actor"] == "person":  # asked once per page (decision 0309)
                several = users.more_than_one(store.conn)
            history.append({"at": _history_time(entry["at"], style), "who": display.actor_text(entry["actor"], store.conn, several),
                            "action": "added" if added and action == display.ACTION_TEXT.get("update") else action,
                            "changes": changes, "added": added,
                            "put_back": {"href": f"/calendar/{info.name}/put-back", "op": op}
                            if op in taken_off else None})
    record_name = display.display_name(info, record, store) if record else None
    if record and info.table.parent:
        chain = store.ancestors(info, record["id"])
        record_name = display.path_name(info, {r["id"]: r for r in chain}, chain[-1]) if chain else record_name
    batches = _batches(store, info, record) if record else []
    count_href = _count_href(store, info, record)
    related = []
    if record and not record.get("deleted_at"):
        for other, column in store._dependents(info):
            if other.table.private and not _adds_from_subject(other, column):
                continue  # private history is added from its own panel, never offered here (0120)
            if other.table.takes_from and other.table.takes_from["link"] == column.name:
                continue  # an entry's own Stock out is filled in by the program, never added from here (0182)
            if other.table.on_order and other.table.on_order["stock_in"] == column.name:
                continue  # an order's Stock in is linked only by Received (decision 0324)
            # An action that adds these records may give this button clearer words (decision 0091).
            words = next((a["adds"]["add_button"] for a in info.table.actions if a.get("adds") and
                          a["adds"]["table"] == other.table.name and a["adds"]["link"] == column.name), None)
            words = words or display.labels_for(other).get("add_button")  # "Add a reading" (decision 0111)
            plain = not words
            note = next((a["adds"].get("add_note") for a in info.table.actions if a.get("adds") and
                         a["adds"]["table"] == other.table.name and a["adds"]["link"] == column.name), None)
            related.append({"note": note, "href": f"/t/{other.name}/new?{column.name}={record['id']}",
                            "label": display.table_title(other), "words": words or display.add_words(other),
                            "plain": plain, "table": other.name,
                            "column": display.column_label(other, column)})
    for button in related:  # two buttons to one list say which link each fills in, e.g. "Add to Pets (vet)" (decision 0131)
        if button["plain"] and sum(1 for r in related if r["table"] == button["table"]) > 1:
            button["words"] = f"Add to {button['label']} ({button['column'].lower()})"
    looking = reading and not record.get("deleted_at")
    panels = _read_panels(store, info, record, entries, showing_set_aside) if looking else dict.fromkeys(PANELS, [])
    every_chart = panels["charts"]  # the summary's latest measures stay, whatever the level
    panels = _at_level(panels) if looking else panels
    charts = panels["charts"]
    layout = None  # the household's arrangement of this kind of page (decision 0149)
    if looking:
        from dashboard.web import arrange_pages
        found = record_page.cards(batches, count_href, charts, panels["feeding"], panels["month_calendars"],
                                  panels["period_bars"], panels["what_happened"], panels["under"],
                                  history if history and shows("history") else [],
                                  comparisons=panels["comparisons"], level=panels["level"],
                                  on_order=panels["on_order"], set_aside=panels["set_aside"], clinic=panels["clinic"])
        layout = arrange_pages.lay_out(store.conn, info, found)
    line_total = None  # what the price comes to, read only and behind Show like the price itself (decision 0133)
    if record and info.table.price and record.get(info.table.price["total"]) is not None \
            and not record.get("deleted_at"):
        line_total = {"column": info.table.price["total"], "url": f"/t/{info.name}/{record['id']}/reveal"}
    held_here = held_detail_page.record_notices(store, info, record) if record else []  # decision 0303
    summary = None
    if reading and not record.get("deleted_at"):
        summary = record_page.summary(store, info, record, current_app.config["TODAY"](), every_chart)
    from dashboard.web import stock_pages  # an item's page leads back to the Stock view it came from (decision 0412)
    came = stock_pages.came_from(request.values.get("from")) if info.name == stock_pages.views.ITEMS else None
    return render_template("form.html", info=info, title=display.table_title(info), fields=fields, record=record,
                           list_href=came or stock_pages.back_to_stock(info) or f"/t/{info.name}",
                           came=urlencode({"from": came}) if came else "", came_raw=came,
                           add_heading=display.add_words(info),
                           reading=reading, summary=summary,
                           line_total=line_total,
                           record_name=record_name, errors=errors, history=history, saved=saved, charts=charts,
                           feeding=panels["feeding"], under=panels["under"], layout=layout, arranging=arranging,
                           related=related, back=back, batches=batches, count_href=count_href,
                           confirm=confirm_warnings or [], then=then, stock_question=stock_question,
                           moves=_moves(store, info, record),
                           clinic_link=clinic_visit_link(store, info, record),
                           plan_link=plan_change_link(store, info, record) if record else None,
                           actions=display.actions_for(info, record), done=done, notice=notice, held_here=held_here, changed=changed,
                           opened=(edit_conflict.opened(store, info, record) if opened is None else opened)
                           if editing and record else None,
                           on_order_tools=on_order_pages.tools(store, info, record) if reading else None,
                           on_order_href=_on_order_href(store, info, values, errors),
                           erase_href=erase_page.href(store, info, record) if record else None,
                           ledger_tools=_ledger_tools(store, info, record) if reading else [],
                           unit_href=f"/t/{info.name}/{record['id']}/unit" if reading and info.table.unit_change
                           and not record.get("deleted_at") else None), status


def _on_order_href(store, info, values, errors) -> str | None:
    """A Stock in refused for a day after today points to On order, with what was typed (decision 0324)."""
    if not errors or on_order.FUTURE_WORDS not in errors.values():
        return None
    typed = dict(values or {})
    rule = info.table.adjusts or {}
    day = typed.get(rule.get("dated_by"))
    if day and not dates.is_stored(str(day)[:10]):
        try:
            typed[rule["dated_by"]] = dates.parse(str(day), dates.household_style(store.conn))
        except ValueError:
            typed[rule["dated_by"]] = None
    return on_order.order_href(store, info, typed)


def _ledger_tools(store, info, record) -> list[dict]:
    """A Money in or Money out page's money back button (decision 0161), the same whether or not a link exists."""
    from dashboard.web import ledger_money_back
    return ledger_money_back.tools(store, info, record)


def _moves(store, info, record) -> list[dict]:
    """Where this record's reminder is, if it was moved or could be (decision 0117)."""
    from dashboard.web import moves_pages
    return moves_pages.record_notices(store, info, record, moved=request.args.get("moved") == "1")


def _adds_from_subject(other, column) -> bool:
    """A private list with a timeline and no daily panel (Visits, decision 0181) is added from its subject's page: the
    button's address holds only the list and the subject's number, never a private word."""
    rule = other.table.timeline
    return bool(rule) and not other.table.daily and rule.get("per") == column.name and bool(
        display.labels_for(other).get("add_button"))


def _default_text(column) -> str:
    """A default as it should appear in an empty form."""
    value = records.resolve_default(column)
    return "" if value is None else str(value)


def _raw_form(info):
    """What the person typed, so a form with mistakes comes back filled in."""
    raw = {k: request.form.get(k) for k in request.form}
    raw["_keep_private"] = request.form.getlist("_keep_private")  # private details left unopened
    for column in info.table.columns.values():
        if column.type == "links":
            raw[column.name] = request.form.getlist(column.name)
        elif column.type == "boolean":
            raw[column.name] = "yes" if request.form.get(column.name) else ""
    return raw


def _form_values(info, store, creating: bool) -> dict:
    """The submitted values, with dates read the household's way. A date that cannot be read is
    reported together with every other problem in the form, and nothing is saved."""
    # A link into a list that is switched off is never read from the form: the saved one is kept (0115).
    hide = store.off_links(info) | (set() if creating else display.batch_columns(store, info))
    values, date_problems = display.values_from_form(info, request.form, dates.household_style(store.conn), hide)
    if date_problems:
        problems = dict(date_problems)
        try:
            store.clean(info, values, creating)
        except records.ValidationError as error:
            problems = {**error.problems, **date_problems}
        raise records.ValidationError(problems)
    return values


@pages.post("/t/<table>/<int:record_id>/reveal")
def reveal_private(table, record_id):
    """One private detail, shown only when the person presses Show: a POST with the page's session token, never a
    link, so it cannot land in history, logs or a bookmark, and never cached (decision 0123). A page script asks
    for JSON and swaps the words in; without a script the same button opens a small page with the words."""
    info, store = _info(table), _store()
    column = info.table.columns.get(request.form.get("column", ""))
    if column is None or not column.sensitive:
        abort(404)
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    value = record.get(column.name)
    text = display.Formatter(store).text(info, column, value)
    if info.table.price and column.name == info.table.price["total"] and value is not None:
        text = f"{text} {record.get(info.table.price['currency']) or ''}".strip()  # "3.80 AUD" (decision 0133)
    if request.accept_mimetypes.best == "application/json":
        response = jsonify({"text": text, "value": "" if value is None else str(display.input_value(column, value))})
    else:
        response = make_response(render_template(
            "reveal.html", info=info, record=record, label=display.column_label(info, column), text=text,
            title=display.table_title(info)))
    response.headers["Cache-Control"] = "no-store"
    return response


@pages.post("/t/<table>/<int:record_id>/set-aside")
def show_set_aside(table, record_id):
    """Show on a yearly cost's Set aside card (decision 0326): the same page with the amounts, a pressed button with
    the page's token, never an address, and never kept by the browser."""
    info, store = _info(table), _store()
    if not info.table.set_aside:
        abort(404)
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    response = make_response(_render_form(info, store, record, {}, False, record=record, showing_set_aside=True))
    response.headers["Cache-Control"] = "no-store"
    return response


def _in_ledger(store, info) -> bool:
    from dashboard.core import records_ledger as ledger
    return ledger.role_of(store.registry, info) is not None


def _back(form) -> str | None:
    """Where a form's Save goes back to: a list's or record's page, or a money account's entries (0147)."""
    back = form.get("back", "")
    return back if back.startswith("/t/") or back.startswith("/ledger/") else None


def _owner_of_batch(info, store, given: dict) -> dict:
    """"Add to Stock in and out" on a batch's page names the batch; its item is the batch's own, so it is filled in
    too (decision 0399). Before, Save was refused with "Item is required"."""
    rule = info.table.adjusts
    if not rule or not rule.get("belongs_to") or rule["belongs_to"] in given \
            or not str(given.get(rule["link"], "")).isdecimal() or not given[rule["link"]].isascii():
        return {}
    batches = store.registry[schema.target_table(info.module.name, info.table.columns[rule["link"]])]
    try:
        owner = store.get(batches.name, int(given[rule["link"]])).get(rule["belongs_to"])
    except records.RecordNotFound:
        return {}
    return {rule["belongs_to"]: owner} if owner is not None else {}


RESTORED = "Restored. It is back in its list, as it was."


def _said_added(back: str, table: str, record_id: int) -> str:
    """The page a Save goes back to, told which record was just added so it can say so (decision 0399)."""
    address, _, place = back.partition("#")
    return f"{address}{'&' if '?' in address else '?'}added={table}:{record_id}{'#' + place if place else ''}"


@pages.app_context_processor
def _just_added():
    """`just_added()`: "Saved Rice in Stock items." for the page after Save (decision 0399): the address names only
    the list and the record's number. A private list's entry is never named, only its list."""
    def found() -> dict | None:
        table, _, number = request.args.get("added", "").partition(":") if request else ("", "", "")
        info = current_app.config["REGISTRY_FOR_REQUEST"]().get(table) if number.isascii() and number.isdecimal() else None
        if info is None:
            return None
        store, title = _store(), display.table_title(info)
        try:
            record = store.get(table, int(number))
        except records.RecordNotFound:
            return None
        href = f"/t/{table}/{int(number)}"
        name = None if info.table.private else display.display_name(info, record, store)
        name = None if name == f"{title} #{int(number)}" else name  # nothing to call it by, so only the list
        return {"words": f'Saved "{name}" in {title}.' if name else f"Saved in {title}.",
                "href": None if request.path == href else href}
    return {"just_added": found}


@pages.get("/t/<table>/new")
def new_record(table):
    """An empty form; values in the address (for example ?item=3) are filled in."""
    info, store = _info(table), _store()
    led = guided(store, info)
    if led:  # answered on its own page, never on the generic form (decision 0162)
        return redirect(led["href"])
    prefill = {c.name: _default_text(c) for c in info.table.columns.values()
               if c.default is not None and c.type != "boolean"}
    prefill.update({c.name: "yes" for c in info.table.columns.values() if c.type == "boolean" and c.default})
    prefill.update({c.name: settings.household_choice(store.conn, c.default_from)  # the usual km or mi (0111)
                    for c in info.table.columns.values() if c.default_from})
    from_address = {k: v for k, v in request.args.items() if k in info.table.columns and k != "saved"}
    prefill.update(from_address)
    prefill.update(_owner_of_batch(info, store, from_address))
    back = None
    for name, value in from_address.items():
        column = info.table.columns[name]
        if column.type == "link" and value.isdecimal() and value.isascii():
            back = f"/t/{schema.target_table(info.module.name, column)}/{value}"
            if (info.table.ledger and name == "account") or (name == "from_account" and _in_ledger(store, info)):
                back = f"/ledger/{info.module.name}/account/{value}"  # back to that account's entries (0147)
    per = info.table.daily.get("per") if info.table.daily else None
    if per and str(from_address.get(per, "")).isdecimal() and str(from_address[per]).isascii():  # back to the subject
        back = f"/t/{schema.target_table(info.module.name, info.table.columns[per])}/{from_address[per]}"
    notice = None  # remembered choices are shown for checking, never saved unseen (decision 0110)
    if request.args.get("from") == "last" and info.table.daily:
        notice = {"words": "Filled in from a recent entry. Check each answer before you save."}
    return _render_form(info, store, prefill, {}, True, saved=request.args.get("saved"), back=back, notice=notice)


def _held(info, store, values: dict, record: dict | None) -> list:
    """The gentle checks (tables.toml `confirm`, decision 0111) that Save as entered has not answered yet."""
    from dashboard.core import reminder_moves
    cleaned = store.clean(info, values, creating=record is None)
    whole = {**(record or {}), **cleaned}
    formatter = display.Formatter(store)
    found = confirm.warnings(store.conn, info, whole, record["id"] if record else None,
                             lambda column, value: formatter.text(info, column, value)) if info.table.confirm else []
    # The same vehicle already has this kind of reminder in the other list: say so before a second (0117).
    changed = record is None or any(record.get(k) != v for k, v in cleaned.items())
    if changed:
        found += reminder_moves.warnings(store, info, whole, record["id"] if record else None)
    if changed and info.table.daily.get("repeat", {}).get("form"):
        found += _repeat_warnings(store, info, whole, record["id"] if record else None)
    if record is not None:
        found += _reworded_warnings(store, info, record, cleaned)
    return confirm.unconfirmed(found, request.form.getlist("_confirm"))


def _reworded_words(other, column) -> tuple[str, str]:
    """A link_rule column's own words (labels.toml `reworded`, `reworded_keep`) for when its shown words change."""
    own = other.module.labels.get("tables", {}).get(other.table.name, {}).get("columns", {}).get(column.name, {})
    return (own.get("reworded") or "Records already saved show these words. Change them only to correct this same "
                                   "thing. If it is now something different, go back and add it as a new record.",
            own.get("reworded_keep") or "This corrects the same thing")


def _reworded_warnings(store, info, record: dict, cleaned: dict) -> list:
    """Changing the words that older records show through a link (decision 0162), such as a medication detail that
    doses already point at: a correction of the same medicine is kept with Save as entered and shows beside every
    dose, while a different medicine is added as a new detail so earlier doses keep the medicine they were."""
    import hashlib
    found = []
    for other, column in store._dependents(info):
        shows = column.link_rule.get("shows") if column.link_rule else None
        if not shows or shows not in cleaned or cleaned[shows] == record.get(shows):
            continue
        count = store.conn.execute(f"SELECT COUNT(*) FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL",
                                   (record["id"],)).fetchone()[0]
        if not count:
            continue
        message, keep = _reworded_words(other, column)
        checked = f"{other.name}@{record['id']}@{cleaned[shows]}"
        token = f"reworded-{hashlib.sha256(checked.encode()).hexdigest()[:16]}"
        found.append(confirm.Warning("reworded", shows, message, token, keep))
    return found


def _reworded_notice(store, info, record: dict) -> dict | None:
    """On an older record, after Show: the words it shows through a link were corrected after it was saved, and
    when (decision 0162). The earlier words stay in that record's own history."""
    style = dates.household_style(store.conn)
    for column in info.table.columns.values():
        shows = column.link_rule.get("shows") if column.link_rule else None
        if not shows or record.get(column.name) in (None, ""):
            continue
        target = schema.target_table(info.module.name, column)
        later = [e["at"] for e in store.history(target, int(record[column.name]))
                 if e["action"] == "update" and shows in (e["after"] or {}) and e["at"] > record["created_at"]]
        if later:
            return {"words": f"{display.column_label(info, column)} was corrected on "
                             f"{dates.show(dates.saved_day(later[-1]), style)}, after this was saved. The earlier words are kept "
                             f"in its own history."}
    return None


def _repeat_warnings(store, info, whole: dict, record_id: int | None) -> list:
    """A possible repeat asked on the household's own form (decision 0120), such as a second dose of the same
    medicine for the same person close in time: the time of the entry already saved, then Go back or Keep. A real
    second entry stays possible, and a double press of Save is caught here instead of saving twice."""
    import hashlib
    from dashboard.core import daily
    from dashboard.web.daily_pages import clock_text
    rule = info.table.daily
    found = daily.form_repeats(store.conn, info, whole, daily.household_zone(store.conn), record_id)
    if not found:
        return []
    style = dates.household_style(store.conn)
    times = ", ".join(f"{clock_text(m['row']['_local'])} on {dates.show(m['row']['_day'], style)}" for m in found[:3])
    checked = "@".join(str(whole.get(c)) for c in [rule["per"], rule["when"], *rule["repeat"]["same"]])
    token = f"repeat-{hashlib.sha256(checked.encode()).hexdigest()[:16]}"
    return [confirm.Warning("repeat", rule["when"], f"{rule['repeat']['form']} Already recorded: {times}.", token,
                            rule["repeat"]["keep"])]


@pages.post("/t/<table>/new")
def create_record(table):
    info, store = _info(table), _store()
    led = guided(store, info)
    if led:  # nothing is saved from the generic form for a guided list (decision 0162)
        return redirect(led["href"], 303)
    back = _back(request.form)
    then = request.form.get("then") or request.form.get("_then")
    try:
        values = _form_values(info, store, creating=True)
        held = _held(info, store, values, None)
        if held:  # nothing saved yet: say why, with Go back and Save as entered
            return _render_form(info, store, _raw_form(info), {}, True, back=back, confirm_warnings=held, then=then)
        stock = takes_from_form.decide(store, info, values, None)  # taken from Stock, asked first (decision 0182)
        if stock and "question" in stock:
            return _render_form(info, store, _raw_form(info), {}, True, back=back, then=then,
                                stock_question=stock["question"])
        if stock:
            record_id, _ = takes_from.save(store, info, None, values, stock["answer"], stock["op"])
            if stock["answer"] == "take":
                return redirect(url_for("pages.edit_record", table=table, record_id=record_id, taken=stock["op"]))
        else:
            record_id = store.create(table, values)
    except records.NeedsSplit as error:  # larger than the oldest batch: shown in parts first (decision 0370)
        return stock_split_pages.review(info, store, error)
    except records.ValidationError as error:
        return _render_form(info, store, fraud_guard.unechoed(_raw_form(info), error.problems), error.problems, True,
                            status=422, back=back)
    if then == "another":
        return redirect(url_for("pages.new_record", table=table, saved=display.display_name(
            info, store.get(table, record_id), store)))
    if then == "back" and back:
        return redirect(_said_added(back, table, record_id))
    return redirect(url_for("pages.grid", table=table, added=f"{table}:{record_id}"))


@pages.get("/t/<table>/<int:record_id>")
def edit_record(table, record_id):
    info, store = _info(table), _store()
    try:
        record = store.get(table, record_id, include_deleted=True)
    except records.RecordNotFound:
        abort(404)
    if record["deleted_at"] and (gone := erase_page.erased_page(store, info, record)):  # decision 0335
        return gone
    led = guided(store, info, record) if request.args.get("mode") == record_page.EDIT else None
    if led:  # Edit opens the question's own page (decision 0162)
        return redirect(led["href"])
    if info.table.private:  # decision 0121: nothing of a private record is in the page until a pressed Show
        return render_template("private_record.html", info=info, title=display.table_title(info), record=record,
                               words=PRIVATE_WORDS, saved=request.args.get("saved"),
                               restored=RESTORED if request.args.get("restored") == "1" and not record["deleted_at"] else None,
                               plan_link=plan_change_link(store, info, record),
                               erase_href=erase_page.href(store, info, record)), 200
    return _render_form(info, store, record, {}, False, record=record, saved=request.args.get("saved"),
                        editing=request.args.get("mode") == record_page.EDIT,
                        arranging=request.args.get("mode") == record_page.ARRANGE,
                        done=display.done_words(info, request.args.get("done"))
                        or (RESTORED if request.args.get("restored") == "1" and not record["deleted_at"] else None),
                        notice=action_form.done_notice(store, info, record_id, request.args.get("op"))
                        or on_order_pages.received_notice(store, info, record_id, request.args.get("received"))
                        or takes_from_form.taken_notice(store, info, record_id, request.args.get("taken"))
                        or (takes_from_form.stock_notice(store, info, record_id)
                            if request.args.get("stock") == "1" and info.table.takes_from else None))


@pages.post("/t/<table>/<int:record_id>/show")
def show_private_record(table, record_id):
    """Show on a private record's page (decision 0121): the whole record, its form and its history, this time only."""
    info, store = _info(table), _store()
    if not info.table.private:
        abort(404)
    try:
        record = store.get(table, record_id, include_deleted=True)
    except records.RecordNotFound:
        abort(404)
    if record["deleted_at"] and (gone := erase_page.erased_page(store, info, record)):  # decision 0335
        return gone
    return _render_form(info, store, record, {}, False, record=record, editing=True,
                        notice=_reworded_notice(store, info, record))


def _changed_question(info, store, record: dict, values: dict):
    """The form again when somebody else saved this record after it was opened (decision 0404): nothing is saved, what
    this person typed is still there, and Save changes then saves what the form shows. None when there is no clash."""
    cleaned = store.clean(info, values, creating=False)
    found = edit_conflict.changed_since(store, info, record, cleaned)
    if found is None:
        return None
    raw, words = edit_conflict.merge(store, info, record, cleaned, _raw_form(info), found)
    return _render_form(info, store, raw, {}, True, record=record, status=409, editing=True, changed=words)


@pages.post("/t/<table>/<int:record_id>")
def update_record(table, record_id):
    info, store = _info(table), _store()
    try:
        record = store.get(table, record_id)
    except records.RecordNotFound:
        abort(404)
    led = guided(store, info, record)
    if led:  # nothing is changed from the generic form for a guided list (decision 0162)
        return redirect(led["href"], 303)
    opened = request.form.get(edit_conflict.FIELD)  # carried on until the save, so a fixed mistake is still checked
    try:
        values = _form_values(info, store, creating=False)
        confirm.apply_clears(store.conn, info, record, values, request.form.getlist("_clear"))  # decision 0174
        if asked := _changed_question(info, store, record, values):
            return asked
        held = _held(info, store, values, record)
        if held:
            return _render_form(info, store, _raw_form(info), {}, True, record=record, confirm_warnings=held,
                                editing=True, opened=opened)
        stock_before = takes_from.latest_words(store, info, record_id) if info.table.takes_from else None
        stock = takes_from_form.decide(store, info, values, record)  # taken from Stock (decision 0182)
        if stock and "question" in stock:
            return _render_form(info, store, _raw_form(info), {}, True, record=record, editing=True,
                                stock_question=stock["question"], opened=opened)
        if stock:
            takes_from.save(store, info, record_id, values, stock["answer"], stock["op"], seen=record)
        else:
            store.update(table, record_id, values, seen=record)
    except records.RecordNotFound:
        abort(404)
    except records.RecordChanged:  # saved by somebody else in the moment since `record` was read
        record = store.get(table, record_id)
        return _changed_question(info, store, record, values) or _render_form(
            info, store, record, {"_form": "This record was changed a moment ago. Nothing was saved. Look at it as it is "
                                           "now, then make your change again."}, False, record=record, status=409, editing=True)
    except records.ValidationError as error:
        question = None
        if "_stock" in error.problems:  # Stock could not follow the change: offer to put it back instead
            question = takes_from_form.refused_question(store, info, record, values, error.problems["_stock"])
            error.problems.pop("_stock")
        return _render_form(info, store, fraud_guard.unechoed(_raw_form(info), error.problems), error.problems, True,
                            record=record, status=422, editing=True, stock_question=question, opened=opened)
    if info.table.takes_from and takes_from.latest_words(store, info, record_id) != stock_before:
        return redirect(url_for("pages.edit_record", table=table, record_id=record_id, stock="1"))
    from dashboard.web.stock_pages import came_from
    came = came_from(request.form.get("from"))  # the Stock view it was opened from is kept through a save (0412)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, saved="1", **({"from": came} if came else {})))


@pages.post("/t/<table>/<int:record_id>/delete")
def delete_record(table, record_id):
    info, store = _info(table), _store()
    try:
        store.delete(table, record_id)
    except records.RecordNotFound:
        abort(404)
    except records.ValidationError as error:
        record = store.get(table, record_id)
        return _render_form(info, store, record, {"_form": error.problems["delete"]}, False,
                            record=record, status=409)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id))


@pages.post("/t/<table>/<int:record_id>/do/<key>")
def run_action(table, record_id, key):
    """A one-step button such as "Mark returned": saved like any change, then back to the record (decision 0075)."""
    info, store = _info(table), _store()
    action = next((a for a in info.table.actions if a["key"] == key), None)
    if action is None:
        abort(404)
    if action.get("adds"):  # an action with a small form, such as Mark done (decision 0091)
        return action_form.save_action_form(table, record_id, key)
    back = action_form.back_to()  # pressed on Things to do (decision 0107): go back there
    op = actions.new_operation()  # named in history, so it counts as done and can be undone (decision 0112)
    try:
        store.action(table, record_id, key, op=op, today=current_app.config["TODAY"]())
    except records.RecordNotFound:
        abort(404)
    except (records.ActionNotAvailable, records.ValidationError) as error:
        if back and isinstance(error, records.ActionNotAvailable):
            return redirect(f"{back}?changed=1")
        if isinstance(error, records.ValidationError):  # e.g. "Returned on can't be before Lent on."
            columns = info.table.columns
            said = [m if m[:1].isupper() else f"{display.column_label(info, columns[f])} {m}" if f in columns else m
                    for f, m in error.problems.items()]
            message = "Nothing was changed. " + " ".join(said)
        else:
            message = str(error)
        record = store.get(table, record_id)
        return _render_form(info, store, record, {"_form": message}, False, record=record, status=409)
    if back:
        return redirect(action_form.back_with(back, table, record_id, op=op))
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, op=op))


@pages.post("/t/<table>/<int:record_id>/restore")
def restore_record(table, record_id):
    info, store = _info(table), _store()
    try:
        store.restore(table, record_id)
    except records.RecordNotFound:
        abort(404)
    except records.ValidationError as error:  # e.g. a feeding whose Stock out can't be taken again (decision 0182)
        record = store.get(table, record_id, include_deleted=True)
        if gone := erase_page.erased_page(store, info, record, 409):  # decision 0335
            return gone
        message = " ".join(m if m[:1].isupper() or k in ("restore", "delete", "_stock") else f"{k.capitalize()} {m}"
                           for k, m in error.problems.items())
        return _render_form(info, store, record, {"_form": f"Nothing was restored. {message}"}, False, record=record,
                            status=409)
    return redirect(url_for("pages.edit_record", table=table, record_id=record_id, restored="1"))


from dashboard.web import action_form, count  # noqa: E402,F401 - adds action forms and "Count this batch" to these pages
from dashboard.web import unit_change_page  # noqa: E402,F401 - Change unit (decision 0163)
from dashboard.web import takes_from_form  # noqa: E402 - taken from Stock on the feeding form (decision 0182)
from dashboard.web import erase_page  # noqa: E402 - Erase for good (decision 0335)
from dashboard.web import held_detail_page  # noqa: E402 - Replace this detail (decision 0303)
from dashboard.web import ledger_set_aside  # noqa: E402 - Set aside on a yearly cost (decision 0326)
from dashboard.web import on_order_pages  # noqa: E402 - On order and Received (decision 0324)
from dashboard.web import list_filter_pages  # noqa: E402 - Filter a list in plain words (decision 0394)
from dashboard.web import list_sort_pages  # noqa: E402 - Sort a list by columns and save the sort (decision 0380)
from dashboard.web import stock_split_pages  # noqa: E402 - Use across batches (decision 0370)
