"""Dismiss the Go back by line on Needs attention, and Undo (decision 0350): pressed buttons that remember a dismissal for each visit counted, by its date."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, request

from dashboard.core import settings, watch

go_back_pages = Blueprint("go_back_pages", __name__)


def _days(conn) -> int | None:
    chosen = settings.household_choice(conn, "go_back_days")
    return None if chosen == "off" else int(chosen)


@go_back_pages.post("/attention/go-back/dismiss")
def dismiss():
    """Dismiss every visit now counted (the household's own press, with the session check). A visit whose Go back by
    date is changed later is counted again."""
    conn = current_app.config["CONNECT"]()
    days = _days(conn)
    ids = watch.go_back_dismiss(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"](),
                                days) if days is not None else []
    return redirect("/attention?go_back=dismissed&ids=" + ",".join(map(str, ids)), 303)


@go_back_pages.post("/attention/go-back/undo")
def undo():
    """Put the line back for the visits just dismissed. A visit since deleted, or never dismissed, changes nothing."""
    watch.go_back_undo(current_app.config["CONNECT"](), [int(i) for i in request.form.get("ids", "").split(",") if i.isdigit()])
    return redirect("/attention?go_back=undone", 303)
