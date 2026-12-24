"""Settings, Is my data healthy? (decision 0382): one pass-or-problem line with the day of the last check, what was checked, and a fix-it button that shows what it will do first."""
from __future__ import annotations

import sqlite3

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import integrity

integrity_pages = Blueprint("integrity_pages", __name__)
DONE = "Done. "


def _report() -> integrity.Report:
    conn, app = current_app.config["CONNECT"](), current_app.config
    report = integrity.run(conn, app["DATA_DIR"], app["REGISTRY_FOR_REQUEST"](), app["TODAY"]())
    try:
        integrity.remember(conn, report)
    except sqlite3.Error:
        pass
    return report


def _line(report: integrity.Report) -> dict:
    """The one line at the top: it says the same at every detail level."""
    when = f"Last checked {report.at}."
    if report.state == integrity.OK:
        return {"state": integrity.OK, "words": f"All is well. No problems found. {when}"}
    n = len(report.problems)
    return {"state": report.state, "words": f"{n} thing{'s' if n != 1 else ''} to look at. {when}"}


@integrity_pages.get("/settings/health")
def page():
    report = _report()
    from dashboard.web.settings_detail_page import shows
    return render_template("health.html", report=report, line=_line(report), what=integrity.WHAT, fixes=integrity.FIXES,
                           advanced=shows("health_details"), done=request.args.get("done"), OK=integrity.OK)


@integrity_pages.get("/settings/health/fix/<key>")
def preview(key):
    if key not in integrity.FIXES:
        abort(404)
    return render_template("health_fix.html", key=key, fix=integrity.FIXES[key])


@integrity_pages.post("/settings/health/fix/<key>")
def apply(key):
    if key not in integrity.FIXES:
        abort(404)
    app = current_app.config
    integrity.repair(app["CONNECT"](), key, app["DATA_DIR"], app.get("EXTRA_BACKUP_DIR"), "person", app["TODAY"]())
    _report()  # checked again at once, so Home stops saying so as soon as it is mended
    return redirect(f"/settings/health?done={key}")
