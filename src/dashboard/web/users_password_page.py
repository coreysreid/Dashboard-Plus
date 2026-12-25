"""Settings, Your password (decision 0367): set, change or remove one password for each person, use or make a recovery code, and an owner's reset; nobody is asked for one until somebody sets one."""
from __future__ import annotations

from flask import Blueprint, current_app, g, redirect, render_template, request, url_for

from dashboard.core import dates, users, users_password as passwords
from dashboard.web import users_sign_in_page as signing

password_pages = Blueprint("password_pages", __name__)
LONGEST = passwords.MOST + 50  # a longer one is still seen as too long, and nothing bigger is worked on
DONE = {"changed": "Your password was changed.", "removed": "The password was removed.",
        "given": "Saved. Tell them the password. They change it the first time they use it.",
        "reset": "Reset. Tell them the new password. They change it the first time they use it."}
WORDS = {"set": "{name} set a password", "changed": "{name} changed their password",
         "removed": "{name} removed their password", "code_used": "{name} used a recovery code and set a new password",
         "new_code": "{name} made a new recovery code", "given": "{who} gave {name} a first password",
         "reset": "{who} reset {name}'s password", "wait_started": "Five wrong tries in a row for {name}",
         "reset_file": "Every password was cleared by the reset file in the data folder",
         "sign_in_on": "{who} turned sign-in on", "sign_in_off": "{who} turned sign-in off",
         "sign_in_off_alone": "Sign-in was turned off, because no owner had a password",
         "pin_set": "{name} set a PIN", "pin_removed": "{name} removed their PIN",
         "pin_stopped": "Five wrong PINs in a row for {name}, so the PIN stopped"}
SIGN_IN_FIRST = "Sign-in is on, and it needs everyone's password. Turn it off first in Settings, Sign-in. Nothing was changed."
GIVEN_BY_AN_OWNER = "While sign-in is on, an owner gives a new person their first password. Nothing was changed."


def _conn():
    return current_app.config["CONNECT"]()


def _typed(field: str) -> str:
    return request.form.get(field, "")[:LONGEST]


def _page(problem: str | None = None, status: int = 200, at: str = ""):
    """The page. Nothing typed is ever put back into it."""
    conn = _conn()
    style = dates.household_style(conn)
    found = passwords.people(conn)
    names = {u["uid"]: u["name"] for u in users.listing(conn)}
    rows = [dict(p, since=dates.show(dates.saved_day(p["set_at"]), style) if p["set_at"] else None) for p in found]
    history = [{"at": dates.show(dates.saved_day(line["at"]), style), "what": WORDS.get(line["action"], "A change").format(
        name=names.get(line["user_uid"], "someone"), who=users.actor_name(conn, line["actor"]) or "An owner")}
        for line in passwords.history(conn, 20)]
    return render_template("setup_password.html", people=rows, any_set=any(p["has_password"] for p in found),
                           approvers=passwords.approvers(conn), history=history, problem=problem, at=at,
                           sign_in_on=g.get("sign_in_on"), me=signing.me(),
                           least=passwords.LEAST, reset_file=passwords.RESET_FILE,
                           done=DONE.get(request.args.get("done", ""))), status


def _code_page(code: str, uid: str):
    """The recovery code, in this one reply only: never in an address, a log or the data file."""
    person = users.get(_conn(), uid)
    return render_template("setup_password_code.html", code=code, name=person["name"]), 201


def _refused(error, uid: str):
    return _page(str(error), 422, at=uid)


def _stay(answer, uid: str):
    """A new password ends every sign-in made with the old one, except the browser that changed it (decision 0369)."""
    return signing.signed_in(answer, uid) if signing.me() and signing.me()["uid"] == uid else answer


@password_pages.get("/settings/password")
def page():
    return _page()


@password_pages.post("/settings/password/<uid>/set")
def set_first(uid: str):
    if g.get("sign_in_on"):  # or somebody signed in could take a new person's name (decision 0369)
        return _refused(GIVEN_BY_AN_OWNER, uid)
    try:
        code = passwords.set_first(_conn(), uid, _typed("password"), _typed("again"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return _code_page(code, uid)


@password_pages.post("/settings/password/<uid>/change")
def change(uid: str):
    try:
        code = passwords.change(_conn(), uid, _typed("current"), _typed("password"), _typed("again"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return _stay(_code_page(code, uid) if code else redirect(url_for("password_pages.page", done="changed")), uid)


@password_pages.post("/settings/password/<uid>/remove")
def remove(uid: str):
    if g.get("sign_in_on"):
        return _refused(SIGN_IN_FIRST, uid)
    try:
        passwords.remove(_conn(), uid, _typed("current"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return redirect(url_for("password_pages.page", done="removed"))


@password_pages.post("/settings/password/<uid>/code")
def new_code(uid: str):
    try:
        code = passwords.new_recovery_code(_conn(), uid, _typed("current"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return _code_page(code, uid)


@password_pages.post("/settings/password/<uid>/forgotten")
def forgotten(uid: str):
    try:
        code = passwords.use_code(_conn(), uid, request.form.get("code", "")[:60], _typed("password"), _typed("again"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return _stay(_code_page(code, uid), uid)


@password_pages.post("/settings/password/<uid>/give")
def give(uid: str):
    """An owner gives another person a first password, or resets one they forgot."""
    try:
        had = passwords.give_first(_conn(), request.form.get("by", "")[:64], _typed("by_password"), uid,
                                   _typed("password"), _typed("again"))
    except passwords.PasswordError as error:
        return _refused(error, uid)
    return redirect(url_for("password_pages.page", done="reset" if had else "given"))
