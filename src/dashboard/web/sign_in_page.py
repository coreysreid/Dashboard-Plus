"""Sign in with a name and a PIN (decision 0310): the Sign in page, Forgot your PIN with a recovery code, Choose your own PIN after a first PIN, Sign out, and Settings, Sign-in to set it up, give first PINs, reset a PIN and turn it on or off."""
from __future__ import annotations

from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for

from dashboard.core import dates, users
from dashboard.core import users_sign_in as sign_in
from dashboard.web import display

sign_in_pages = Blueprint("sign_in_pages", __name__)
# Pages that open without anyone signed in, as well as help and the program's own files.
SIGN_IN_FREE = {"/sign-in", "/sign-in/forgot", "/sign-out"}
NEW_PIN = "/sign-in/new-pin"
ENDED = f"You were signed out after {sign_in.IDLE_MINUTES} minutes without use. Sign in again."
SIGNED_OUT = "Signed out."
DONE = {"first": "Saved. They choose their own PIN when they first sign in.",
        "reset": "Their PIN was reset. They choose their own PIN when they next sign in, and they were signed out.",
        "on": "Sign-in is on. Everyone signs in with their name and PIN from now on.",
        "off": "Sign-in is off. Everyone's PIN is kept, so turning it back on is one press.",
        "changed": "Your PIN was changed. Your recovery code is the same."}
LOG_WORDS = {
    "owner_pin": "chose the first owner's PIN for {name}",
    "first_pin": "gave {name} a first PIN",
    "pin_reset": "reset {name}'s PIN",
    "own_pin": "chose their own PIN",
    "pin_changed": "changed their PIN",
    "code_used": "used their recovery code and chose a new PIN",
    "new_code": "made a new recovery code",
    "sign_in_on": "turned sign-in on",
    "sign_in_off": "turned sign-in off",
    "reset_file": "turned sign-in off with the reset file and cleared every PIN",
    "off_no_owner_pin": "turned sign-in off because no owner who is on had a PIN",
    "wait_started": "made {name} wait after {tries} wrong tries in a row",
}


def gate(person: dict | None, on: bool, free: bool, ended: bool):
    """What a request does next (from web/app.py): None to go on, or a redirect. A first PIN leads to Choose your own
    PIN; while sign-in is on, a page that is not sign-in or help leads to Sign in."""
    if person is not None:
        if person["first_pin"] and not free and request.path != NEW_PIN:
            return redirect(NEW_PIN)
        return None
    if on and not free:
        wanted = request.full_path.rstrip("?") if request.method == "GET" else "/"
        query = {"next": wanted} if wanted not in ("/", "") else {}
        if ended:
            query["ended"] = "1"
        return redirect("/sign-in" + (f"?{urlencode(query)}" if query else ""))
    return None


def _conn():
    return current_app.config["CONNECT"]()


def _me() -> dict | None:
    return g.get("signed_in")


def _actor() -> str:
    me = _me()
    return users.ACTOR_PREFIX + me["uid"] if me else "person"


def _next(value) -> str:
    """Only an address on this program, never another site."""
    if isinstance(value, str) and value.startswith("/") and not value.startswith(("//", "/\\")):
        return value
    return "/"


def _start_session(person: dict) -> None:
    session.clear()
    session["uid"] = person["uid"]
    session["v"] = person["version"]
    session["seen"] = int(sign_in.now().timestamp())


def _keep_session(conn, uid: str) -> None:
    """After a person changed their own PIN their other sessions end; this browser stays signed in."""
    session["v"] = sign_in.version(conn, uid)
    session["seen"] = int(sign_in.now().timestamp())


def _code_page(code: str, after: str, status: int = 200):
    return render_template("sign_in_code.html", code=code, after=_next(after)), status


# ----- Sign in, Sign out, Forgot your PIN, Choose your own PIN ---------------------------------------------------

