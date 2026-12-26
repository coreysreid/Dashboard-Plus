"""Settings, Other devices at home (decision 0377): turn the encrypted door on or off, make a pairing code and Turn off access; and the few pages a device that is not paired yet can open: how to trust this computer, Secure connection OK, and typing the code."""
from __future__ import annotations

from flask import Blueprint, current_app, g, has_request_context, redirect, render_template, request, url_for

from dashboard.core import dates, sync_link, tls, tls_devices as devices, users_password as passwords, users_sign_in as sign_in
from dashboard.web import display, users_sign_in_page as signing
from dashboard.web.tls_door import MARK, Door

tls_pages = Blueprint("tls_pages", __name__)
COOKIE = "__Host-dashboard_device"  # a browser keeps this name only from https, for this one address
COOKIE_DAYS = 400  # as long as a browser allows; it starts again each day the device is used
CONNECT = "/connect"
CERTIFICATE = CONNECT + "/home-certificate.crt"
CERTIFICATE_KIND = "application/x-x509-ca-cert"
# Pages for the computer that holds the records only: every setting, the first-run questions, closing the program,
# reports, and the API for connections, which has its own rule of this computer only (decision 0067).
MAIN_ONLY = ("settings", "setup", "close", "report", "start", "api")
DISPLAY_CHOICE = "/settings/read-edit"  # the Read/Edit switch is on every page, so a paired device has it too (0382, 0387)
DONE = {"on": "On. Paired devices can now connect while Dashboard Plus is open here.",
        "off": "Off. No other device can connect. Paired devices stay in the list and can do nothing until you turn this on again.",
        "removed": "Access turned off. That device can do nothing from its next press on.",
        "gone": "Nothing was changed: that device was not in the list any more.",
        "new": "A new home certificate was made and every device was taken off the list. Add each one again.",
        "code-off": "The code was stopped."}
WORDS = {"devices_on": "turned on access for other devices", "devices_off": "turned off access for other devices",
         "devices_network": "said yes to another home network",
         "devices_new_certificate": "made a new home certificate and took every device off the list",
         "device_paired": "paired {name}", "device_off": "turned off access for {name}",
         "device_code_stopped": f"stopped a pairing code after {devices.CODE_TRIES} wrong tries"}
PROBLEMS = {"port": "Another program on this computer is using the same port ({port}), so no device can connect. Close that program, or restart this computer.",
            "certificate": "The home certificate has ended or cannot be read, so no device can connect. Make a new one below.",
            "failed": "Other devices cannot connect because of an unexpected problem. Close Dashboard Plus safely and open it again."}
OWNERS_PASSWORD = "Only an owner, with their own password, can do that. Nothing was changed."


def _conn():
    return current_app.config["CONNECT"]()


def _data():
    return current_app.config["DATA_DIR"]


def _door() -> Door:
    """The running program's door; without one (such as in a test of pages) a shut one, for what it knows."""
    return current_app.config["DOOR"] or Door(current_app, _data())


def _look() -> None:
    """Open, shut or change the running door now, after a change here."""
    if current_app.config["DOOR"]:
        current_app.config["DOOR"].look()


# ----- what every request asks first (web/app.py) -----------------------------------------------------------------

def other_device() -> bool:
    """Whether this request came through the door, from another device. Only the door's own server can say so."""
    return bool(request.environ.get(MARK))


def let_in() -> bool:
    """Whether this request comes from a paired device whose access is on."""
    return has_request_context() and g.get("device") is not None


def is_open() -> bool:
    """Whether other devices can connect now, for the words at the top and bottom of every page."""
    door = current_app.config["DOOR"]
    return bool(door and door.open)


