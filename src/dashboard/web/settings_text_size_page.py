"""Settings, Text size (decision 0391): choose Normal, Larger or Largest; `text_size` is the one word every page puts on its root element so all of it scales together."""
from __future__ import annotations

import sqlite3

from flask import Blueprint, current_app, g, has_request_context, redirect, render_template, request, url_for

from dashboard.core import text_size as sizes
from dashboard.web.settings_detail_page import _may_read, _person

text_size_pages = Blueprint("text_size_pages", __name__)


def current() -> str:
    """This request's text size key, read once; Normal when nobody may read the data file yet."""
    if not has_request_context():
        return sizes.DEFAULT
    if "text_size_key" not in g:
        g.text_size_key = sizes.DEFAULT
        if _may_read():
            try:
                g.text_size_key = sizes.read(current_app.config["CONNECT"](), _person())
            except sqlite3.Error:
                pass
    return g.text_size_key


@text_size_pages.record_once
def _for_every_page(state) -> None:
    state.app.jinja_env.globals.update(text_size=current)


def _page(problem: str | None = None, status: int = 200):
    return render_template("settings_text_size.html", sizes=sizes.SIZES, now=current(), problem=problem,
                           done=request.args.get("done") == "1"), status


@text_size_pages.get("/settings/text-size")
def page():
    return _page()


@text_size_pages.post("/settings/text-size")
def save():
    size = request.form.get("size", "")
    if size not in sizes.BY_KEY:
        return _page("Choose Normal, Larger or Largest. Nothing was changed.", 422)
    sizes.choose(current_app.config["CONNECT"](), _person(), size)
    return redirect(url_for("text_size_pages.page", done=1))
