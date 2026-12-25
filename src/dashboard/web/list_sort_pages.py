"""Sorting a list like a sheet and saving a sort as a view (decision 0380): the levels asked for, the "Sort by" box, and the saved view chips and their forms."""
from __future__ import annotations

from urllib.parse import urlencode

from flask import abort, current_app, redirect, request

from dashboard.core import list_filters, list_sorting, list_views
from dashboard.web import display
from dashboard.web.pages import _info, _store, pages

WORDS = {"text": ("A to Z", "Z to A"), "longtext": ("A to Z", "Z to A"), "choice": ("A to Z", "Z to A"),
         "link": ("A to Z", "Z to A"), "date": ("Oldest first", "Newest first"),
         "datetime": ("Oldest first", "Newest first"), "boolean": ("No first", "Yes first")}
NUMBERS = ("Low to high", "High to low")


def _uid() -> str | None:
    """Whose saved views these are: the signed-in person's, or nobody's (the household's) while nobody signs in."""
    viewer = current_app.config["VIEWER"]()
    return viewer.uid or None


def sortable(info, store) -> dict:
    """The columns a list may be sorted by, in the order the list shows them: never a private column (the order alone
    could give its values away) nor a link into a list that is switched off (decision 0115)."""
    off = store.off_links(info)
    found = {c.name: c for c in display.list_columns(info) if not c.sensitive and c.name not in off}
    return found


def way(column, backwards: bool) -> str:
    """"A to Z" or "Z to A" for words, "Low to high" for numbers, "Oldest first" for dates."""
    return (WORDS.get(column.type) or NUMBERS)[1 if backwards else 0]


def levels(info, store) -> list[tuple[str, bool]]:
    """The sort asked for in the address or the form: `sort=name,price:desc` (the older `sort=name&desc=1` too), or
    the "Sort by" box's by1/dir1 to by3/dir3. None means the list's own order."""
    allowed = {"id"} | set(sortable(info, store))
    asked = [(request.values.get(f"by{n}", ""), request.values.get(f"dir{n}") == "desc") for n in (1, 2, 3)]
    if any(name for name, _ in asked):
        found: list[tuple[str, bool]] = []
        for name, backwards in asked:
            if name in allowed and name not in [n for n, _ in found]:
                found.append((name, backwards))
        return found
    return list_sorting.parse(request.values.get("sort", ""), allowed, request.values.get("desc") == "1")


def _address(info, found, conditions=()) -> str:
    query = ({"sort": list_sorting.encode(found)} if found else {}) | list_filters.params(conditions)
    return f"/t/{info.name}" + (f"?{urlencode(query)}" if query else "")


def panel(info, store, found, problem: str | None = None, conditions=(), allowed=None) -> dict:
    """What the list page shows about sorting: the heading links, the plain list of active levels, the "Sort by" box
    choices and the saved view chips. Every link keeps the filters in use (decision 0394); `allowed` is the columns a
    saved view's filters may still use."""
    columns = sortable(info, store)
    encoded = list_sorting.encode(found)
    saved = list_views.listing(store.conn, info.name, _uid())
    first = found[0] if found else None
    heads = {}
    for name, column in columns.items():
        backwards = first == (name, False)  # pressing a heading turns the main sort around
        heads[name] = {"href": "?" + urlencode({"sort": list_sorting.encode([(name, backwards)])} | list_filters.params(conditions)),
                       "state": ("ascending" if not first[1] else "descending") if first and first[0] == name else None,
                       "arrow": ("↑" if not first[1] else "↓") if first and first[0] == name else "",
                       "spoken": (f"sorted {way(column, first[1]).lower()}" if first and first[0] == name else
                                  f"sort {way(column, False).lower()}")}
    named = {"id": None, **columns}
    active = [{"label": "Order added" if n == "id" else display.column_label(info, columns[n]),
               "way": "Oldest first" if n == "id" and not b else "Newest first" if n == "id" else way(columns[n], b)}
              for n, b in found if n in named]
    choices = [{"name": n, "label": display.column_label(info, c)} for n, c in columns.items()]
    return {"heads": heads, "active": active, "encoded": encoded, "choices": choices, "reset": f"/t/{info.name}",
            "levels": [{"n": i + 1, "name": found[i][0] if i < len(found) else "",
                        "backwards": found[i][1] if i < len(found) else False} for i in range(list_sorting.MAX_LEVELS)],
            "views": [_chip(info, v, columns, allowed or {}, encoded, conditions) for v in saved],
            "hidden": list_filters.params(conditions), "reset_sort": _address(info, [], conditions),
            "problem": problem, "person": bool(_uid())}


def _chip(info, view, columns, allowed, encoded, conditions) -> dict:
    """A saved view as a button: its sort and its filters (those that can still be used) in one address."""
    kept = list_filters.decode(view["filters"], allowed)
    return dict(view, href=_address(info, list_sorting.parse(view["sort"], set(columns) | {"id"}), kept),
                current=view["sort"] == encoded and kept == list(conditions), filtered=bool(kept))


def _back(info, found, problem: str | None = None):
    """Show the list again, with the problem in words when something was refused (nothing is saved then)."""
    if problem is None:
        from dashboard.web import list_filter_pages
        return redirect(_address(info, found, list_filter_pages.asked(info, _store())[0]))
    from dashboard.web.pages import grid_with_problem
    return grid_with_problem(info, problem)


def _setup(table):
    info, store = _info(table), _store()
    if info.table.private:
        abort(404)  # a private list is never sorted nor does it have views (decision 0121)
    return info, store


@pages.post("/t/<table>/views")
def save_list_view(table):
    """Save the sort on the page under a name, for this person."""
    from dashboard.web import list_filter_pages
    info, store = _setup(table)
    found = levels(info, store)
    conditions, left_out = list_filter_pages.asked(info, store)
    if left_out:
        return _back(info, found, " ".join(left_out) + " Nothing was saved.")
    try:
        list_views.save(store.conn, info.name, _uid(), request.form.get("name"), found, conditions)
    except list_views.ViewProblem as error:
        return _back(info, found, str(error))
    return _back(info, found)


@pages.post("/t/<table>/views/<int:view_id>/rename")
def rename_list_view(table, view_id):
    """Give one saved view a new name."""
    info, store = _setup(table)
    found = levels(info, store)
    try:
        list_views.rename(store.conn, view_id, info.name, _uid(), request.form.get("name"))
    except list_views.ViewProblem as error:
        return _back(info, found, str(error))
    return _back(info, found)


@pages.post("/t/<table>/views/<int:view_id>/delete")
def delete_list_view(table, view_id):
    """Delete one saved view; the list and its records are not touched."""
    info, store = _setup(table)
    found = levels(info, store)
    try:
        list_views.delete(store.conn, view_id, info.name, _uid())
    except list_views.ViewProblem as error:
        return _back(info, found, str(error))
    return _back(info, found)