def at_the_door():
    """For a request from another device: (True, reply) to stop here, where a reply of None lets the page itself
    answer, or (False, None) for a paired device to go on to what every page asks next."""
    door, path = current_app.config["DOOR"], request.path
    if door is None or request.host.lower() not in {f"{name}:{door.port}" for name in door.names}:
        return True, (render_template("device.html", step="refused"), 403)
    origin = request.headers.get("Origin")
    if request.method not in ("GET", "HEAD") and origin != f"https://{request.host}" and (origin or path.startswith(CONNECT)):
        return True, (render_template("device.html", step="refused"), 403)
    if path.startswith("/static/"):
        return True, None
    if not sign_in.is_on(_data()):  # with Sign-in off no device is let in at all, paired or not (decision 0377)
        return True, (render_template("device.html", step="signin_off"), 403)
    if path.startswith("/sync/"):  # another computer of the household, which shows its own key there (decision 0381)
        return True, None
    g.device = devices.known(_data(), request.cookies.get(COOKIE, ""))
    if path == CONNECT or path.startswith(CONNECT + "/"):
        return True, None
    if g.device is None:
        return True, redirect(CONNECT)
    if path.strip("/").split("/", 1)[0].lower() in MAIN_ONLY and path != DISPLAY_CHOICE:
        return True, (render_template("device.html", step="main_only"), 403)
    return False, None


@tls_pages.after_app_request
def keep_cookie(response):
    """Once a day a used device's cookie starts its time again."""
    if let_in() and g.device["first_today"]:
        _give(response, request.cookies.get(COOKIE, ""))
    return response


def _give(response, key: str) -> None:
    response.set_cookie(COOKIE, key, max_age=COOKIE_DAYS * 86400, secure=True, httponly=True, samesite="Strict", path="/")


# ----- the pages a device opens before it is paired -----------------------------------------------------------------

def _how(app, data_dir, secure: str) -> str:
    """How to connect, the same page with and without TLS; it holds nothing about the household."""
    found = tls.home(data_dir)
    return app.jinja_env.get_template("device.html").render(step="how", home=found, secure=secure,
                                                            certificate=CERTIFICATE, check=f"{secure}{CONNECT}/check")


def without_tls(app, data_dir, path: str, secure: str) -> tuple[bytes, str] | None:
    """(body, kind) for the two addresses the door answers without TLS, or None to send the rest to https. A device
    needs the certificate before it can trust TLS here, and the page asks the person to compare its fingerprint."""
    if path == CONNECT:
        return _how(app, data_dir, secure).encode(), "text/html; charset=utf-8"
    if path == CERTIFICATE:
        found = tls.home(data_dir)
        return (found["der"], CERTIFICATE_KIND) if found else None
    return None


@tls_pages.before_request
def only_through_the_door():
    if request.path.startswith(CONNECT) and not other_device():
        return redirect("/settings/devices")
    return None


@tls_pages.get(CONNECT)
def how():
    if let_in():
        return render_template("device.html", step="paired", name=g.device["name"])
    return _how(current_app, _data(), f"https://{request.host}")


@tls_pages.get(CERTIFICATE)
def certificate():
    found = tls.home(_data())
    if found is None:
        return render_template("device.html", step="refused"), 404
    return current_app.response_class(found["der"], mimetype=CERTIFICATE_KIND)


@tls_pages.get(CONNECT + "/check")
def check():
    return render_template("device.html", step="check", minutes=devices.CODE_MINUTES)


@tls_pages.post(CONNECT + "/code")
def code():
    """The pairing code, checked on its own: this page has no page token to give away, so `at_the_door` asked that
    the press came from this very address."""
    try:
        key = devices.pair(_conn(), _data(), current_app.config["PAIRING"], request.form.get("code", ""))
    except devices.DeviceError as error:
        return render_template("device.html", step="check", problem=str(error), minutes=devices.CODE_MINUTES), 422
    response = redirect(CONNECT)
    _give(response, key)
    return response


# ----- Settings, Other devices at home ------------------------------------------------------------------------------

