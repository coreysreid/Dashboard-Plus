"""Settings, Who uses Dashboard Plus (decision 0309): list the people who use it with their role, rename, link "This is me" to a People record, add a person and turn one off or back on, and name a child's carer (decision 0311); while sign-in is on only an owner changes it (decision 0310)."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from dashboard.core import dates, ownership, users
from dashboard.web import display

who_uses_pages = Blueprint("who_uses_pages", __name__)
PEOPLE = users.PEOPLE
DONE = {"added": "Added. They are a member.", "renamed": "Renamed.", "linked": "Saved.",
        "unlinked": "Saved. They are not linked to a People record now.", "off": "Turned off.",
        "on": "Turned back on.", "same": "Nothing was changed: it was already like that.",
        "carer": "Saved. Records about this child added from now on are kept for their carer."}
ROLE_WORDS = {"owner": "Owner", "member": "Member"}


def _conn():
    return current_app.config["CONNECT"]()


def _people(conn) -> list[dict] | None:
    """Everyone in People who could be "This is me", those who live here first; None when People is switched off."""
    if PEOPLE not in current_app.config["REGISTRY_FOR_REQUEST"]() or not users.people_ready(conn):
        return None
    rows = conn.execute(f"SELECT name, global_id, lives_here FROM {PEOPLE} WHERE deleted_at IS NULL "
                        f"AND global_id IS NOT NULL ORDER BY lives_here DESC, name COLLATE NOCASE, id").fetchall()
    return [dict(r) for r in rows]


def _linked_names(conn) -> dict[str, dict]:
    """{permanent ID: {name, deleted}} for every People record someone in the list is linked to."""
    if not users.people_ready(conn):
        return {}
    wanted = [u["people_global_id"] for u in users.listing(conn) if u["people_global_id"]]
    if not wanted:
        return {}
    marks = ", ".join("?" for _ in wanted)
    return {r["global_id"]: {"name": r["name"], "deleted": bool(r["deleted_at"])}
            for r in conn.execute(f"SELECT global_id, name, deleted_at FROM {PEOPLE} WHERE global_id IN ({marks})",
                                  wanted)}


def _history_words(entry: dict, names: dict[int, str]) -> str:
    """One change to the list in plain words, naming the person by their name now."""
    name = names.get(entry["record_id"], "someone")
    before, after = entry["before"], entry["after"]
    return {
        "user_first_owner": f"listed {after.get('name', name)} as the first owner",
        "user_added": f"added {after.get('name', name)} as a member",
        "user_renamed": f"renamed {before.get('name', name)} to {after.get('name', name)}",
        "user_linked": (f"linked {name} to a People record" if after.get("people_global_id")
                        else f"took off {name}'s link to a People record"),
        "user_off": f"turned off {name}",
        "user_on": f"turned {name} back on",
        "user_off_kept": f"kept {name} turned off after a restore",
    }.get(entry["action"], f"changed {name}")


def _page(problem: str | None = None, status: int = 200, typed: str = ""):
    conn = _conn()
    style = dates.household_style(conn)
    found = users.listing(conn)
    linked = _linked_names(conn)
    owners_on = users.active_owners(conn)
    rows = []
    for u in found:
        link = linked.get(u["people_global_id"]) if u["people_global_id"] else None
        rows.append({"uid": u["uid"], "name": u["name"], "role": ROLE_WORDS.get(u["role"], u["role"]),
                     "on": not u["disabled_at"], "link": u["people_global_id"],
                     "link_name": link["name"] if link and not link["deleted"] else None,
                     "link_gone": bool(u["people_global_id"]) and (link is None or link["deleted"]),
                     "last_owner": u["role"] == "owner" and not u["disabled_at"] and owners_on <= 1,
                     "off_since": dates.show(u["disabled_at"][:10], style) if u["disabled_at"] else None})
    names = {u["id"]: u["name"] for u in found}
    several = users.more_than_one(conn)
    history = [{"at": dates.show(e["at"][:10], style), "who": display.actor_text(e["actor"], conn, several),
                "what": _history_words(e, names)} for e in users.history(conn)]
    from dashboard.core import users_sign_in
    first = next((u for u in found if u["uid"] == ownership.first_owner(conn)), None)
    children = [dict(c, since=dates.show(c["named_at"][:10], style) if c["named_at"] else None)
                for c in ownership.children(conn)] if PEOPLE in current_app.config["REGISTRY_FOR_REQUEST"]() else []
    return render_template("setup_who_uses.html", first_owner=first["name"] if first else None, children=children, on=[r for r in rows if r["on"]], off=[r for r in rows if not r["on"]],
                           sign_in_on=users_sign_in.is_on(current_app.config["DATA_DIR"]), several_on=len([r for r in rows if r["on"]]) > 1,
                           people=_people(conn), history=history, problem=problem, typed=typed,
                           done=DONE.get(request.args.get("done", "")), name_max=users.NAME_MAX), status


OWNERS_ONLY = "Only an owner who is signed in can change this list while sign-in is on. Nothing was changed."


@who_uses_pages.before_request
def owners_only_while_on():
    """While sign-in is on (decision 0310), only a signed-in owner changes this list; anyone signed in may look."""
    if request.method != "POST":
        return None
    from flask import g
    from dashboard.core import users_sign_in
    me = g.get("signed_in")
    if users_sign_in.is_on(current_app.config["DATA_DIR"]) and (me is None or me["role"] != "owner"):
        return _page(OWNERS_ONLY, 403)
    return None


def _after(result: bool, done: str):
    return redirect(url_for("who_uses_pages.who_uses", done=done if result else "same"))


@who_uses_pages.get("/settings/who-uses")
def who_uses():
    return _page()


@who_uses_pages.post("/settings/who-uses/add")
def add():
    typed = request.form.get("name", "")[:200]
    try:
        users.add(_conn(), typed)
    except users.UserError as error:
        # Only a name that was too long comes back to be shortened; a refused card number or code never does (0141).
        return _page(str(error), 422, typed=typed if str(error) == users.NAME_TOO_LONG else "")
    return redirect(url_for("who_uses_pages.who_uses", done="added"))


@who_uses_pages.post("/settings/who-uses/<uid>/rename")
def rename(uid: str):
    try:
        return _after(users.rename(_conn(), uid, request.form.get("name", "")[:200]), "renamed")
    except users.UserError as error:
        return _page(str(error), 422)


@who_uses_pages.post("/settings/who-uses/<uid>/me")
def link(uid: str):
    chosen = request.form.get("person", "")[:64] or None
    try:
        return _after(users.link_person(_conn(), uid, chosen), "linked" if chosen else "unlinked")
    except users.UserError as error:
        return _page(str(error), 409)


@who_uses_pages.post("/settings/who-uses/<uid>/off")
def turn_off(uid: str):
    try:
        return _after(users.turn_off(_conn(), uid), "off")
    except users.UserError as error:
        return _page(str(error), 409)


@who_uses_pages.post("/settings/who-uses/<uid>/on")
def turn_on(uid: str):
    try:
        return _after(users.turn_on(_conn(), uid), "on")
    except users.UserError as error:
        return _page(str(error), 409)


@who_uses_pages.post("/settings/who-uses/carer")
def name_carer():
    """Name the one person who cares for a child (decision 0311), once."""
    from flask import g
    me = g.get("signed_in")
    try:
        ownership.name_carer(_conn(), request.form.get("child", "")[:64], request.form.get("carer", "")[:64],
                             actor="person" if me is None else users.ACTOR_PREFIX + me["uid"])
    except ownership.OwnershipError as error:
        return _page(str(error), 409)
    return redirect(url_for("who_uses_pages.who_uses", done="carer"))
