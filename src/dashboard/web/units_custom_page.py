"""Settings, My own conversions (decision 0383): the standard conversions, and the household's own such as 1 scoop = 25 g, each checked on a preview before it is saved, with its history and Remove."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from dashboard.core import dates, records, settings, units_custom as units, users
from dashboard.web import display

conversion_pages = Blueprint("conversion_pages", __name__)
DONE = {"added": "Saved. It is used from now on.", "removed": "Removed. Amounts already saved stay as they are."}
SHOWN = (("Weight", "g", ("kg", "oz", "lb")), ("Volume", "ml", ("tsp", "tbsp", "cup", "l", "fl oz", "pint", "gallon")),
         ("Length", "cm", ("mm", "m", "inch", "foot")))


def _conn():
    return current_app.config["CONNECT"]()


def _registry() -> dict:
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _item(text) -> tuple[str, int] | None:
    """The item chosen on the form ("stock__items:3"), or None for everything."""
    name, _, number = str(text or "").partition(":")
    if not name:
        return None
    return name, int(number) if number.isdigit() and len(number) < 16 else 0


def _items(conn, registry) -> list[dict]:
    """Every item a conversion can be for, by name, with the unit it is counted in."""
    store, found = records.Records(conn, registry), []
    for info in units.items(registry):
        unit = info.table.unit_change["unit"]
        for row in conn.execute(f"SELECT * FROM {info.name} WHERE deleted_at IS NULL"):
            found.append({"value": f"{info.name}:{row['id']}", "unit": row[unit] or "",
                          "name": display.display_name(info, dict(row), store)})
    return sorted(found, key=lambda i: i["name"].casefold())


def _for(conn, registry, item) -> str:
    """What a conversion is for, in words."""
    if item is None:
        return "Everything"
    if item[0] not in registry:
        return "An item in a list that is switched off"
    return display.Formatter(records.Records(conn, registry)).link_name(registry[item[0]], item[1])


def _page(problem: str | None = None, status: int = 200, typed: dict | None = None):
    conn, registry = _conn(), _registry()
    now, style, several = units.load(conn), dates.household_style(conn), users.more_than_one(conn)
    seen = current_app.config["LISTS_FOR_REQUEST"]()
    standard = [{"title": title, "rows": [units.words(unit, now.standard[unit][1] / now.standard[small][1], small)
                                          for unit in others if unit in now.standard]} for title, small, others in SHOWN]
    return render_template(
        "setup_conversions.html", own=[{"id": c.id, "words": c.words, "for": _for(conn, registry, c.item)} for c in now.own],
        items=_items(conn, registry), standard=standard, country=settings.get(conn, "household.country"),
        typed=typed or {}, problem=problem, step="form", done=DONE.get(request.args.get("done", "")),
        history=[{"at": dates.show(dates.saved_day(h["at"]), style), "who": display.actor_text(h["actor"], conn, several),
                  "what": f"{'added' if h['added'] else 'removed'} {h['words']}, for "
                          + (_for(conn, registry, h["item"]) if h["item"] else "everything")}
                 for h in units.history(conn, seen)]), status


@conversion_pages.get("/settings/conversions")
def page():
    return _page()


def _examples(conn, registry, found: units.Conversion) -> list[str]:
    """The conversion at work: ten of them, the other way round, and in the item's own unit."""
    with_it = units.Converter([*units.load(conn).own, found], settings.get(conn, "household.country"))
    lines = [f"{units.counted(10, found.from_unit)} = {units.counted(found.amount * 10, found.to_unit)}"]
    for small, big in (("g", "kg"), ("ml", "l")):
        if units.canonical(found.to_unit) in (small, big):
            back = with_it.factor(big, found.from_unit, found.item)
            lines.append(f"1 {big} is about {units.counted(round(back, 2), found.from_unit)}")
    if found.item:
        info = registry[found.item[0]]
        unit = conn.execute(f"SELECT {info.table.unit_change['unit']} FROM {info.name} WHERE id = ?",
                            (found.item[1],)).fetchone()[0]
        times = with_it.factor(found.from_unit, unit, found.item)
        if unit and times is None:
            lines.append(f"It is counted in {unit} in Stock, and nothing says yet how many {unit} that is")
        elif unit and units.canonical(unit) not in (units.canonical(found.from_unit), units.canonical(found.to_unit)):
            lines.append(f"1 {found.from_unit} is {units.counted(times, unit)}, the unit it is counted in")
    return lines


@conversion_pages.post("/settings/conversions")
def add():
    """step=preview checks it and shows what it means; step=save keeps it."""
    conn, registry = _conn(), _registry()
    typed = {k: request.form.get(k, "")[:100] for k in ("from_unit", "amount", "to_unit", "item")}
    try:
        values = (typed["from_unit"], typed["amount"], typed["to_unit"], _item(typed["item"]))
        if request.form.get("step") == "save":
            units.add(conn, registry, *values)
            return redirect(url_for("conversion_pages.page", done="added"))
        found = units.check(conn, registry, *values)
    except units.ConversionError as error:
        # What was refused as a card number or code is never put back on the page (decision 0141).
        kept = {k: v for k, v in typed.items() if k in ("amount", "item") or not units.fraud_guard.check(v, None)}
        return _page(str(error), 422, kept)
    return render_template("setup_conversions.html", step="preview", words=found.words, typed=typed,
                           whose=_for(conn, registry, found.item), examples=_examples(conn, registry, found))


@conversion_pages.post("/settings/conversions/<int:number>/remove")
def remove(number: int):
    try:
        units.remove(_conn(), current_app.config["LISTS_FOR_REQUEST"](), number)
    except units.ConversionError as error:
        return _page(str(error), 409)
    return redirect(url_for("conversion_pages.page", done="removed"))
