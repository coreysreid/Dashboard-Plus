"""Group the home page by area, each module's main lists shown large and its other lists as one line of links, and list Home's cards with stable keys and the Days meter (0266)."""
from __future__ import annotations

from dashboard.core.modules import HOME_PLACES
from dashboard.web.display import add_words, empty_hint, table_title

# The areas a household meets first, in the order of decision 0056. Any other module follows, A to Z by title.
HOUSEHOLD_FIRST = ("people", "stock", "home_layout", "medical", "pets")


def home_places(module) -> dict[str, str]:
    """Where each of a module's tables sits on the home page: "main" (large) or "more" (the line of links).

    A table says so with `home` in labels.toml. Tables that say nothing are "more", except that when
    no table asks to be "main" the first table that says nothing is.
    """
    labels = (module.labels or {}).get("tables", {})
    said = {name: labels.get(name, {}).get("home") for name in module.tables}
    places = {name: value if value in HOME_PLACES else "more" for name, value in said.items()}
    if "main" not in places.values():
        first = next((name for name, value in said.items() if value is None), None)
        if first is not None:
            places[first] = "main"
    return places


def position(group: dict) -> tuple:
    """Where an area sits: the household's first areas in their own order, then the rest A to Z."""
    known = group["name"] in HOUSEHOLD_FIRST
    return (0, HOUSEHOLD_FIRST.index(group["name"]), "") if known else (1, 0, group["title"].lower())


def home_groups(registry: dict, count, sheets: list[dict]) -> list[dict]:
    """One group per switched-on module, household areas first, each with its main and other lists and its sheets.

    `count` gives the number of records in a table, by its real name.
    """
    from dashboard.web.bar_pages import whole_list_links  # charts of a whole list, like Spent per month (0128)
    from dashboard.web.ledger_pages import links as ledger_links
    from dashboard.web.side_menu import opens_on
    from dashboard.core import drills, questions  # only where their page opens: not when the answers are another person's list (0387)
    asks, practices = questions.prompt_sets(registry), drills.drill_sets(registry)
    groups: dict[str, dict] = {}
    charts = whole_list_links(registry)
    for name, info in registry.items():
        if info.table.private:  # private history, such as medicine doses, is never on Home (decision 0120)
            continue
        module = info.module
        group = groups.get(module.name)
        if group is None:
            group = groups[module.name] = {
                "name": module.name, "title": module.title, "main": [], "more": [],
                "places": home_places(module), "sheets": [s for s in sheets if s["module"] == module.name],
                "questions": f"/questions/{module.name}" if module.name in asks else None,
                "drills": f"/drills/{module.name}" if module.name in practices else None,
                "charts": [c for c in charts if registry[c["table"]].module.name == module.name],
                "ledger": ledger_links(registry, module.name)}  # Money's own pages (decision 0147)
        entry = {"name": name, "href": opens_on(name), "title": table_title(info), "module": module.title, "count": count(name),
                 "empty": empty_hint(info), "add": add_words(info)}
        group[group["places"][info.table.name]].append(entry)

    return sorted(groups.values(), key=position)


# Home's cards that a detail level may leave out (decision 0379), and the feature each belongs to.
CARD_FEATURES = {"questions": "questions", "my_view": "my_views", "week": "week", "noticed": "noticed",
                 "last_month": "months"}


def cards_at_level(cards: list[dict]) -> list[dict]:
    """The cards of Home this person's detail level shows. A saved arrangement keeps the place of one left out."""
    from dashboard.web.settings_detail_page import shows
    return [c for c in cards if c["kind"] not in CARD_FEATURES or shows(CARD_FEATURES[c["kind"]])]


def days_meter(supply):
    """Days of a supply against its aim as one bar and a dashed line (decision 0266), only when days are worked out;
    the card's own words say the same."""
    if getattr(supply, "days", None) is None or not getattr(supply, "target_days", None):
        return None
    from dashboard.web import charts
    days, aim = round(supply.days, 1), supply.target_days
    return charts.meter(
        f"meter-{supply.table.replace('__', '-')}", f"Days of {supply.label} against the aim",
        f"About {charts.number_text(days)} days of {supply.label}; the aim is {charts.number_text(aim)} days.",
        days, aim, "days")


def home_cards(*, tables: list[dict], suggestions: int, asked: list, to_do, daily_cards: list, my_home,
               attention, groups: list[dict], my_views: list = (), week=None, noticed=None,
               last_month=None, plan_count=None) -> list[dict]:
    """Home's cards in today's order (decisions 0153 and 0179), each with a key that stays the same as the data changes,
    its id on the page, its title (for the Arrange Home buttons) and its own width in grid columns.

    A card with nothing to say is left out, but its key never depends on what it says: Start here is
    `start-here` whichever list it offers, an area is `area:<module>`, a log of the day `daily:<list>`."""
    def card(key, kind, id_, title, item=None):
        return {"key": key, "kind": kind, "id": id_, "title": title, "width": 1, "item": item}

    found = []
    # Only an area's main list is a first step: one that fills up by itself, such as Money back, is not (decision 0387).
    later = {t["name"] for g in groups for t in g.get("more", ())}
    start = next((t for t in tables if t["name"] not in later and t["empty"] and t["count"] == 0), None)
    if start:
        found.append(card("start-here", "start", "start-here", "Start here", start))
    if suggestions:
        found.append(card("helpers", "helpers", "helpers", "Waiting on Review", suggestions))
    if asked:
        found.append(card("questions", "questions", "asked", "Have you thought about…?", asked))
    if to_do:
        found.append(card("things-to-do", "to_do", "to-do", "Things to do", to_do))
    found += [card(f"daily:{d['table']}", "daily", f"daily-{d['table']}", d["title"], d) for d in daily_cards]
    if plan_count:  # the optional count of planned doses not yet recorded today (decision 0348): a number, never a name
        found.append(card("planned-doses", "plan_count", "planned-doses", "Planned doses", plan_count))
    if my_home:
        found.append(card("my-home", "my_home", "my-home", "Your home", my_home))
    # Each view pinned on Home (decision 0155), keyed by its number, never its name, so a rename keeps its place.
    found += [card(f"view:{v['id']}", "my_view", f"my-view-{v['id']}", v["name"], v) for v in my_views]
    if attention and (attention["low"] or attention.get("getting_low") or attention["expiring"] or attention["supplies"] or attention["gaps"]
                      or attention.get("weights")):
        for s in attention["supplies"]:
            found.append(card(f"supplies:{s.table}", "supplies", f"supplies-{s.table}", f"Days of {s.label}", s))
            found[-1]["meter"] = days_meter(s)
        found.append(card("needs-attention", "attention", "needs-attention", "Needs attention", attention))
    if week:  # This week at a glance (decision 0179): after Needs attention, so a phone meets that first
        found.append(card("week-glance", "week", "week-glance", "This week at a glance", week))
    if noticed and noticed["shifts"]:  # Noticed in your records on Home (decision 0225): only when there is one to ask
        found.append(card("noticed", "noticed", "noticed", "Noticed in your records", noticed))
    if last_month:  # Last month in your records (decision 0242): early in a month, only when there is a figure
        found.append(card("last-month", "last_month", "last-month", "Last month in your records", last_month))
    found += [card(f"area:{g['name']}", "area", f"home-area-{g['name']}", g["title"], g) for g in groups]
    return found