def _page(problem: str | None = None, status: int = 200, code: str | None = None, typed: str = ""):
    conn, door = _conn(), _door()
    style, found, where = dates.household_style(conn), tls.home(_data()), door.where()
    waiting = current_app.config["PAIRING"].waiting()
    rows = [dict(d, paired=dates.show(dates.saved_day(d["paired"]), style), seen=dates.show(dates.saved_day(d["seen"]), style))
            for d in devices.listing(_data())]
    history = [{"at": dates.show(dates.saved_day(h["at"]), style), "who": display.actor_text(h["actor"], conn),
                "what": WORDS.get(h["action"], "made a change").format(name=h["name"])} for h in devices.history(conn)]
    if found is not None:
        found = dict(found, ends=dates.show(found["ends"].date().isoformat(), style))
    return render_template(
        "setup_devices.html", on=where["on"], elsewhere=where["elsewhere"], paused=where["paused"],
        blocked=devices.sign_in_problem(conn, _data()), new_network=bool(where["new"]),
        open=door.open, port=door.port, names=door.names, home=found, warn=tls.HOME_WARN_DAYS, devices=rows,
        trouble=PROBLEMS[door.problem].format(port=devices.read(_data())["port"] or devices.FIRST_PORT) if door.problem else None,
        code=code, waiting=waiting, minutes=devices.CODE_MINUTES, tries=devices.CODE_TRIES, typed=typed,
        approvers=passwords.approvers(conn), me=signing.me(), sign_in_on=g.get("sign_in_on"), history=history,
        connect=CONNECT, problem=problem, done=DONE.get(request.args.get("done", ""))), status


def _done(word: str):
    return redirect(url_for("tls_pages.page", done=word))


def _sign_in_first() -> None:
    """Other devices need Sign-in on, so each is a signed-in person and never an owner by default."""
    problem = devices.sign_in_problem(_conn(), _data())
    if problem:
        raise devices.DeviceError(problem)


def _owner_says_yes() -> None:
    """Letting a device in shows it everything, so once an owner has a password it is asked for, as for anything
    sensitive (decision 0368). Turning access off asks nobody."""
    conn = _conn()
    by = request.form.get("by", "")[:64]
    asked = passwords.approvers(conn)
    if not signing.owner_or_off() or (asked and by not in [p["uid"] for p in asked]):
        raise devices.DeviceError(OWNERS_PASSWORD)
    if asked:
        passwords.check(conn, by, request.form.get("password", "")[:passwords.MOST + 50])


@tls_pages.get("/settings/devices")
def page():
    return _page()


@tls_pages.post("/settings/devices/on")
def turn_on():
    """Turn it on, or say yes to the network or the computer it is on now."""
    try:
        _sign_in_first()
        _owner_says_yes()
        devices.turn_on(_conn(), _data(), _door().addresses_now())
    except (devices.DeviceError, passwords.PasswordError) as error:
        return _page(str(error), 422)
    _look()
    return _done("on")


@tls_pages.post("/settings/devices/off")
def turn_off():
    devices.turn_off(_conn(), _data())
    current_app.config["PAIRING"].cancel()
    _look()
    return _done("off")


@tls_pages.post("/settings/devices/code")
def make_code():
    typed = request.form.get("name", "")[:200]
    try:
        _sign_in_first()
        name = devices.check_room(_data(), typed)
        _owner_says_yes()
    except (devices.DeviceError, passwords.PasswordError) as error:
        return _page(str(error), 422)
    return _page(code=current_app.config["PAIRING"].make(name), status=201)


@tls_pages.post("/settings/devices/code/stop")
def stop_code():
    current_app.config["PAIRING"].cancel()
    return _done("code-off")


@tls_pages.post("/settings/devices/<device_id>/off")
def take_off(device_id: str):
    return _done("removed" if devices.take_off(_conn(), _data(), device_id) else "gone")


@tls_pages.post("/settings/devices/new-certificate")
def new_certificate():
    try:
        _owner_says_yes()
        devices.start_again(_conn(), _data())
        sync_link.forget_joined(_data())  # computers that sync trusted the old certificate too (decision 0381)
    except (devices.DeviceError, passwords.PasswordError) as error:
        return _page(str(error), 422)
    current_app.config["PAIRING"].cancel()
    _look()
    return _done("new")
