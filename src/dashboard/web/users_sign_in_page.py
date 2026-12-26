"""Sign in, Sign out and Forgotten password on a shared device, and Settings, Sign-in to turn it on or off and set an optional PIN (decision 0369); `gate` is what each request asks first, and does nothing while sign-in is off."""
from __future__ import annotations

from urllib.parse import urlencode

from flask import Blueprint, current_app, g, redirect, render_template, request, url_for

from dashboard.core import dates, users, users_password as passwords, users_sign_in as sign_in

sign_in_pages = Blueprint("sign_in_pages", __name__)
COOKIE = "dashboard_person"
# What opens with nobody signed in: these, Help, and closing the program. None shows a record.
FREE = {"/sign-in", "/sign-in/forgotten", "/sign-out", "/close", "/help"}
NOTICES = {"ended": f"You were signed out after {sign_in.IDLE_MINUTES} minutes without use.", "out": "You are signed out."}
DONE = {"on": "Sign-in is on. Next time, everyone signs in with their name and password.",
        "off": "Sign-in is off. Anyone at this computer can open Dashboard Plus. Every PIN was removed; passwords stay.",
        "pin": "Your PIN is set, on this computer only.", "pin-off": "Your PIN was removed."}
OWNERS_ONLY = "While sign-in is on, only an owner can do that. Nothing was changed."
LONGEST = passwords.MOST + 50


def _conn():
    return current_app.config["CONNECT"]()


def _data():
    return current_app.config["DATA_DIR"]


def _sessions() -> sign_in.Sessions:
    return current_app.config["SIGNED_IN"]


def me() -> dict | None:
    """Who is signed in on this request, or None (always None while sign-in is off)."""
    return g.get("signed_in")


# ----- what every request asks first (web/app.py) -----------------------------------------------------------------

def gate():
    """None to go on, or where to go instead. While sign-in is off it changes nothing. While it is on, every page but
    the free ones needs somebody signed in, and a first password an owner gave leads to changing it."""
    g.sign_in_on = sign_in.is_on(_data())
    if not g.sign_in_on:
        return None
    path, token, ended = request.path, request.cookies.get(COOKIE, ""), False
    if token:
        person, ended = _sessions().person(_conn(), token)
        if person is not None:
            g.signed_in = person
            name_in_history(_conn())
    free = path in FREE or path.startswith("/help/")
    if me() is None:
        if free:
            return None
        wanted = request.full_path.rstrip("?") if request.method == "GET" else "/"
        query = {k: v for k, v in (("next", wanted if wanted != "/" else ""), ("why", "ended" if ended else "")) if v}
        return redirect("/sign-in" + (f"?{urlencode(query)}" if query else ""))
    if me()["first"] and not free and path not in ("/settings/password", f"/settings/password/{me()['uid']}/change"):
        return redirect("/settings/password")
    return None


def name_in_history(conn) -> None:
    """While somebody is signed in, each line this request writes in history as "person" names them instead (after
    decision 0310): a trigger on this request's own connection, gone with it. The records themselves are the same."""
    person = g.get("signed_in")
    if person is None or not users.ACTOR.match(users.ACTOR_PREFIX + person["uid"]):
        return
    conn.execute("CREATE TEMP TRIGGER IF NOT EXISTS signed_in_history AFTER INSERT ON main.core__audit "
                 f"WHEN NEW.actor = 'person' BEGIN UPDATE core__audit SET actor = '{users.ACTOR_PREFIX}{person['uid']}' "
                 "WHERE id = NEW.id; END")


def shown() -> bool:
    """Whether this page may say anything about the household, such as how many suggestions wait."""
    return not g.get("sign_in_on") or me() is not None


def owner_or_off() -> bool:
    """Whether a change only an owner may make can go on: always while sign-in is off."""
    return not g.get("sign_in_on") or (me() is not None and me()["role"] == "owner")


def signed_in(response, uid: str):
    """Send `response` with a fresh sign-in for this person; the one this browser had ends."""
    _sessions().end(request.cookies.get(COOKIE, ""))
    response = current_app.make_response(response)
    response.set_cookie(COOKIE, _sessions().start(_conn(), uid), httponly=True, samesite="Strict",
                        secure=request.is_secure)  # over TLS, from another device, only ever sent over TLS (0377)
    return response


# ----- Sign in, Sign out, Forgotten password ----------------------------------------------------------------------

def _next(value) -> str:
    """Only an address in this program, never another website."""
    plain = isinstance(value, str) and value.startswith("/") and not value.startswith(("//", "/sign-"))
    return value if plain and "\\" not in value and value.isprintable() else "/"


