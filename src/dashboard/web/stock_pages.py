"""The Stock page (decision 0412): Needs action, By place, By category and the Table, with the same category filter and search in each; and how food is sorted (decision 0406), with one page to sort what is not sorted yet."""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import fraud_guard, list_filters, records, settings, stock_views as views
from dashboard.core.units import unit_for
from dashboard.web import display

stock_pages = Blueprint("stock_pages", __name__)
HERE, TABLE, SORT_FOOD, FOOD_SETTING = "/stock", f"/t/{views.ITEMS}", "/stock/sort-food", "/settings/food"
VIEWS = (("needs", "Needs action"), ("place", "By place"), ("category", "By category"), ("table", "Table"))
OPEN_ALL = 200  # with more rows than this, By place and By category open one group at a time
SORT_AT_ONCE = 100
NO_PLACE = "none"
WAYS = {"one": ("One Food category", "The place says whether it is in the fridge, the freezer or a cupboard."),
        "group": ("Fresh, Frozen and Dry food", "Three categories. Dry food includes tins, jars and packets."),
        "type": ("Types of food", "")}  # its list of types is said on the page


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _items_list(store):
    """The list of Stock items, or a 404 while Stock is off or this person may not see it."""
    return store.registry.get(views.ITEMS) or abort(404)


def address(info, view: str, category: str = "", words: str = "", group: str = "") -> str:
    """Where a view opens with this category and search. Needs action is the page's own address, so nothing is remembered."""
    if view == "table":
        asked = list_filters.params(views.conditions(info, category, words))
        return TABLE + ("?" + urlencode(asked) if asked else "")
    asked = {k: v for k, v in (("view", "" if view == "needs" else view), ("category", category), ("q", words),
                               ("group", group)) if v}
    return HERE + ("?" + urlencode(asked) if asked else "")


def came_from(value: str | None) -> str | None:
    """The Stock view a record was opened from, or None. Only the Stock page's own addresses are ever gone back to."""
    parts = urlsplit(value or "")
    if parts.scheme or parts.netloc or parts.path not in (HERE, TABLE) or len(value) > 600:
        return None
    query = urlencode(parse_qsl(parts.query))
    return parts.path + (f"?{query}" if query else "")


def back_to_stock(info) -> str | None:
    """For an item's page: the view it was opened from, else the Stock page. None for any other list's records."""
    return (came_from(request.values.get("from")) or HERE) if info.name == views.ITEMS else None


def _words(value: str | None) -> str:
    words = " ".join((value or "").split())[:list_filters.MAX_VALUE]
    return "" if fraud_guard.check(words, None) else words


def _amount(value, unit: str) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".") or "0"
    return f"{text} {unit_for(value, unit)}" if unit else text


def _chips(info, view: str, category: str, words: str, items: list) -> list[dict]:
    """All, then each category that has something here, each with how many this view would show."""
    counts: dict[str, int] = {}
    for item in items:
        counts[item.category] = counts.get(item.category, 0) + 1
    found = [{"href": address(info, view, "", words), "words": "All", "count": len(items), "on": not category}]
    return found + [{"href": address(info, view, key, words), "words": label, "count": counts.get(key, 0), "on": key == category}
                    for key, label in views.categories(info) if counts.get(key) or key == category]


def _tabs(info, view: str, category: str, words: str, needing: int | None, places: bool) -> list[dict]:
    return [{"href": address(info, key, category, words), "words": label, "on": key == view,
             "count": needing if key == "needs" else None} for key, label in VIEWS if key != "place" or places]


def _bar(item) -> dict | None:
    """How much there is against the item's own limit, on a scale of at least twice the limit so the marker is seen."""
    if not item.keep:
        return None
    top = max(item.have, item.keep * 2)
    return {"fill": round(100 * min(max(item.have, 0) / top, 1), 1), "mark": round(100 * item.keep / top, 1)}


