"""What's new in 2.0 (decision 0388): one plain page, linked once from Home after an update until it is dismissed, and from Help."""
from __future__ import annotations

from flask import Blueprint, current_app, has_request_context, redirect, render_template

from dashboard.core import settings

whats_new_pages = Blueprint("whats_new_pages", __name__)
KEY = "whats_new.dismissed"
VERSION = "2.0"


def _conn():
    return current_app.config["CONNECT"]()


def link_wanted() -> bool:
    """Whether Home offers the link: the program was just updated (it made a copy first) and nobody put the note away."""
    report = current_app.config.get("REPORT")
    if not has_request_context() or current_app.config["DATA_DIR"] is None or not (report and report.backup):
        return False
    return settings.get(_conn(), KEY) != VERSION


@whats_new_pages.app_context_processor
def whats_new_on_home():
    """Home's `whats_new_link`: true only right after an update, until dismissed."""
    if not has_request_context():
        return {"whats_new_link": lambda: False}
    return {"whats_new_link": link_wanted}


@whats_new_pages.get("/whats-new")
def page():
    return render_template("whats_new.html")


@whats_new_pages.post("/whats-new/dismiss")
def dismiss():
    settings.put(_conn(), KEY, VERSION)
    return redirect("/")
