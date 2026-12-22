"""Seasonal checklists (decision 0188): the page to switch each one on or off, its section under This month in its season, Done for this season and Undo."""
from __future__ import annotations

from datetime import date
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import dates, seasonal, settings
from dashboard.core.country_packs import source_due

seasonal_pages = Blueprint("seasonal_pages", __name__)
PAGE = "/to-do/seasonal"
BACKS = (PAGE, "/to-do/month")  # a press returns only to one of these, never elsewhere
STALE = {"season": "That season has ended. Nothing was saved.",
         "off": "This checklist is switched off. Nothing was saved.",
         "gone": "That changed while you were looking at it. Nothing was saved."}


def _conn():
    return current_app.config["CONNECT"]()


def _registry():
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _today() -> date:
    return current_app.config["TODAY"]()


def months_words(checklist: seasonal.Checklist) -> str:
    """"September to November"."""
    first, *_, last = checklist.months
    return f"{dates.MONTHS[first - 1]} to {dates.MONTHS[last - 1]}"


def _source(item: seasonal.Item, style: str) -> dict | None:
    if item.source is None:
        return None
    return {"title": item.source.title, "url": item.source.url,
            "checked": dates.show(item.source.checked, style),
            "due": source_due(item.source.checked, _today())}


def month_section(conn, registry, today: date, style: str) -> dict:
    """What This month shows: the switched-on checklists in their season, and whether any are offered at all."""
    country = settings.get(conn, "household.country")
    shown = []
    for entry in seasonal.this_month(conn, registry, country, today):
        checklist = entry["checklist"]
        items = [{"key": item.key, "words": item.words, "source": _source(item, style),
                  "done": {"on": dates.show(tick["done_on"], style), "row": tick["id"]} if tick else None}
                 for item, tick in entry["items"]]
        shown.append({"key": checklist.key, "title": checklist.title, "about": checklist.about,
                      "season": entry["season"], "months": months_words(checklist), "entries": items, "total": len(items),
                      "open": sum(1 for i in items if not i["done"])})
    return {"shown": shown, "offered": bool(seasonal.for_country(registry, country))}


def notice(registry) -> dict | None:
    """The line after a press: Done for this season with Undo, put back, or why nothing was saved."""
    said = request.args.get("seasonal")
    if said == "stale":
        return {"words": STALE.get(request.args.get("why"), STALE["gone"]), "problem": True}
    if said == "undone":
        return {"words": "Put back: not done for this season."}
    if said == "same":
        return {"words": "Already done for this season. Nothing changed."}
    row = request.args.get("row", type=int)
    if said == "done" and row is not None:
        return {"words": "Done for this season.", "undo": {"row": row}}
    if said in ("on", "off"):
        found = next((c for c in seasonal.checklists(registry) if c.key == request.args.get("key")), None)
        if found:
            return {"words": f"Switched on: {found.title}. It shows under This month from {months_words(found)}."
                    if said == "on" else f"Switched off: {found.title}. Anything you ticked is kept."}
    return None


@seasonal_pages.get(PAGE)
def page():
    """Every seasonal checklist for the household's country, each with its months, items, sources and a switch."""
    conn, registry = _conn(), _registry()
    country = settings.get(conn, "household.country")
    style, today = dates.household_style(conn), _today()
    chosen = seasonal.switched_on(conn)
    lists = [{"key": c.key, "title": c.title, "about": c.about, "months": months_words(c), "on": c.key in chosen,
              "now": seasonal.season_start(c, today) is not None,
              "entries": [{"words": i.words, "source": _source(i, style)} for i in c.items]}
             for c in seasonal.for_country(registry, country)]
    countries = sorted({c.country for c in seasonal.checklists(registry)})
    return render_template("seasonal.html", lists=lists, country=country, countries=countries,
                           notice=notice(registry), path=PAGE)


def _back(**args) -> str:
    back = request.form.get("back", "")
    back = back if back in BACKS else PAGE
    return f"{back}?{urlencode(args)}#seasonal"


@seasonal_pages.post(f"{PAGE}/switch")
def switch():
    """Switch one checklist on or off. A checklist from another country is not offered here."""
    conn, registry = _conn(), _registry()
    key = request.form.get("key", "")
    if key not in {c.key for c in seasonal.for_country(registry, settings.get(conn, "household.country"))}:
        abort(404)
    on = request.form.get("on") == "1"
    seasonal.switch(conn, key, on)
    return redirect(_back(seasonal="on" if on else "off", key=key), 303)


@seasonal_pages.post(f"{PAGE}/done")
def done():
    """Done for this season: one item ticked, dated today, from This month or this page. A second press saves nothing."""
    conn, registry = _conn(), _registry()
    found = seasonal.find_item(registry, settings.get(conn, "household.country"), request.form.get("item", ""))
    if found is None:
        return redirect(_back(seasonal="stale", why="gone"), 303)
    checklist, item = found
    try:
        row = seasonal.tick(conn, checklist, item, request.form.get("season", ""), _today())
    except seasonal.SeasonalError:
        why = "off" if checklist.key not in seasonal.switched_on(conn) else "season"
        return redirect(_back(seasonal="stale", why=why), 303)
    if row is None:
        return redirect(_back(seasonal="same"), 303)
    return redirect(_back(seasonal="done", row=row), 303)


@seasonal_pages.post(f"{PAGE}/undo")
def undo():
    """Undo one tick that holds now; it is kept in history. A second press changes nothing."""
    row = request.form.get("row", type=int)
    if row is None or seasonal.undo(_conn(), row) is None:
        return redirect(_back(seasonal="stale", why="gone"), 303)
    return redirect(_back(seasonal="undone"), 303)