def _sign_in_page(problem=None, status=200, chosen=None):
    conn = _conn()
    found = [p for p in sign_in.people(conn) if p["has_pin"]]
    notice = ENDED if request.args.get("ended") else SIGNED_OUT if request.args.get("out") else None
    return render_template("sign_in.html", people=found, problem=problem, notice=notice, chosen=chosen,
                           next=_next(request.values.get("next")), on=g.get("sign_in_on")), status


@sign_in_pages.get("/sign-in")
def sign_in_form():
    if _me() is not None:
        return redirect(_next(request.args.get("next")))
    return _sign_in_page()


@sign_in_pages.post("/sign-in")
def sign_in_post():
    conn = _conn()
    uid = request.form.get("person", "")[:64]
    try:
        person = sign_in.sign_in(conn, uid, request.form.get("pin", "")[:64])
    except sign_in.SignInError as error:
        return _sign_in_page(str(error), 422, chosen=uid)
    _start_session(person)
    if person["first_pin"]:
        return redirect(NEW_PIN)
    return redirect(_next(request.form.get("next")))


@sign_in_pages.get("/sign-out")
def sign_out():
    session.clear()
    return redirect("/sign-in?out=1")


@sign_in_pages.get("/sign-in/forgot")
def forgot_form(problem=None, status=200, chosen=None):
    found = [p for p in sign_in.people(_conn()) if p["has_pin"]]
    return render_template("sign_in_pin.html", mode="forgot", people=found, problem=problem, chosen=chosen,
                           pin_min=sign_in.PIN_MIN), status


@sign_in_pages.post("/sign-in/forgot")
def forgot_post():
    conn = _conn()
    uid = request.form.get("person", "")[:64]
    try:
        code = sign_in.use_code(conn, uid, request.form.get("code", "")[:64], request.form.get("pin", "")[:64],
                                request.form.get("again", "")[:64])
    except sign_in.SignInError as error:
        return forgot_form(str(error), 422, chosen=uid)
    person = sign_in.session_person(conn, uid, sign_in.version(conn, uid))
    if person is not None:
        _start_session(person)
    return _code_page(code, "/")


@sign_in_pages.get(NEW_PIN)
def new_pin_form(problem=None, status=200):
    me = _me()
    if me is None:
        return redirect("/sign-in")
    if not me["first_pin"]:
        return redirect("/settings/sign-in")
    return render_template("sign_in_pin.html", mode="first", me=me, problem=problem, pin_min=sign_in.PIN_MIN), status


@sign_in_pages.post(NEW_PIN)
def new_pin_post():
    me = _me()
    if me is None:
        return redirect("/sign-in")
    conn = _conn()
    try:
        code = sign_in.choose_own_pin(conn, me["uid"], request.form.get("pin", "")[:64],
                                      request.form.get("again", "")[:64])
    except sign_in.SignInError as error:
        return new_pin_form(str(error), 422)
    _keep_session(conn, me["uid"])
    return _code_page(code, "/")


# ----- Settings, Sign-in -------------------------------------------------------------------------------------

def _history(conn, names: dict[str, str]) -> list[dict]:
    style = dates.household_style(conn)
    several = users.more_than_one(conn)
    found = []
    for entry in sign_in.history(conn):
        words = LOG_WORDS.get(entry["action"], "changed sign-in")
        who = "The program" if entry["actor"] == "system" else display.actor_text(entry["actor"], conn, several)
        found.append({"at": dates.show(entry["at"][:10], style), "who": who,
                      "what": words.format(name=names.get(entry["user_uid"], "someone"),
                                           tries=sign_in.TRIES_BEFORE_WAIT)})
    return found


