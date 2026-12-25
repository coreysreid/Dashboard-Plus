"""The country pack page (decisions 0193 and 0363) and the pack's lines for the emergency sheet and Needs attention: each item link-first, with its check date."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import country_packs, dates, drills, pack_layers, settings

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


def _layer(layer: pack_layers.Layer, style: str, today: date) -> dict:
    return {"kind": layer.kind, "area": layer.area, "checked": dates.show(layer.checked, style),
            "due": layer.due(today), "reuse": layer.reuse, "status": layer.status, "review_by": dates.show(layer.review_by, style),
            "numbers": [{"number": n.number, "service": n.service, "source": _source(n.source, style)}
                        for n in layer.numbers],
            "bodies": [{"name": b.name, "about": b.about, "source": _source(b.source, style)} for b in layer.bodies]}


def _folder():
    return current_app.config.get("PACK_FOLDER", country_packs.FOLDER)


def view(conn, today: date, folder=country_packs.FOLDER) -> dict:
    """Everything the pack page, the sheet and Needs attention say, read from the household's country. The state
    and council layers (decision 0363) are added only once the household has picked them: until then the page,
    the sheet and Needs attention show the national layer alone."""
    country = settings.get(conn, "household.country") or ""
    style = dates.household_style(conn)
    pack = country_packs.for_country(country, folder)
    out = {"country": country, "pack": None, "countries": country_packs.countries(folder), "layers": [],
           "state": "", "council": "", "state_choices": [], "council_choices": []}
    if pack is None:
        return out
    out["state"], out["council"] = pack_layers.chosen(conn, country, folder)
    out["state_choices"] = pack_layers.states(country, folder)
    out["council_choices"] = pack_layers.councils(country, folder=folder)
    out["layers"] = [_layer(l, style, today) for l in pack_layers.layers_for(country, out["state"], out["council"], folder)]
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
    number (decision 0108) while a pack has none; an empty list means "call your local emergency number".
    `layers` holds the state and council the household picked (decision 0385), and is empty until it picks."""
    found = view(conn, today, _folder())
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
    return render_template("country_pack.html", message=request.args.get("message", ""),
                           **view(_conn(), _today(), _folder()))


@country_pack_pages.route(PAGE + "/area", methods=["POST"])
def save_area():
    """Keep the household's optional state and council on this computer (decision 0363): a choice from the list,
    or none. It goes to no one and into no shared file."""
    conn = _conn()
    found = view(conn, _today(), _folder())
    state, council = request.form.get("state", ""), request.form.get("council", "")
    pairs = {f"{w}|{c}": (w, c) for w, c in found["council_choices"]}
    if state and state not in found["state_choices"] or council and council not in pairs:
        return redirect(PAGE + "?message=Choose+from+the+lists.", code=303)
    if council:
        if state and pairs[council][0] != state:
            return redirect(PAGE + "?message=That+council+is+not+in+that+state.", code=303)
        state, council = pairs[council]
    settings.put(conn, pack_layers.REGION_KEY, state)
    settings.put(conn, pack_layers.COUNCIL_KEY, council)
    return redirect(PAGE + "?message=Saved+on+this+computer.", code=303)
