"""Settings, How much you see (decision 0379): choose Simple, Standard or Advanced and switch single things on or off; and `shows`, the one question every page asks before it draws a part a level may leave out."""
from __future__ import annotations

import sqlite3
from urllib.parse import urlencode

from flask import Blueprint, current_app, g, has_request_context, redirect, render_template, request, url_for
from markupsafe import Markup
from werkzeug.exceptions import HTTPException
from werkzeug.routing import RequestRedirect

from dashboard.core import detail_levels as levels

detail_pages = Blueprint("detail_pages", __name__)
EVERYTHING = "everything"  # ?everything=1 shows all of one page, this time only
DONE = {"level": "Saved. Your pages now follow this level.", "switches": "Saved.",
        "cleared": "Every switch follows your level again."}


def _person() -> str | None:
    """Whose choice this is: the person signed in, or None for the household's while nobody signs in."""
    person = g.get("signed_in")
    return person["uid"] if person else None


def _may_read() -> bool:
    """Whether this request may ask the data file: never for a browser that is not let in or not signed in."""
    from dashboard.web import users_sign_in_page
    return current_app.config["DATA_DIR"] is not None and current_app.config["LET_IN"]() and users_sign_in_page.shown()


def choice() -> levels.Choice:
    """This request's level and switches, read once."""
    if "detail_choice" not in g:
        g.detail_choice = levels.Choice(levels.DEFAULT, {})
        if _may_read():
            try:
                g.detail_choice = levels.read(current_app.config["CONNECT"](), _person())
            except sqlite3.Error:
                pass
    return g.detail_choice


def _everything() -> bool:
    return request.args.get(EVERYTHING) == "1"


def shows(key: str, menu: bool = False) -> bool:
    """Whether a part belonging to the feature `key` is drawn for this person. Ask only where there is something to
    draw: a "no" is remembered, so the end of the page can name what was left out and offer it. `menu` is for the menu,
    which is on every page: it is not a part of this one."""
    if not has_request_context() or choice().on(key):
        return True
    own = levels.page_feature(request.path)
    if own is not None and own.key == key:
        return True  # opened by its address: the page itself is never taken apart
    if menu:
        return False
    if _everything():
        g.detail_extra = True
        return True
    g.setdefault("detail_left_out", {})[key] = levels.BY_KEY[key].name
    return False


def _page_address() -> str:
    """This page's own address with its choices, without `everything`. After a pressed button it is the nearest page
    that opens by address, such as a private list's own page after Show."""
    if request.method in ("GET", "HEAD"):
        kept = [(k, v) for k, v in request.args.items(multi=True) if k != EVERYTHING]
        return request.path + ("?" + urlencode(kept) if kept else "")
    adapter, path = current_app.url_map.bind("localhost"), request.path
    while path:
        try:
            adapter.match(path, method="GET")
            return path
        except (HTTPException, RequestRedirect):
            path = path.rpartition("/")[0]
    return "/"


def note() -> dict | None:
    """The short note on a page that belongs to a feature this person's level leaves out."""
    own = levels.page_feature(request.path)
    if own is None or choice().on(own.key):
        return None
    if levels.level_has(choice().level, own):
        return {"words": f"You switched {own.name} off, so nothing leads here."}
    return {"words": f"Shown at {levels.NAMES[own.level]}. You see {levels.NAMES[choice().level]}."}


def ending() -> dict | None:
    """What the end of the page says: what was left out with a link that shows it, or a link back."""
    here = _page_address()
    if g.get("detail_extra"):
        return {"back": here, "level": levels.NAMES[choice().level]}
    left = g.get("detail_left_out")
    if not left:
        return None
    names = list(left.values())
    return {"names": names, "href": here + ("&" if "?" in here else "?") + EVERYTHING + "=1",
            "level": levels.NAMES[choice().level]}


def keep_everything() -> Markup:
    """For a form that opens the same page again: keeps Show everything while it is on."""
    return Markup(f'<input type="hidden" name="{EVERYTHING}" value="1">') if _everything() else Markup("")


@detail_pages.record_once
def _for_every_page(state) -> None:
    state.app.jinja_env.globals.update(shows=shows, detail_note=note, detail_ending=ending,
                                       keep_everything=keep_everything,
                                       detail_level=lambda: levels.NAMES[choice().level])


# ----- the settings page ------------------------------------------------------------------------------------------

def _page(problem: str | None = None, status: int = 200):
    now = choice()
    parts = [{"level": level, "mine": level.key == now.level,
              "features": [{"key": f.key, "name": f.name, "words": f.words, "on": now.on(f.key),
                            "own": f.key in now.switches} for f in levels.FEATURES if f.level == level.key]}
             for level in levels.LEVELS]
    return render_template("setup_detail.html", parts=parts, always=levels.ALWAYS, now=now,
                           level_name=levels.NAMES[now.level], problem=problem,
                           done=DONE.get(request.args.get("done", ""))), status


@detail_pages.get("/settings/detail")
def page():
    return _page()


@detail_pages.post("/settings/detail/level")
def save_level():
    level = request.form.get("level", "")
    if level not in levels.ORDER:
        return _page("Choose Simple, Standard or Advanced. Nothing was changed.", 422)
    levels.choose_level(current_app.config["CONNECT"](), _person(), level)
    return redirect(url_for("detail_pages.page", done="level"))


@detail_pages.post("/settings/detail/switches")
def save_switches():
    if request.form.get("level") != choice().level:  # drawn before the level changed in another tab
        return _page("Your level changed after this page was opened. Check the switches and save again.", 422)
    ticked = set(request.form.getlist("on"))
    levels.set_switches(current_app.config["CONNECT"](), _person(), {f.key: f.key in ticked for f in levels.FEATURES})
    return redirect(url_for("detail_pages.page", done="switches"))


@detail_pages.post("/settings/detail/follow")
def follow_level():
    levels.clear_switches(current_app.config["CONNECT"](), _person())
    return redirect(url_for("detail_pages.page", done="cleared"))
