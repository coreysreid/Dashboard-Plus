"""Noticed in your records (decision 0221): every measure Analysis offers is checked for one clear shift in the last 3 months, allowing for checking them all, and each is asked about, never explained."""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import analysis, dates, outcomes, settings
from dashboard.web.chart_analysis import _choices, change_headline, near_notes, note_ask

noticed_pages = Blueprint("noticed_pages", __name__)
LOOK_BACK = 365  # the days each measure is checked over: the same "last year" as When it changed
RECENT = 91  # a shift is noticed only when its day is within the last 3 months
SHOWN = 3  # a small budget, so the page helps and doesn't nag (DESIGN 10.2)
SET_ASIDE = "analysis_noticed_set_aside"  # "Not now": kept as measure, record and day, so a new shift is asked again
KEPT = 200


def _key(choice: dict, day: date) -> str:
    return f"{choice['value']}@{day.isoformat()}"


def found(conn, registry: dict, today: date) -> dict:
    """Every measure for every record checked once over the last year; a shift counts only when it is clear after
    Holm's correction over every one checked, has at least a week of days on each side, began in the last 3 months,
    and has no note of the household's within a week of it. Newest first, at most SHOWN, and the ones set aside."""
    start = today - timedelta(days=LOOK_BACK - 1)
    checked = []
    for choice in _choices(conn, registry):
        said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
        _, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
        part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
        change = analysis.change_point(part)
        if change is not None:
            checked.append((choice, part, change))
    aside = set(settings.get(conn, SET_ASIDE, []) or [])
    style = dates.household_style(conn)
    items, set_aside = [], []
    for (choice, part, change), adjusted in zip(checked, analysis.holm([c.p for _, _, c in checked])):
        if adjusted >= 0.05 or min(len(change.before), len(change.after)) < analysis.CHANGE_SIDE_MINIMUM:
            continue
        if not 0 <= (today - change.day).days < RECENT or near_notes(conn, registry, choice, change.day):
            continue
        key = _key(choice, change.day)
        item = {"key": key, "name": choice["name"], "day": change.day,
                "headline": change_headline(f"“{choice['name']}”", change, len(part.values), part.unit, style),
                "when": dates.show(change.day.isoformat(), style), "ask": note_ask(registry, choice, change.day, style),
                "see": "/analysis/when-it-changed?" + urlencode({"first": choice["value"], "range": "1y"})
                       + "#analysis-headline"}
        (set_aside if key in aside else items).append(item)
    items.sort(key=lambda i: (i["day"], i["name"]), reverse=True)
    return {"checked": len(checked), "shifts": items[:SHOWN], "more": max(0, len(items) - SHOWN), "count": len(items),
            "aside": sorted(set_aside, key=lambda i: (i["day"], i["name"]), reverse=True)}


@noticed_pages.get("/analysis/noticed")
def page():
    """The page: what was noticed, how many were checked, and what the household set aside."""
    conn = current_app.config["CONNECT"]()
    shown = found(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"]())
    shown["notice"] = _notice(shown)
    return render_template("analysis_noticed.html", page=shown)


def _notice(shown: dict) -> dict | None:
    done, key = request.args.get("done"), request.args.get("shift", "")  # never "key": that is the launch key
    if done == "stale":
        return {"words": "That changed while you were looking at it. Nothing was saved."}
    if done == "aside":
        item = next((i for i in shown["aside"] if i["key"] == key), None)
        return {"words": f"Set aside: {item['name']} around {item['when']} won't be asked about again.",
                "key": key} if item else None
    if done == "again":
        return {"words": "Asking again about that shift."}
    return None


def _pressed(set_aside: bool):
    """Not now, or Ask again: only for a shift on this page now, so nothing else can be stored."""
    conn = current_app.config["CONNECT"]()
    shown = found(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"]())
    key = request.form.get("key", "")
    known = {i["key"] for i in shown["shifts"]} if set_aside else {i["key"] for i in shown["aside"]}
    if key not in known:
        return redirect("/analysis/noticed?done=stale", 303)
    kept = [k for k in (settings.get(conn, SET_ASIDE, []) or []) if k != key]
    settings.put(conn, SET_ASIDE, (kept + [key])[-KEPT:] if set_aside else kept)
    return redirect("/analysis/noticed?" + urlencode({"done": "aside" if set_aside else "again", "shift": key}), 303)


@noticed_pages.post("/analysis/noticed/not-now")
def not_now():
    """The household's own press: don't ask about this shift again. Ask again (and Undo) puts it back."""
    return _pressed(True)


@noticed_pages.post("/analysis/noticed/ask-again")
def ask_again():
    """Undo Not now: the shift is asked about again."""
    return _pressed(False)
