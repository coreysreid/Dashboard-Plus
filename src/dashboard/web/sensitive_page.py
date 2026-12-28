"""Settings, What is sensitive (decision 0351): every private detail and list with its reason, a way to mark more, and taking a household's own mark off after a second question."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from dashboard.core import connections, helpers, sensitive, users, users_password as passwords
from dashboard.web import display

sensitive_pages = Blueprint("sensitive_pages", __name__)
NOTHING_TICKED = "Nothing was ticked, so nothing was marked."
GONE = "That detail is not marked any more. Nothing was changed."
DONE = {"marked": "Marked. No connection is sent it from its next request.", "off": "Taken off.",
        "same": "Nothing was changed: it was already like that."}


def _conn():
    return current_app.config["CONNECT"]()


def _registry() -> dict:
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _groups(registry: dict, marked: frozenset) -> list[dict]:
    """Each switched-on part with its lists: what is sensitive in each, why, and what could be marked as well."""
    could = {name for names in helpers.part_lists(registry).values() for name in names}
    groups: dict[str, dict] = {}
    for name, info in registry.items():
        columns = info.table.columns.values()
        whole = sensitive.list_reason(info.table)
        hints = {c.name for c in helpers.access_hints(info.table)}
        entry = {"name": name, "title": display.table_title(info),
                 "whole": sensitive.REASONS[whole] if whole else None, "never": info.table.private and not connections.by_name_only(info),
                 "by_name": connections.by_name_only(info),
                 "details": [{"label": display.column_label(info, c),
                              "reason": sensitive.REASONS[sensitive.reason(info.table, c)]}
                             for c in columns if c.sensitive],
                 "marked": [{"key": f"{name}.{c.name}", "label": display.column_label(info, c)}
                            for c in columns if (name, c.name) in marked],
                 "hints": [display.column_label(info, c) for c in columns if c.name in hints],
                 "more": [{"key": f"{name}.{c.name}", "label": display.column_label(info, c)}
                          for c in columns if name in could and not c.sensitive and (name, c.name) not in marked]}
        group = groups.setdefault(info.module.name, {"title": info.module.title, "lists": []})
        if any(entry[k] for k in ("whole", "details", "marked", "hints", "more")):
            group["lists"].append(entry)
    return [g for g in groups.values() if g["lists"]]


def _page(problem: str | None = None, status: int = 200):
    marked = sensitive.marks(_conn())
    return render_template("setup_sensitive.html", groups=_groups(_registry(), marked), problem=problem,
                           done=DONE.get(request.args.get("done", ""))), status


@sensitive_pages.get("/settings/sensitive")
def page():
    return _page()


@sensitive_pages.post("/settings/sensitive")
def mark():
    wanted = {tuple(key.split(".", 1)) for key in request.form.getlist("detail")[:1000] if "." in key}
    if not wanted:
        return _page(NOTHING_TICKED, 422)
    try:
        new = sensitive.mark(_conn(), _registry(), wanted)
    except sensitive.MarkError as error:
        return _page(str(error), 422)
    return redirect(url_for("sensitive_pages.page", done="marked" if new else "same"))


def _would_get(conn, registry: dict, name: str, detail: str) -> list[str]:
    """The helpers that would be sent this detail once its mark is off: only those their own ticks already allow."""
    found = []
    for helper in helpers.all_helpers(conn):
        if not helper.active or name not in helpers.allowed_registry(registry, helper):
            continue
        info = registry[name]
        column = info.table.columns[detail]
        if column.name in {c.name for c in helpers.hidden_links(info, helper, registry)}:
            continue
        if not column.sensitive and (helper.reads_access_hints or column not in helpers.access_hints(info.table)):
            found.append(helper.name)
    return found


@sensitive_pages.post("/settings/sensitive/take-off")
def take_off():
    """Take a household's own mark off. The first press only asks, naming who would be sent the detail again."""
    conn, registry = _conn(), _registry()
    name, _, detail = request.form.get("detail", "").partition(".")
    info = registry.get(name)
    if (name, detail) not in sensitive.marks(conn) or info is None or detail not in info.table.columns:
        return _page(GONE, 409)
    asks, actor, problem = passwords.any_set(conn), "person", None  # giving more needs a password (decision 0368)
    if request.form.get("sure") == "yes":
        try:
            if asks:
                by = request.form.get("by", "")[:64]
                if by not in [p["uid"] for p in passwords.approvers(conn)]:
                    raise passwords.PasswordError(passwords.OWNERS_ONLY)
                passwords.check(conn, by, request.form.get("password", "")[:passwords.MOST + 50])
                actor = users.ACTOR_PREFIX + by
            taken = sensitive.take_off(conn, name, detail, actor)
            return redirect(url_for("sensitive_pages.page", done="off" if taken else "same"))
        except passwords.PasswordError as error:
            problem = str(error)
    return render_template("setup_sensitive_take_off.html", key=f"{name}.{detail}", title=display.table_title(info),
                           label=display.column_label(info, info.table.columns[detail]), asks=asks, problem=problem,
                           approvers=passwords.approvers(conn), names=_would_get(conn, registry, name, detail)
                           ), 422 if problem else 200