def _form(problem: str | None = None, status: int = 200, mode: str = "sign-in"):
    conn, on = _conn(), g.get("sign_in_on")
    found = [p for p in passwords.people(conn) if p["has_password"]] if on else []
    return render_template("sign_in.html", people=found, on=on, mode=mode, problem=problem, least=passwords.LEAST,
                           any_pin=any(sign_in.has_pin(conn, _data(), p["uid"]) for p in found),
                           notice=NOTICES.get(request.args.get("why", "")), chosen=request.form.get("person"),
                           next=_next(request.values.get("next")), reset_file=passwords.RESET_FILE), status


@sign_in_pages.get("/sign-in")
def page():
    return redirect(_next(request.args.get("next"))) if me() else _form()


@sign_in_pages.post("/sign-in")
def enter():
    if not g.get("sign_in_on"):
        return redirect("/")
    uid, password, pin = (request.form.get(k, "") for k in ("person", "password", "pin"))
    try:
        if pin and not password:
            sign_in.with_pin(_conn(), _data(), uid[:64], pin[:65])
        else:
            sign_in.with_password(_conn(), _data(), uid[:64], password[:LONGEST])
    except (sign_in.SignInError, passwords.PasswordError) as error:
        return _form(str(error), 422)
    return signed_in(redirect(_next(request.form.get("next"))), uid)


@sign_in_pages.get("/sign-out")
def leave():
    _sessions().end(request.cookies.get(COOKIE, ""))
    response = redirect("/sign-in?why=out" if g.get("sign_in_on") else "/")
    response.delete_cookie(COOKIE)
    return response


@sign_in_pages.get("/sign-in/forgotten")
def forgotten():
    return _form(mode="forgotten")


@sign_in_pages.post("/sign-in/forgotten")
def use_code():
    """A recovery code sets a new password, as on the password page, for somebody who cannot sign in to reach it."""
    if not g.get("sign_in_on"):
        return redirect("/")
    uid = request.form.get("person", "")[:64]
    try:
        code = passwords.use_code(_conn(), uid, request.form.get("code", "")[:60],
                                  request.form.get("password", "")[:LONGEST], request.form.get("again", "")[:LONGEST])
    except passwords.PasswordError as error:
        return _form(str(error), 422, "forgotten")
    return signed_in((render_template("setup_password_code.html", code=code, name=users.get(_conn(), uid)["name"]), 201), uid)


# ----- Settings, Sign-in --------------------------------------------------------------------------------------------

def _settings(problem: str | None = None, status: int = 200):
    conn, on = _conn(), sign_in.is_on(_data())
    began = sign_in.since(_data()) if on else ""
    return render_template(
        "setup_sign_in.html", on=on, since=dates.show(dates.saved_day(began), dates.household_style(conn)) if began else None,
        offered=sign_in.offered(conn), missing=sign_in.without_password(conn), approvers=passwords.approvers(conn),
        me=me(), pin=bool(me()) and sign_in.has_pin(conn, _data(), me()["uid"]), idle=sign_in.IDLE_MINUTES,
        least=sign_in.PIN_LEAST, most=sign_in.PIN_MOST, tries=sign_in.PIN_TRIES, reset_file=passwords.RESET_FILE,
        # Two people read each other's names, so the first name the app gave ("Me") says nothing (decision 0387).
        unnamed=next((u["name"] for u in users.listing(conn) if u["name"] == users.FIRST_NAME), None)
        if sign_in.offered(conn) else None,
        problem=problem, done=DONE.get(request.args.get("done", ""))), status


def _done(word: str):
    return redirect(url_for("sign_in_pages.settings_page", done=word))


@sign_in_pages.get("/settings/sign-in")
def settings_page():
    return _settings()


@sign_in_pages.post("/settings/sign-in/<answer>")
def turn(answer: str):
    if answer not in ("on", "off"):
        return render_template("error.html", message="That page does not exist."), 404
    by = request.form.get("by", "")[:64]
    try:
        (sign_in.turn_on if answer == "on" else sign_in.turn_off)(
            _conn(), _data(), by, request.form.get("password", "")[:LONGEST])
    except (sign_in.SignInError, passwords.PasswordError) as error:
        return _settings(str(error), 422)
    _sessions().end_all()
    if current_app.config.get("DOOR"):  # other devices stop or start with sign-in (decision 0377)
        current_app.config["DOOR"].look()
    return signed_in(_done("on"), by) if answer == "on" else _done("off")


@sign_in_pages.post("/settings/sign-in/pin")
def pin():
    if me() is None:
        return _settings(sign_in.PIN_NEEDS_SIGN_IN, 409)
    if request.form.get("answer") == "remove":
        sign_in.remove_pin(_conn(), _data(), me()["uid"])
        return _done("pin-off")
    try:
        sign_in.set_pin(_conn(), _data(), me()["uid"], request.form.get("password", "")[:LONGEST],
                        request.form.get("pin", "")[:64], request.form.get("again", "")[:64])
    except (sign_in.SignInError, passwords.PasswordError) as error:
        return _settings(str(error), 422)
    return _done("pin")
