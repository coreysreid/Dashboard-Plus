"""Dismiss one Go back by visit on Needs attention, and Undo (decisions 0350 and 0385): pressed buttons that remember a dismissal for that visit only, by its date."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, request

from dashboard.core import settings, watch

go_back_pages = Blueprint("go_back_pages", __name__)


def _days(conn) -> int | None:
    chosen = settings.household_choice(conn, "go_back_days")
    return None if chosen == "off" else int(chosen)


@go_back_pages.post("/attention/go-back/dismiss")
def dismiss():
    """Dismiss the one visit whose button was pressed (decision 0385; the household's own press, with the session check). A visit whose Go back by
    date is changed later is counted again."""
    conn = current_app.config["CONNECT"]()
    days = _days(conn)
    done = watch.go_back_dismiss(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"](),
                                 days, request.form.get("visit", type=int)) if days is not None else None
    return redirect(f"/attention?go_back=dismissed&ids={done}" if done is not None else "/attention", 303)


@go_back_pages.post("/attention/go-back/undo")
def undo():
    """Put the line back for the visits just dismissed. A visit since deleted, or never dismissed, changes nothing."""
    watch.go_back_undo(current_app.config["CONNECT"](), [int(i) for i in request.form.get("ids", "").split(",") if i.isdigit()])
    return redirect("/attention?go_back=undone", 303)