def _row(item, paths: dict, back: str, coming: dict, there: float | None = None) -> dict:
    """One item in words, with the bar beside them. `there` is how much of it is in the place it is listed under."""
    labels = (["Use soon"] if item.due else []) + ([{"low": "Buy more", "getting": "Getting low"}[item.low]] if item.low else [])
    places = sorted(paths[p] for p, _ in item.places if p in paths)
    due = item.due
    if due and item.due_amount is not None and item.due_amount < item.have:
        due = f"{_amount(item.due_amount, item.unit)} of it {due}"
    if due and item.due_more:
        due += f", and {item.due_more} more batch{'' if item.due_more == 1 else 'es'} soon after"
    return {"name": item.name + (" (sample)" if item.sample else ""), "href": f"{TABLE}/{item.id}?{urlencode({'from': back})}",
            "labels": labels, "place": ", ".join(places), "amount": _amount(item.have, item.unit),
            "there": _amount(there, item.unit) if there is not None and there != item.have else None,
            "limit": _amount(item.keep, item.unit) if item.keep else None, "bar": _bar(item), "due": due,
            "on_order": coming.get(item.id)}


def _by_place(items, paths) -> list[tuple[str, str, list]]:
    groups: dict = {}
    for item in items:
        for place, amount in item.places or [("gone", None)]:
            groups.setdefault(place if place in paths or place == "gone" else None, []).append((item, amount))
    named = sorted((p for p in groups if isinstance(p, int)), key=lambda p: list_filters.fold(paths[p]))
    return ([(str(p), paths[p], groups[p]) for p in named]
            + ([(NO_PLACE, "No place recorded", groups[None])] if None in groups else [])
            + ([("gone", "None left", groups["gone"])] if "gone" in groups else []))


def _by_category(info, items) -> list[tuple[str, str, list]]:
    groups: dict = {}
    for item in items:
        groups.setdefault(item.category, []).append((item, None))
    order = views.categories(info)
    return [(key, words, groups[key]) for key, words in order if key in groups] + [
        (key, "No category", rows) for key, rows in groups.items() if key not in dict(order)]


def _narrow(info, items: list, category: str, words: str) -> tuple[list, list]:
    """(what the search leaves, for the counts; what the category leaves of that)."""
    found = views.searched(items, words)
    return found, [i for i in found if i.category == category] if category else found


def _coming(store, info, items: list) -> dict[int, str]:
    """What is on order for these items, in words, so nothing is bought twice (decision 0324)."""
    from dashboard.web import on_order_pages
    return on_order_pages.grid_cells(store, info, [i.id for i in items]) or {}


@stock_pages.get(HERE)
def page():
    store = _store()
    info = _items_list(store)
    view = request.args.get("view", "needs")
    view = view if view in dict(VIEWS) else "needs"
    category = request.args.get("category", "")
    category = category if category in dict(views.categories(info)) else ""
    words = _words(request.args.get("q"))
    if view == "table":
        return redirect(address(info, "table", category, words))
    paths = views.place_paths(store.conn, store.registry)
    if view == "place" and views.PLACES not in store.registry:
        view = "needs"
    everything = views.read(store.conn, store.registry, current_app.config["TODAY"]())
    soon, buy = views.needs_action(everything)
    found, shown = _narrow(info, soon + buy if view == "needs" else everything, category, words)
    group = request.args.get("group", "")
    back = address(info, view, category, words, group)
    if view == "needs":
        coming = _coming(store, info, shown)
        soon_ids = {i.id for i in soon}
        sections = [("soon", "Use soon", [(i, None) for i in shown if i.id in soon_ids]),
                    ("buy", "Buy more", [(i, None) for i in shown if i.id not in soon_ids])]
    else:
        coming = {}
        sections = _by_place(shown, paths) if view == "place" else _by_category(info, shown)
    one_at_a_time = view != "needs" and sum(len(rows) for _k, _w, rows in sections) > OPEN_ALL
    groups = [{"key": key, "title": title, "count": len(rows),
               "href": address(info, view, category, words, key) + f"#group-{key}" if one_at_a_time and key != group else None,
               "rows": [_row(i, paths, back, coming, there) for i, there in rows] if not one_at_a_time or key == group else []}
              for key, title, rows in sections if rows]
    from dashboard.web.receipt_pages import offered as receipt_offered
    return render_template("stock.html", info=info, view=view, view_words=dict(VIEWS)[view], words=words, category=category,
                           tabs=_tabs(info, view, category, words, len(soon) + len(buy), views.PLACES in store.registry),
                           chips=_chips(info, view, category, words, found), groups=groups, total=len(everything),
                           shown=len(shown), narrowed=bool(category or words), clear=address(info, view),
                           by_place=address(info, "place"), search_to=HERE, hidden=_hidden(info, view, category),
                           category_words=dict(views.categories(info)).get(category), add=display.add_words(info),
                           receipt_link=receipt_offered(store.registry, info), below=any(i.low == "low" for i in shown),
                           not_sorted=len(views.unsorted(store.conn, info)))


