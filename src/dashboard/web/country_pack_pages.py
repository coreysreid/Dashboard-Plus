"""The country pack page (decision 0193) and the pack's lines for the emergency sheet and Needs attention: each item link-first, with its check date."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, current_app, render_template

from dashboard.core import country_packs, dates, drills, settings

country_pack_pages = Blueprint("country_pack_pages", __name__)
PAGE = "/country-pack"


def _conn():
    return current_app.config["CONNECT"]()


def _today() -> date:
    return current_app.config["TODAY"]()


def _source(source: country_packs.Source, style: str) -> dict:
    return {"url": source.url, "site": source.host, "checked": dates.show(source.checked, style)}


def water_words(water: country_packs.Water) -> str:
    """"1 US gallon a person a day (about 3.8 litres)" or "3 litres a person a day"."""
    unit = water.unit if water.unit == "litres" or water.amount == 1 else f"{water.unit}s"
    words = f"{water.amount:g} {unit} a person a day"
    return words if water.unit == "litres" else f"{words} ({country_packs.litres_words(water.litres)})"


def view(conn, today: date) -> dict:
    """Everything the pack page, the sheet and Needs attention say, read from the household's country."""
    country = settings.get(conn, "household.country") or ""
    style = dates.household_style(conn)
    pack = country_packs.for_country(country)
    out = {"country": country, "pack": None, "countries": country_packs.countries()}
    if pack is None:
        return out
    out["pack"] = {
        "checked": dates.show(pack.checked, style), "due": pack.due(today),
        "numbers": [{"number": n.number, "service": n.service, "source": _source(n.source, style)} for n in pack.numbers],
        "bodies": [{"name": b.name, "about": b.about, "source": _source(b.source, style)} for b in pack.bodies],
        "water": {"words": water_words(pack.water), "about": pack.water.about,
                  "source": _source(pack.water.source, style)} if pack.water else None,
        "question": pack.local_question, "question_source": _source(pack.local_source, style), "reuse": pack.reuse}
    return out


def sheet_numbers(conn, registry, today: date) -> dict:
    """The emergency numbers a printed sheet shows: the country pack's, else the readiness module's own checked
    number (decision 0108) while a pack has none; an empty list means "call your local emergency number"."""
    found = view(conn, today)
    style = dates.household_style(conn)
    numbers = found["pack"]["numbers"] if found["pack"] else []
    if not numbers and found["country"]:
        for prompt_set in drills.drill_sets(registry).values():
            number = prompt_set.emergency.get(found["country"])
            if number:
                src = number["source"]
                numbers = [{"number": number["number"], "service": "Emergency services",
                            "source": {"url": src["url"], "site": country_packs.Source(src["url"], src["checked"]).host,
                                       "checked": dates.show(src["checked"], style)}}]
                break
    return {**found, "numbers": numbers}


@country_pack_pages.route(PAGE)
def country_pack():
    return render_template("country_pack.html", **view(_conn(), _today()))
