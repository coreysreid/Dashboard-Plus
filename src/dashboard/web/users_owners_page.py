"""Settings, Who sees each list and Groups (decision 0375): choose the household, one person or a group for each list, and make groups, add or take out people, and rename them."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, g, redirect, render_template, request, url_for

from dashboard.core import dates, users, users_offers as offers, users_owners as owning, users_password as passwords
from dashboard.web import display

owner_pages = Blueprint("owner_pages", __name__)
DONE = {"changed": "Saved. It holds from now.", "offered": "Asked. The list stays as it is until they say yes.",
        "taken_back": "Taken back. The list stays as it is.", "same": "Nothing was changed: it was already like that.",
        "added": "Group made. You are its leader.", "renamed": "Renamed.", "in": "Added to the group.",
        "out": "Taken out of the group.", "left": "You left the group.", "role": "Saved."}


def _conn():
    return current_app.config["CONNECT"]()


def _viewer() -> owning.Viewer:
    return current_app.config["VIEWER"]()


def _lists() -> dict:
    """Every list this person may see, switched on or not."""
    return current_app.config["LISTS_FOR_REQUEST"]()


def _every() -> dict:
    """All of them, for the core's own checks; only names from `_lists` are ever shown."""
    lists = _lists()
    return getattr(lists, "every", lists)


def _back(where: str, done: str, **more):
    return redirect(url_for(f"owner_pages.{where}", done=done, **more))


# ----- who sees each list --------------------------------------------------------------------------------------------

def _names(conn) -> dict[str, str]:
    return {u["uid"]: u["name"] for u in users.listing(conn)}


def _owner_words(conn, owner: tuple[str, str], me: str | None, names: dict[str, str]) -> str:
    """Who a list belongs to, for the person looking. A group they are not in is never named."""
    kind, uid = owner
    if kind == owning.PERSON:
        return "Only me" if uid == me else f"Only {names.get(uid, 'somebody who is no longer here')}"
    if uid == owning.HOUSEHOLD:
        return "Everyone in the household"
    found = next((x for x in owning.my_groups(conn, owning.Viewer(me)) if x["uid"] == uid), None)
    return f"The group {found['name']}" if found else "A group you are not in"


def _titles(lists: dict, names) -> list[str]:
    return [display.table_title(lists[n]) for n in names if n in lists]


def _set_words(lists: dict, names: list[str]) -> str:
    """"Items, with Batches and Stock in and out": the lists that have one owner, by the first one's title."""
    first, *rest = _titles(lists, names)
    if not rest:
        return first
    return f"{first}, with {', '.join(rest[:-1])}{' and ' if rest[:-1] else ''}{rest[-1]}"


def _changes(conn, names: dict[str, str]) -> list[dict]:
    """The latest changes of who sees a list, newest first, naming only what this person can see."""
    lists, me, style = _lists(), _viewer().uid, dates.household_style(conn)
    several, found = users.more_than_one(conn), []
    for line in owning.history(conn, _every(), _viewer()):
        titles = _titles(lists, line["after"]["lists"])
        words = [_owner_words(conn, tuple(line[side]["owner"]), me, names) for side in ("before", "after")]
        found.append({"at": dates.show(dates.saved_day(line["at"]), style), "who": display.actor_text(line["actor"], conn, several),
                      "what": f"changed who sees {', '.join(titles) or 'a list you no longer see'}: "
                              f"{words[0]} before, {words[1]} now", "sort": line["at"]})
    every = _every()
    for line in offers.history(conn, _viewer()):  # decision 0383; only people it is between ever see these
        title = ", ".join(display.table_title(every[n]) for n in line["lists"] if n in every) or "a list you no longer see"
        to = "you" if line["to"] == me else names.get(line["to"], "somebody who is no longer here")
        what = {"offered": f"asked {to} to take over {title}", "refused": f"said no to taking over {title}",
                "taken_back": f"no longer asks {to} to take over {title}"}[line["state"]]
        found.append({"at": dates.show(dates.saved_day(line["at"]), style), "who": display.actor_text(line["actor"], conn, several),
                      "what": what, "sort": line["at"]})
    return sorted(found, key=lambda h: h["sort"], reverse=True)[:30]


@owner_pages.get("/settings/lists")
def lists_page():
    conn, lists, viewer = _conn(), _lists(), _viewer()
    held, names = owning.owners(conn), _names(conn)
    asked = offers.offered(conn, _every(), viewer) if viewer.uid else {}
    groups: dict[str, dict] = {}
    for first, together in owning.sets(lists).items():
        info, owner = lists[first], owning.owner_of(held, together)
        groups.setdefault(info.module.name, {"title": info.module.title, "lists": []})["lists"].append(
            {"name": first, "title": _set_words(lists, together), "short": display.table_title(info),
             "seen_by": _owner_words(conn, owner, viewer.uid, names), "asked": names.get(asked.get(first)),
             "mine": owning.decides(conn, owner, viewer.uid)})
    return render_template("setup_lists.html", groups=list(groups.values()), signed_in=g.get("signed_in"),
                           history=_changes(conn, names), done=DONE.get(request.args.get("done", "")))