def _hidden(info, view: str, category: str) -> dict:
    """What the search box sends along with the words typed: the view and the category in use."""
    return {k: v for k, v in (("view", "" if view == "needs" else view), ("category", category)) if v}


def on_table(store, info, asked: list) -> dict | None:
    """The same views, filters and search above the Table, which is the list of Stock items as it always was."""
    if info.name != views.ITEMS:
        return None
    category, words = views.narrowing(info, asked)
    everything = views.read(store.conn, store.registry, current_app.config["TODAY"]())
    soon, buy = views.needs_action(everything)
    return {"tabs": _tabs(info, "table", category, words, len(soon) + len(buy), views.PLACES in store.registry),
            "chips": _chips(info, "table", category, words, views.searched(everything, words)), "words": words,
            "search_to": HERE, "hidden": _hidden(info, "table", category),
            "back": address(info, "table", category, words)}


# ----- how food is sorted (decision 0406) -----------------------------------------------------------------------------

def _food_page(store, problem: str | None = None, status: int = 200):
    info = _items_list(store)
    kinds = next(c for c in info.table.columns.values() if c.used_when.get("is") == "type").choices
    ways = [{"key": key, "words": words, "help": help_ or ", ".join(c.label for c in kinds) + "."}
            for key, (words, help_) in WAYS.items()]
    return render_template("stock_food.html", ways=ways, chosen=settings.household_choice(store.conn, views.SORTING),
                           saved=request.args.get("saved") == "1", problem=problem,
                           not_sorted=len(views.unsorted(store.conn, info))), status


@stock_pages.get(FOOD_SETTING)
def food_setting():
    return _food_page(_store())


@stock_pages.post(FOOD_SETTING)
def save_food_setting():
    store = _store()
    _items_list(store)
    way = request.form.get("way")
    if way not in WAYS:
        return _food_page(store, "Choose one of the three ways. Nothing was changed.", 400)
    settings.put(store.conn, f"household.{views.SORTING}", way)
    return redirect(FOOD_SETTING + "?saved=1", 303)


def _sort_page(store, problem: str | None = None, status: int = 200):
    info = _items_list(store)
    kind = views.finer(info)
    if kind is None:
        return redirect(FOOD_SETTING)
    waiting = views.unsorted(store.conn, info)
    done = request.args.get("sorted", "")
    return render_template("stock_sort_food.html", rows=waiting[:SORT_AT_ONCE], more=max(0, len(waiting) - SORT_AT_ONCE),
                           choices=kind.choices, problem=problem,
                           done=int(done) if done.isdecimal() and len(done) < 6 else None), status


@stock_pages.get(SORT_FOOD)
def sort_food():
    return _sort_page(_store())


@stock_pages.post(SORT_FOOD)
def save_sorted_food():
    """Each item given a kind here is saved as an ordinary change, with its line in History. Its place, amounts and
    batches are not touched. One left as it is stays not sorted yet; one sorted meanwhile by somebody else is left alone."""
    store = _store()
    info = _items_list(store)
    kind = views.finer(info)
    if kind is None:
        return redirect(FOOD_SETTING, 303)
    allowed, waiting = {c.key for c in kind.choices}, {r["id"] for r in views.unsorted(store.conn, info)}
    chosen = {int(name[5:]): value for name, value in request.form.items()
              if name.startswith("kind_") and name[5:].isdecimal() and value in allowed}
    if not chosen:
        return _sort_page(store, "Choose a kind for at least one item. Nothing was changed.", 400)
    done = [item for item in chosen if item in waiting]
    for item in done:
        store.update(views.ITEMS, item, {kind.name: chosen[item]})
    return redirect(f"{SORT_FOOD}?sorted={len(done)}", 303)
