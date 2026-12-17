"""Settings, Usefulness report (DESIGN 10.4, decision 0231): counts only of the household's answers to the program's questions, shown in full on the page and saved as a small text file only when asked, never sent anywhere."""
from __future__ import annotations

from flask import Blueprint, Response, current_app, render_template, request

from dashboard import __version__
from dashboard.core import outcomes, settings
from dashboard.web import chart_noticed
from dashboard.web.outcome_month import USEFUL

usefulness_pages = Blueprint("usefulness_pages", __name__)


def _count(values, wanted) -> int:
    return sum(1 for v in values if v == wanted)


def lines(conn, registry, today) -> list[str]:
    """The report, one line each: counts only, never a name, a date of an entry, a note or a measure."""
    useful = list((settings.get(conn, USEFUL, {}) or {}).values())
    helped = [a.get("answer") for a in (settings.get(conn, outcomes.ASKED, {}) or {}).values()]
    latest = {}
    for a in settings.get(conn, chart_noticed.RELATED, []) or []:
        latest[(a.get("note"), a.get("shift"))] = a.get("answer")
    related = list(latest.values())
    waiting = chart_noticed.found(conn, registry, today)["count"]
    answered = len(related)
    share = f"{round(100 * answered / (answered + waiting))}%" if answered + waiting else "none asked yet"
    return [
        "Dashboard Plus usefulness report (counts only: no names, no records, no notes)",
        f"Program version: {__version__}",
        "",
        f"Was this page useful? on What your records did: {_count(useful, 'yes')} yes, {_count(useful, 'no')} no",
        f"Did your records help?: {_count(helped, 'yes')} yes, {_count(helped, 'no')} not this time",
        f"Could they be related?: {_count(related, 'yes')} yes, {_count(related, 'no')} no, "
        f"{_count(related, 'not_sure')} not sure, {_count(related, 'nonsense')} that doesn't make sense",
        f"Measures no longer asked about with a notes list: {len(settings.get(conn, chart_noticed.MUTED, []) or [])}",
        f"Shifts set aside with Not now: {len(settings.get(conn, chart_noticed.SET_ASIDE, []) or [])}",
        f"Noticed in your records waiting now: {waiting}",
        f"Share of Could they be related? questions answered: {share}",
    ]


@usefulness_pages.get("/settings/usefulness")
def usefulness_page():
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    return render_template("usefulness.html", lines=lines(conn, registry, current_app.config["TODAY"]()))


@usefulness_pages.post("/settings/usefulness")
def usefulness_download():
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    today = current_app.config["TODAY"]()
    text = "\n".join(lines(conn, registry, today)) + "\n"
    return Response(text.encode("utf-8"), mimetype="text/plain; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="dashboard-plus-usefulness-{today.isoformat()}.txt"',
        "Cache-Control": "no-store"})