def _list_page(name: str, problem: str | None = None, status: int = 200, chosen: str | None = None):
    conn, lists, viewer = _conn(), _lists(), _viewer()
    together = next((n for n in owning.sets(lists).values() if name in n), None)
    if together is None:
        abort(404)
    names, owner = _names(conn), owning.owner_of(owning.owners(conn), together)
    needs, options = owning.needs(lists), []
    needed = sorted(set().union(*(needs[n] for n in together)) - set(together))
    for kind, uid in owning.choices(conn, viewer):
        if (kind, uid) == (owning.PERSON, viewer.uid):
            label, words = "Only me", "Nobody else here sees it."
        elif kind == owning.PERSON:
            label = f"Only {names[uid]}"
            words = ("They are asked first, and it moves when they say yes. Then you do not see "
                     "it any more, and only they can give it back.")
        elif uid == owning.HOUSEHOLD:
            label, words = "Everyone in the household", "Everybody who uses Dashboard Plus, as it starts out."
        else:
            label = f"A group: {owning.group(conn, uid)['name']}"
            words = "The people in it now: " + ", ".join(m["name"] for m in owning.members(conn, uid) if m["on"]) + "."
        options.append({"value": f"{kind}:{uid}", "label": label, "words": words})
    return render_template("setup_list_owner.html", name=together[0], title=_set_words(lists, together),
                           short=display.table_title(lists[together[0]]), options=options,
                           chosen=chosen or f"{owner[0]}:{owner[1]}",
                           seen_by=_owner_words(conn, owner, viewer.uid, names),
                           may=owning.decides(conn, owner, viewer.uid), who=owning.who_decides(conn, owner),
                           goes_with=_titles(lists, sorted(owning.goes_with(_every(), together) - set(together))),
                           asked=names.get(offers.offered(conn, _every(), viewer).get(together[0])) if viewer.uid else None,
                           needed=_titles(lists, needed), asks=owning.sensitive(conn, lists, together), signed_in=g.get("signed_in"),
                           problem=problem), status


@owner_pages.get("/settings/lists/<name>")
def list_page(name: str):
    return _list_page(name)


@owner_pages.post("/settings/lists/<name>")
def change_list(name: str):
    if name not in _lists():
        abort(404)
    chosen = request.form.get("owner", "")[:100]
    kind, _, uid = chosen.partition(":")
    try:
        done = offers.give(_conn(), _every(), _viewer(), name, (kind, uid),
                                request.form.get("password", "")[:passwords.MOST + 50])
    except (owning.OwnerError, passwords.PasswordError) as error:
        return _list_page(name, str(error), 422, chosen)
    return _back("lists_page", done)


@owner_pages.post("/settings/lists/<name>/take-back")
def take_back(name: str):
    if name not in _lists():
        abort(404)
    try:
        offers.take_back(_conn(), _every(), _viewer(), name)
    except owning.OwnerError as error:
        return render_template("error.html", message=str(error)), 409
    return _back("lists_page", "taken_back")


# ----- groups --------------------------------------------------------------------------------------------------------

GROUP_WORDS = {"group_added": "made the group {name}", "group_renamed": "renamed it to {name}",
               "group_member_added": "added {person}", "group_member_removed": "took {person} out",
               "group_member_role": "made {person} a {role}"}


def _groups_page(problem: str | None = None, status: int = 200, typed: str = ""):
    conn, lists, viewer = _conn(), _lists(), _viewer()
    names, style, several = _names(conn), dates.household_style(conn), users.more_than_one(conn)
    everybody = [u for u in users.listing(conn) if not u["disabled_at"]]
    rows = []
    for group in owning.my_groups(conn, viewer):
        inside, uid = owning.members(conn, group["uid"]), group["uid"]
        belongs = owning.group_lists(conn, _every(), uid)
        rows.append({"uid": uid, "name": group["name"], "household": group["kind"] == owning.HOUSEHOLD,
                     "leads": owning.leads(conn, viewer.uid, uid), "lists": _titles(lists, belongs),
                     "members": [m | {"role_words": owning.ROLES[m["role"]], "me": m["uid"] == viewer.uid} for m in inside],
                     "others": [u for u in everybody if u["uid"] not in {m["uid"] for m in inside}],
                     "asks": owning.joining_asks(conn, _every(), uid),
                     "history": [{"at": dates.show(dates.saved_day(h["at"]), style),
                                  "who": display.actor_text(h["actor"], conn, several),
                                  "what": GROUP_WORDS[h["action"]].format(
                                      name=h["line"].get("name"), person=names.get(h["line"].get("user"), "somebody"),
                                      role=owning.ROLES.get(h["line"].get("role"), "").lower())}
                                 for h in owning.group_history(conn, uid)]})
    return render_template("setup_groups.html", groups=rows, signed_in=g.get("signed_in"), problem=problem,
                           typed=typed, name_max=users.NAME_MAX, done=DONE.get(request.args.get("done", ""))), status


@owner_pages.get("/settings/groups")
def groups_page():
    return _groups_page()


@owner_pages.post("/settings/groups")
def add_group():
    typed = request.form.get("name", "")[:200]
    try:
        owning.create_group(_conn(), _viewer(), typed)
    except owning.OwnerError as error:
        # Only a name that was too long or taken comes back; a refused card number or code never does (0141).
        return _groups_page(str(error), 422,
                            typed if str(error) in (users.NAME_TOO_LONG, owning.NAME_TAKEN) else "")
    return _back("groups_page", "added")


@owner_pages.post("/settings/groups/<uid>/<what>")
def change_group(uid: str, what: str):
    conn, viewer, person = _conn(), _viewer(), request.form.get("person", "")[:64]
    try:
        if what == "rename":
            done = "renamed" if owning.rename_group(conn, viewer, uid, request.form.get("name", "")[:200]) else "same"
        elif what == "add":
            owning.add_member(conn, _every(), viewer, uid, person,
                              request.form.get("password", "")[:passwords.MOST + 50])
            done = "in"
        elif what == "remove":
            owning.remove_member(conn, viewer, uid, person)
            done = "left" if person == viewer.uid else "out"
        elif what == "role":
            done = "role" if owning.set_role(conn, viewer, uid, person, request.form.get("role", "")) else "same"
        else:
            abort(404)
    except (owning.OwnerError, passwords.PasswordError) as error:
        return _groups_page(str(error), 422)
    return _back("groups_page", done)
