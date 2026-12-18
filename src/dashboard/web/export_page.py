"""Settings, Export my records: a page and a button that downloads a zip of spreadsheet files."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, Response, current_app, render_template, request

from dashboard import __version__
from dashboard.core import export

export_pages = Blueprint("export_pages", __name__)


def _tables() -> list[dict]:
    """The lists that would be exported: every table of a module that is switched on, except private history
    such as medicine doses, which is never exported (decision 0120), and health lists, which go only with a tick
    (decision 0307); with Month by month's "every entry is in" statements (decision 0190) and the figures kept each
    day (decision 0239)."""
    from dashboard.web.display import table_title
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    found = [{"title": table_title(info), "module": info.module.title} for info in registry.values()
             if not info.table.private and not export.health_list(info)]
    return found + [{"title": export.STATEMENTS_TITLE, "module": "Month by month"}] + [
        {"title": title, "module": "What your records did"} for title in export.KEPT_FILES.values()] if found else found


def _health() -> list[dict]:
    """The health lists switched on (decision 0307): named beside the box that adds them, unticked by default."""
    from dashboard.web.display import table_title
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    return [{"title": table_title(info), "module": info.module.title} for info in export.health_lists(registry)]


def _shared() -> bool:
    """Whether anything is shared with the person signed in (decision 0312): only then the page offers to include it."""
    from dashboard.core import ownership
    return ownership.shared_with_me(current_app.config["CONNECT"]())


@export_pages.get("/settings/export")
def export_page():
    return render_template("export.html", tables=_tables(), health=_health(), shared=_shared())


@export_pages.post("/settings/export")
def export_download():
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    include_deleted = bool(request.form.get("include_deleted"))
    include_health = request.form.get("include_health") == "yes"  # the person's tick, never on by default (0307)
    from dashboard.core import ownership
    shared = ownership.shared_with_me(conn)
    include_shared = request.form.get("include_shared") == "yes"
    if not include_shared:  # decision 0312: what others share with them, only when ticked, unticked each time
        ownership.without_shares(conn, registry)
    data = export.build(conn, registry, __version__, include_deleted=include_deleted, include_health=include_health)
    export.record(conn, registry, include_health=include_health, include_deleted=include_deleted,
                  include_shared=include_shared if shared else None)
    name = f"dashboard-plus-export-{date.today().isoformat()}.zip"
    return Response(data, mimetype="application/zip", headers={
        "Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})
