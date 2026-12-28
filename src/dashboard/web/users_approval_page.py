"""The second approval (decision 0368): a page that names every sensitive thing a connection would be given and asks an owner for their password; what waits is held in memory only, for half an hour, and used once."""
from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from dashboard.core import connections, connections_approval as approval, helpers, sensitive, users_password as passwords
from dashboard.web import display

approval_pages = Blueprint("approval_pages", __name__)
KEPT, SECONDS = 50, 30 * 60  # approvals waiting at once, and how long each can be answered
GONE = ("That approval is not waiting any more, so nothing was given. Tick what the connection may read and save "
        "again.")
_lock = threading.Lock()


@dataclass(frozen=True)
class Waiting:
    link_id: int
    yes: approval.Yes
    shown: str
    until: float


def _all() -> dict[str, Waiting]:
    return current_app.config.setdefault("APPROVALS_WAITING", {})


def _registry(link_id: int) -> dict:
    """The lists the connection could be given, that the person here may see (decision 0375)."""
    from dashboard.web.helper_settings import _all_lists
    return _all_lists(helpers.get(current_app.config["CONNECT"](), link_id))


def hold(conn, link_id: int, yes: approval.Yes) -> str:
    """Keep what waits for a password and return the address that asks for it. It is only ever in memory, so no
    connection can see that something waits, and closing Dashboard Plus forgets it."""
    token = secrets.token_urlsafe(16)
    with _lock:
        waiting = _all()
        waiting[token] = Waiting(link_id, yes, approval.state(conn, _registry(link_id), link_id), time.monotonic() + SECONDS)
        while len(waiting) > KEPT:
            waiting.pop(next(iter(waiting)))
    return url_for("approval_pages.page", token=token)


def _find(token: str) -> Waiting | None:
    with _lock:
        found = _all().get(token)
        if found is not None and found.until < time.monotonic():
            del _all()[token]
            return None
        return found


def _groups(registry: dict, link, yes: approval.Yes) -> list[dict]:
    """Each list the yes touches: its name, whether all of it is a health list, and each sensitive detail by name with
    its reason. Names only, never what a record says."""
    health = set(yes.lists)
    if yes.health:  # every health list it has, or is about to have, starts to be read
        health |= {n for n in helpers.given_lists(registry, link) if registry[n].table.health}
    names, found = {n for n, _detail in yes.details} | health, []
    whole = {n for n, d in yes.details if d == connections.WHOLE}  # private medical lists, by name (decision 0408)
    for name, info in registry.items():
        if name not in names:
            continue
        given = [{"label": display.column_label(info, c),
                  "reason": sensitive.REASONS.get(sensitive.reason(info.table, c), sensitive.YOURS)}
                 for c in info.table.columns.values() if (name, c.name) in yes.details]
        found.append({"title": display.table_title(info), "part": info.module.title, "details": given,
                      "health": info.table.health and name in health | whole, "new": name in yes.lists})
    return found


def _page(token: str, waiting: Waiting, problem: str | None = None, status: int = 200):
    conn = current_app.config["CONNECT"]()
    registry, link = _registry(waiting.link_id), helpers.get(conn, waiting.link_id)
    if link is None or approval.state(conn, registry, waiting.link_id) != waiting.shown:
        return _gone(token, approval.CHANGED)
    return render_template("setup_approval.html", token=token, link=link, yes=waiting.yes,
                           groups=_groups(registry, link, waiting.yes), approvers=approval.approvers(conn, registry, link, waiting.yes),
                           problem=problem), status


def _drop(token: str) -> None:
    with _lock:
        _all().pop(token, None)


def _gone(token: str, words: str = GONE):
    _drop(token)
    return render_template("error.html", message=words), 409


@approval_pages.get("/settings/connections/approve/<token>")
def page(token: str):
    waiting = _find(token)
    return _page(token, waiting) if waiting else _gone(token)


@approval_pages.post("/settings/connections/approve/<token>")
def approve(token: str):
    waiting = _find(token)
    if waiting is None:
        return _gone(token)
    if request.form.get("answer") != "yes":
        _drop(token)
        return redirect(url_for("helper_settings.helpers_page"))
    conn = current_app.config["CONNECT"]()
    try:
        approval.approve(conn, _registry(waiting.link_id), waiting.link_id, waiting.yes, waiting.shown, request.form.get("by", "")[:64],
                         request.form.get("password", "")[:passwords.MOST + 50])
    except approval.ApprovalError as error:
        return _gone(token, str(error)) if str(error) == approval.CHANGED else _page(token, waiting, str(error), 422)
    except passwords.PasswordError as error:
        return _page(token, waiting, str(error), 422)
    _drop(token)
    return redirect(url_for("helper_settings.helpers_page", saved=waiting.link_id))