def _settings_page(problem=None, status=200, done=None):
    conn = _conn()
    found = sign_in.people(conn)
    me = _me()
    owner = me is not None and me["role"] == "owner"
    names = {u["uid"]: u["name"] for u in users.listing(conn)}
    on = sign_in.is_on(current_app.config["DATA_DIR"])
    since = sign_in.turned_on_at(current_app.config["DATA_DIR"])
    return render_template(
        "setup_sign_in.html", on=on, since=dates.show(since[:10], dates.household_style(conn)) if since else None,
        people=found, offered=sign_in.offered(found), owner_has_pin=sign_in.owner_has_pin(found),
        owners_without=[p for p in found if p["role"] == "owner" and not p["has_pin"]],
        missing=sign_in.missing(found), me=me, owner=owner, problem=problem,
        done=done or DONE.get(request.args.get("done", "")), history=_history(conn, names),
        data_dir=current_app.config["DATA_DIR"], reset_file=sign_in.RESET_FILE, pin_min=sign_in.PIN_MIN,
        pin_max=sign_in.PIN_MAX, tries=sign_in.TRIES_BEFORE_WAIT, first_wait=sign_in.FIRST_WAIT,
        idle=sign_in.IDLE_MINUTES), status


@sign_in_pages.get("/settings/sign-in")
def settings_page():
    return _settings_page()


def _done(word: str):
    return redirect(url_for("sign_in_pages.settings_page", done=word))


@sign_in_pages.post("/settings/sign-in/owner-pin")
def owner_pin():
    uid = request.form.get("person", "")[:64]
    try:
        code = sign_in.first_owner_pin(_conn(), uid, request.form.get("pin", "")[:64],
                                       request.form.get("again", "")[:64], actor=_actor())
    except sign_in.SignInError as error:
        return _settings_page(str(error), 422)
    return _code_page(code, "/settings/sign-in")


@sign_in_pages.post("/settings/sign-in/<uid>/first-pin")
def first_pin(uid: str):
    me = _me()
    try:
        if me is None:
            raise sign_in.SignInError(sign_in.OWNERS_ONLY)
        had = sign_in.give_first_pin(_conn(), me["uid"], uid, request.form.get("pin", "")[:64],
                                     request.form.get("again", "")[:64])
    except sign_in.SignInError as error:
        return _settings_page(str(error), 403 if str(error) == sign_in.OWNERS_ONLY else 422)
    return _done("reset" if had else "first")


@sign_in_pages.post("/settings/sign-in/on")
def turn_on():
    me = _me()
    try:
        if me is None:
            raise sign_in.SignInError(sign_in.OWNERS_ONLY)
        sign_in.turn_on(_conn(), current_app.config["DATA_DIR"], me["uid"])
    except sign_in.SignInError as error:
        return _settings_page(str(error), 403 if str(error) == sign_in.OWNERS_ONLY else 409)
    return _done("on")


@sign_in_pages.post("/settings/sign-in/off")
def turn_off():
    me = _me()
    try:
        if me is None:
            raise sign_in.SignInError(sign_in.OWNERS_ONLY)
        sign_in.turn_off(_conn(), current_app.config["DATA_DIR"], me["uid"], request.form.get("pin", "")[:64])
    except sign_in.SignInError as error:
        return _settings_page(str(error), 403 if str(error) == sign_in.OWNERS_ONLY else 422)
    return _done("off")


@sign_in_pages.post("/settings/sign-in/change-pin")
def change_pin():
    me = _me()
    if me is None:
        abort(403)
    conn = _conn()
    try:
        sign_in.change_pin(conn, me["uid"], request.form.get("current", "")[:64], request.form.get("pin", "")[:64],
                           request.form.get("again", "")[:64])
    except sign_in.SignInError as error:
        return _settings_page(str(error), 422)
    _keep_session(conn, me["uid"])
    return _done("changed")


@sign_in_pages.post("/settings/sign-in/new-code")
def new_code():
    me = _me()
    if me is None:
        abort(403)
    try:
        code = sign_in.new_recovery_code(_conn(), me["uid"], request.form.get("pin", "")[:64])
    except sign_in.SignInError as error:
        return _settings_page(str(error), 422)
    return _code_page(code, "/settings/sign-in")
