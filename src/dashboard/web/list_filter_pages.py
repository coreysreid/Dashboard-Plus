"""Filtering a list in plain words (decision 0394): the conditions asked for, the rows that pass them, and what the filter bar shows."""
from __future__ import annotations

from flask import request

from dashboard.core import dates, list_filters, list_sorting
from dashboard.web import display
from dashboard.web.list_sort_pages import sortable


def filterable(info, store) -> dict:
    """The columns a list may be filtered by: those it shows that a person may see (never a private column, a column a
    detail level or the list leaves out, nor a link into a list that is off or hidden from this person), of a kind that
    reads as words, a number, a date or yes or no. The same set goes for counts and for "is empty" (decision 0394)."""
    found = {}
    for name, column in sortable(info, store).items():
        if column.type not in list_filters.FILTERABLE:
            continue
        if column.type == "link" and _target(info, column, store) is None:
            continue
        found[name] = column
    return found


def _target(info, column, store):
    from dashboard.core.schema import target_table
    return store.registry.get(target_table(info.module.name, column))


def asked(info, store) -> tuple[list, list[str]]:
    """The conditions in the address or form, and what was left out in words."""
    if not any(request.values.get(f"fc{n}") for n in range(1, list_filters.MAX_CONDITIONS + 1)):
        return [], []  # nothing asked: no setting is read for it
    return list_filters.parse(request.values, filterable(info, store), dates.household_style(store.conn))


def keep(info, store, conditions) -> set[int] | None:
    """The ids of the rows that pass every condition, worked out in the program from the values the list shows; None
    when nothing is filtered. A hidden column is never read for it, because only `filterable` columns can be asked for."""
    if not conditions:
        return None
    columns = filterable(info, store)
    formatter = display.Formatter(store)
    rows = store.every(info.name)
    # Only a link that is tested by its words needs the names it points to; reading them all made a long list slow (0398).
    named = {c.column for c in conditions if columns[c.column].type == "link" and c.op not in list_filters.NO_VALUE}
    if named:
        formatter.prime(info, rows, only=named)
    found = set()
    for row in rows:
        for c in conditions:
            column, raw = columns[c.column], row.get(c.column)
            shown = formatter.text(info, column, raw) if column.type in list_filters.TEXTUAL and c.op not in list_filters.NO_VALUE else ""
            if not list_filters.matches(column, c, raw, shown):
                break
        else:
            found.add(row["id"])
    return found


def ordered_ids(info, store, found, kept: set[int]) -> list[int]:
    """The ids that passed, in the order the list is sorted (the sort's own words, column names checked)."""
    order = list_sorting.order_by(store.registry, info, found or [("id", False)])
    sql = f"SELECT id FROM {info.name} WHERE deleted_at IS NULL ORDER BY {order}"
    return [r[0] for r in store.conn.execute(sql) if r[0] in kept]


def _shown(column, condition, style: str) -> str:
    """The typed value the way the list would show it."""
    if condition.op in list_filters.NO_VALUE:
        return ""
    if column.type == "choice":
        return next((c.label for c in column.choices if c.key == condition.value), condition.value)
    if column.type == "boolean":
        return "Yes" if condition.value == "yes" else "No"
    if column.type == "date":
        return dates.show(condition.value, style)
    return condition.value


def panel(info, store, conditions, problems, found, matched: int | None, total: int) -> dict:
    """What a list page shows about filtering (see `build`)."""
    columns = filterable(info, store)
    style = dates.household_style(store.conn) if conditions else dates.DAY_FIRST  # only dates in use need the household's way
    return build(columns, lambda c: display.column_label(info, c), style, conditions, problems, matched, total,
                 action=f"/t/{info.name}", sort=list_sorting.encode(found),
                 unfiltered=f"/t/{info.name}" + ("?" + _query({"sort": list_sorting.encode(found)}) if found else ""))


def build(columns: dict, label, style: str, conditions, problems, matched: int | None, total: int, action: str, sort: str,
          unfiltered: str, extra: dict | None = None, typed: bool = True, idp: str = "") -> dict:
    """The filter bar's words: the box's three rows (as typed), the conditions in use in words, and how many rows are
    shown of how many. `extra` is hidden fields the form must send back (the list's name on Shared with me)."""
    slots = []
    for n in range(1, list_filters.MAX_CONDITIONS + 1):
        name = request.values.get(f"fc{n}", "") if typed else ""
        slots.append({"n": n, "column": name if name in columns else "",
                      "op": request.values.get(f"fo{n}") if typed and request.values.get(f"fo{n}") in list_filters.WORDS else "is",
                      "value": request.values.get(f"fv{n}", "")[:list_filters.MAX_VALUE] if typed else ""})
    active = [list_filters.sentence(label(columns[c.column]), columns[c.column], c, _shown(columns[c.column], c, style))
              for c in conditions]
    return {"slots": slots, "active": active, "problems": problems, "matched": matched, "total": total,
            "columns": [{"name": n, "label": label(c)} for n, c in columns.items()],
            "ops": [{"key": k, "label": v} for k, v in list_filters.WORDS.items()],
            "hidden": list_filters.params(conditions), "action": action, "sort": sort, "extra": extra or {},
            "unfiltered": unfiltered, "idp": idp}


def _query(values: dict) -> str:
    from urllib.parse import urlencode
    return urlencode(values)
