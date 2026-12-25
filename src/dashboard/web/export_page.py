"""Settings, Export my records: a page and a button that downloads a zip of spreadsheet files, and the detailed health export, which needs a tick per list and a password (decision 0383)."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, Response, current_app, render_template, request

from dashboard import __version__
from dashboard.core import dates, export, users, users_password as passwords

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
    return [{"name": info.name, "title": table_title(info), "module": info.module.title,
             "private": export.health_private(info)} for info in export.health_lists(registry)]


def _private_columns() -> list[str]:
    """The private columns a detailed export would add, as "Serial (Home inventory)", by label only (decision 0361)."""
    from dashboard.web.display import column_label, table_title
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    return [f"{column_label(info, c)} ({table_title(info)})" for info in registry.values()
            if not info.table.private and not export.health_list(info) for c in info.table.columns.values() if c.sensitive]


@export_pages.get("/settings/export")
def export_page():
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    return render_template("export.html", tables=_tables(), health=_health(), held=_private_columns(),
                           health_done=_health_done(conn, registry))


@export_pages.post("/settings/export")
def export_download():
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    include_deleted = bool(request.form.get("include_deleted"))
    include_health = request.form.get("include_health") == "yes"  # the person's tick, never on by default (0307)
    # Redacted unless the person pressed the detailed button and then said yes to the question that follows (0361).
    detailed = request.form.get("version") == "detailed"
    if detailed and request.form.get("confirm") != "yes":
        return render_template("export_confirm.html", held=_private_columns(), include_deleted=include_deleted,
                               include_health=include_health)
    data = export.build(conn, registry, __version__, include_deleted=include_deleted, include_health=include_health,
                        include_private=detailed)
    export.record(conn, registry, include_health=include_health, include_deleted=include_deleted,
                  include_private=detailed)
    name = f"dashboard-plus-export-{date.today().isoformat()}.zip"
    return Response(data, mimetype="application/zip", headers={
        "Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


def _health_done(conn, registry) -> list[dict]:
    """Earlier detailed health exports, in words."""
    from dashboard.web.display import actor_text, table_title
    style, several = dates.household_style(conn), users.more_than_one(conn)
    return [{"at": dates.show(dates.saved_day(h["at"]), style), "who": actor_text(h["actor"], conn, several),
             "lists": ", ".join(table_title(i) for i in h["lists"])} for h in export.health_history(conn, registry)]


@export_pages.post("/settings/export/health")
def export_health():
    """The detailed health export (decision 0383): the ticked lists are named first, then a person who looks after them
    says yes with their password, every time. Nothing is read before that."""
    conn, registry = current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]()
    ticked = set(request.form.getlist("list"))
    chosen = [h for h in _health() if h["name"] in ticked]
    names, include_deleted = [h["name"] for h in chosen], bool(request.form.get("include_deleted"))

    def ask(problem=None, status=200):
        return render_template("export_health.html", chosen=chosen, include_deleted=include_deleted, problem=problem,
                               approvers=export.health_approvers(conn, registry, names)), status
    if not chosen or len(chosen) != len(ticked):
        return render_template("export.html", tables=_tables(), health=_health(), held=_private_columns(),
                               health_done=_health_done(conn, registry),
                               health_problem="Tick at least one health list. Nothing was downloaded."), 422
    if request.form.get("answer") != "yes":
        return ask()
    try:
        who = export.approve_health(conn, registry, names, request.form.get("by", "")[:64],
                                    request.form.get("password", "")[:passwords.MOST + 50], include_deleted)
    except passwords.PasswordError as error:
        return ask(str(error), 422)
    data = export.build_health(conn, registry, __version__, names, who, include_deleted)
    return Response(data, mimetype="application/zip", headers={
        "Content-Disposition": f'attachment; filename="dashboard-plus-health-{date.today().isoformat()}.zip"',
        "Cache-Control": "no-store"})
