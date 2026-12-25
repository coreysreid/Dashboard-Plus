"""The Read/Edit switch in the top bar (decision 0382): in Read nothing can be changed, every change is refused and the buttons that make one are left out of the page."""
from __future__ import annotations

import re
import sqlite3
from urllib.parse import urlsplit

from flask import Blueprint, current_app, g, has_request_context, redirect, render_template, request

from dashboard.core import read_mode

read_edit_pages = Blueprint("read_edit_pages", __name__)
WORDS = "You are in Read, so nothing was changed. Switch to Edit at the top of the page, then try again."
FORM = re.compile(r"<form\b[^>]*>.*?</form>", re.S | re.I)
# A link that opens a page for adding or changing something. The page still opens by its address, with its forms left out.
LINK = re.compile(r"<a\b[^>]*?href=\"([^\"]*)\"[^>]*>(.*?)</a>", re.S | re.I)
CHANGE_ADDRESS = re.compile(r"(/new|/add|/edit|/import|/arrange(-home)?|/split|/unit|/change|/set-aside|/count|/erase|/restore|/receipt"
                            r"|/do/[a-z_]+|/bring-in/[a-z_]+)([/?#].*)?$"
                            r"|[?&](mode=(edit|arrange)|new=1)")


def _person() -> str | None:
    person = g.get("signed_in")
    return person["uid"] if person else None


def _may_read() -> bool:
    from dashboard.web import users_sign_in_page
    return current_app.config["DATA_DIR"] is not None and current_app.config["LET_IN"]() and users_sign_in_page.shown()


def reading() -> bool:
    """Whether this request is in Read, worked out once."""
    if not has_request_context():
        return False
    if "reading_only" not in g:
        g.reading_only = False
        if _may_read():
            try:
                g.reading_only = read_mode.mode(current_app.config["CONNECT"](), _person()) == read_mode.READ
            except sqlite3.Error:
                pass
    return g.reading_only


def refuse():
    """For a POST: None to go on, or the plain refusal while in Read."""
    if request.method != "POST" or not reading() or read_mode.may_send(request.path):
        return None
    return render_template("error.html", message=WORDS, can_report=False), 403


@read_edit_pages.record_once
def _for_every_page(state) -> None:
    state.app.jinja_env.globals.update(reading_only=reading, read_edit_shown=lambda: has_request_context() and _may_read())

    @state.app.after_request
    def leave_out_changes(response):
        """In Read a page is sent without its forms that change something, and its add and change links become plain
        words. The refusal in `refuse` is the real lock; this is so nothing is offered that would be refused."""
        if (response.status_code != 200 or response.mimetype != "text/html" or response.direct_passthrough
                or request.path.startswith(("/static/", "/api/")) or not reading()):
            return response
        response.set_data(strip(response.get_data(as_text=True)))
        return response


def _form(match: re.Match) -> str:
    form = match.group(0)
    opening = form[:form.index(">") + 1]
    if not re.search(r"method=\"post\"", opening, re.I) or 'id="reveal-form"' in opening:
        return form
    action = re.search(r"action=\"([^\"]*)\"", opening)
    path = urlsplit(action.group(1).replace("&amp;", "&")).path if action else request.path
    return form if read_mode.may_send(path or request.path) else ""


def _link(match: re.Match) -> str:
    if not CHANGE_ADDRESS.search(match.group(1).replace("&amp;", "&")):
        return match.group(0)
    return f'<span class="read-off" aria-disabled="true" title="Switch to Edit to do this">{match.group(2)}</span>'


def strip(page: str) -> str:
    """The page as Read shows it."""
    return LINK.sub(_link, FORM.sub(_form, page))


@read_edit_pages.post("/settings/read-edit")
def save():
    wanted = request.form.get("mode", "")
    if wanted not in (read_mode.READ, read_mode.EDIT):
        return render_template("error.html", message="Choose Read or Edit. Nothing was changed.", can_report=False), 422
    read_mode.choose(current_app.config["CONNECT"](), _person(), wanted)
    # Back to the page the switch was on: its own address from the browser's Referer, never one that names another site.
    came = urlsplit(request.headers.get("Referer", ""))
    here = urlsplit(request.host_url)
    back = came if came.netloc == here.netloc else urlsplit("/")
    target = back.path + (f"?{back.query}" if back.query else "")
    return redirect(target if target.startswith("/") and not target.startswith("//") and "\\" not in target else "/")
