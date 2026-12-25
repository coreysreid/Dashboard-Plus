"""Shared with me, everything others share with the signed-in person on one screen, and Settings, What I share: named details of a list that is only yours, for people or a group (decision 0378)."""
from __future__ import annotations

from datetime import date
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, jsonify, make_response, redirect, render_template, request, url_for

from dashboard.core import (connections, dates, list_filters, records, sensitive, users, users_offers as offers, users_owners as owning, users_password as passwords,
                            users_shares as sharing, watch)
from dashboard.core.schema import target_table
from dashboard.web import display, list_filter_pages

share_pages = Blueprint("share_pages", __name__)
DONE = {"changed": "Saved. It holds from now.", "same": "Nothing was changed: it was already like that.",
        "stopped": "Stopped. They cannot read it from now on. What they read before cannot be taken back."}
SEEN = {"yes": "It is yours now: only you see it.", "no": "You said no. Nothing changed for you.",
        "away": "Put away. You do not see it any more; nothing changed for anyone else.", "again": "You see it again."}
ROWS = 100  # of one list, before "Show all"
GROUP_ROWS = 20  # of a group's own list, which its people can open


def _conn():
    return current_app.config["CONNECT"]()


def _viewer() -> owning.Viewer:
    return current_app.config["VIEWER"]()


def _on() -> dict:
    """The lists that are switched on and that this person may see."""
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _every(lists: dict) -> dict:
    """All of them, for the core's own checks; only what `sharing` answers with is ever shown."""
    return getattr(lists, "every", lists)


def _names(conn) -> dict[str, str]:
    return {u["uid"]: u["name"] for u in users.listing(conn)}


# ----- Shared with me ------------------------------------------------------------------------------------------------

def _why(conn, via, whose: str) -> str:
    """Why this person can read a part: "Shared with you and with Example Troop"."""
    words = []
    for kind, uid in via:
        if kind == owning.PERSON:
            words.append("you")
        else:
            words.append("everyone in the household" if uid == owning.HOUSEHOLD else f"the group {owning.group(conn, uid)['name']}")
    return f"{whose} shares this with {' and with '.join(words)}."


def _light(info, column, value, today: date) -> str | None:
    """The status of a shared date that its list watches: "issue" once it has passed, "warning" while it is coming up.
    A rule that also looks at other details is left out, because its answer would say something about those."""
    rule = info.table.watch.get("expiring")
    if not rule or rule["date"] != column.name or rule.get("where") or rule.get("only_positive"):
        return None
    try:
        days = (date.fromisoformat(value) - today).days
    except (TypeError, ValueError):
        return None
    return "issue" if days < 0 else "warning" if days <= rule["warn_days"] else None


class _Words:
    """A shared value in words. A link is named only when this person can see the list it points into, or when the owner
    of that list shares its name with them too."""

    def __init__(self, conn, lists: dict, parts):
        self.conn, self.lists, self.every = conn, lists, _every(lists)
        self.formatter = display.Formatter(records.Records(conn, lists))
        self.named = {}
        for part in parts:
            column = display.name_column(self.every[part.name])
            if column is not None and column.name in part.details and column.name not in part.waits:
                self.named[part.name] = column.name

    def text(self, info, column, value) -> str:
        if value in (None, "", []):
            return ""
        if column.type not in ("link", "links"):
            return self.formatter.text(info, column, value)
        target = target_table(info.module.name, column)
        if target in self.lists:
            return self.formatter.text(info, column, value)
        if target not in self.named:
            return ""
        found = [sharing.linked_name(self.conn, self.every[target], v, self.named[target])
                 for v in (value if column.type == "links" else [value])]
        return ", ".join(name for name in found if name)


def _shared_part(conn, words: _Words, part: sharing.Part, whose: str, today: date) -> dict:
    """One list of somebody else's: only the shared details, and nothing that opens the record. It can be filtered
    (decision 0394) by the details that are shown as they are, never by one that waits behind Show, and a link is
    not used because its blank could say there is a link into a list this person does not see."""
    info, rows = words.every[part.name], []
    columns = [info.table.columns[d] for d in part.details]
    usable = {c.name: c for c in columns if c.name not in part.waits and not c.sensitive and c.type in list_filters.FILTERABLE and c.type != "link"}
    key = f"{part.name}~{part.owner}"  # which list's filter is in the address, when the same list is shared by two people
    mine = request.values.get("list") == key
    style = dates.household_style(conn)
    conditions, left_out = list_filters.parse(request.values, usable, style) if mine else ([], [])
    everything = 0
    for number, record in enumerate(sharing.read(conn, words.every, part), 1):
        cells = []
        for column in columns:
            label = display.column_label(info, column)
            if column.name in part.waits:
                cells.append({"show": url_for("share_pages.show", name=part.name, owner=part.owner,
                                              record=record["global_id"]) if column.name in record["saved"] else None,
                              "column": column.name, "label": f"Show {label.lower()}, row {number} of {whose}'s {display.table_title(info)}",
                              "waits": True})
            else:
                value = record["values"][column.name]
                cells.append({"text": words.text(info, column, value), "light": _light(info, column, value, today)})
        if any(c.get("text") or c.get("show") for c in cells):
            everything += 1
            if all(list_filters.matches(usable[c.column], c, record["values"][c.column],
                                        next(x["text"] for x, col in zip(cells, columns) if col.name == c.column))
                   for c in conditions):
                rows.append({"cells": cells, "href": None})
    more = len(rows) if len(rows) > ROWS and request.args.get("all") != part.name else 0
    here = f"/shared-with-me?{urlencode({'all': part.name, 'list': key} | list_filters.params(conditions))}" if conditions else \
        f"/shared-with-me?all={part.name}"
    filtering = list_filter_pages.build(
        usable, lambda c: display.column_label(info, c), style, conditions, left_out, len(rows) if conditions else None, everything,
        action=f"/shared-with-me#list-{part.name}", sort="", unfiltered=f"/shared-with-me#list-{part.name}", extra={"list": key},
        typed=mine, idp=f"f-{part.name}-{part.owner}-") if usable and everything else None
    return {"name": part.name, "title": display.table_title(info), "why": _why(conn, part.via, whose), "total": everything,
            "heads": [display.column_label(info, c) for c in columns], "rows": rows[:ROWS] if more else rows, "owner": part.owner,
            "all": f"{here}#list-{part.name}" if more else None, "opens": False, "filtering": filtering}


def _group_part(conn, words: _Words, info, marks, due: dict) -> dict:
    """One list that belongs to a group: its records by name, each with a link, since the people in it can open them.
    Its sensitive details wait on the record's own page."""
    store, name = words.formatter.records, info.name
    part = {"name": name, "title": display.table_title(info), "opens": True, "all": f"/t/{name}", "total": store.count(name),
            "heads": [], "rows": []}
    if info.table.private:  # only its number and a link, as on Home (decision 0120)
        return part
    first = None if info.table.record_name else display.name_column(info)
    columns = [c for c in display.list_columns(info) if c.type != "links" and c is not first
               and not sharing.behind_show(marks, name, c)]
    rows = store.page(name, limit=GROUP_ROWS)
    for column in columns:
        part["heads"].append(display.column_label(info, column))
    rule = info.table.watch.get("expiring") or {}
    for row in rows:
        light = watch_light(due.get((name, row["id"])))
        cells = [{"text": words.text(info, c, row.get(c.name)), "light": light if c.name == rule.get("date") else None}
                 for c in columns]
        part["rows"].append({"href": f"/t/{name}/{row['id']}", "name": display.display_name(info, row, store), "cells": cells})
    if part["total"] <= len(rows):
        part["all"] = None
    return part


def watch_light(days) -> str | None:
    return None if days is None else "issue" if days < 0 else "warning"


def _sections(conn, lists: dict, viewer: owning.Viewer) -> list[dict]:
    """Everything shared with this person, by whose it is: first the people, then the groups they are in."""
    every, today, names = _every(lists), date.today(), _names(conn)
    parts = sharing.shared_with(conn, every, viewer)
    words, marks, found = _Words(conn, lists, parts), sensitive.marks(conn), []
    for uid, name in names.items():
        theirs = [_shared_part(conn, words, p, name, today) for p in parts if p.owner == uid]
        if theirs:
            found.append({"key": f"person-{uid}", "whose": name, "group": False, "lists": theirs})
    held, machinery = owning.owners(conn), connections.machinery(every)
    groups = [g for g in owning.my_groups(conn, viewer) if g["kind"] != owning.HOUSEHOLD]
    theirs = {g["uid"]: [n for together in owning.sets(every).values() if owning.owner_of(held, together) == (owning.GROUP, g["uid"])
                         for n in together if n in lists and n not in machinery] for g in groups}
    wanted = {n for names in theirs.values() for n in names if lists[n].table.watch.get("expiring")
              and not watch.kept_private(lists[n])}
    due = {(i.table, i.record_id): i.sort_key for i in watch.expiring(conn, lists, today, only=wanted)} if wanted else {}
    for group in groups:
        if theirs[group["uid"]]:
            found.append({"key": f"group-{group['uid']}", "whose": group["name"], "group": True,
                          "lists": [_group_part(conn, words, lists[n], marks, due) for n in theirs[group["uid"]]]})
    for section in found:
        lights = [c.get("light") for part in section["lists"] for r in part["rows"] for c in r["cells"]]
        section |= {"records": sum(p["total"] for p in section["lists"]), "passed": lights.count("issue"),
                    "coming": lights.count("warning")}
    return found


@share_pages.get("/shared-with-me")
def shared_with_me():
    conn, viewer = _conn(), _viewer()
    return render_template("shared_with_me.html", signed_in_now=viewer.uid is not None,
                           sections=_sections(conn, _on(), viewer) if viewer.uid else [], waiting=_waiting(conn, viewer),
                           away=_away(conn, viewer), done=SEEN.get(request.args.get("done", "")))


def _waiting(conn, viewer: owning.Viewer) -> list[dict]:
    """Lists somebody asks this person to take over (decision 0383): the lists' names and who asks, nothing in them."""
    every, names = _every(_lists()), _names(conn)
    return [{"list": o["list"], "by": o["by"], "who": names.get(o["by"], "Somebody"),
             "titles": ", ".join(display.table_title(every[n]) for n in o["lists"])} for o in offers.waiting(conn, every, viewer)]


def _away(conn, viewer: owning.Viewer) -> list[dict]:
    every, names = _every(_on()), _names(conn)
    return [{"name": p.name, "owner": p.owner, "title": display.table_title(every[p.name]), "whose": names.get(p.owner, "")}
            for p in sharing.shared_with(conn, every, viewer, away=True)]


@share_pages.post("/shared-with-me/offer/<name>")
def answer_offer(name: str):
    """Yes or no to taking over a list (decision 0383)."""
    said = request.form.get("answer")
    if said not in ("yes", "no"):
        abort(404)
    try:
        offers.answer(_conn(), _every(_lists()), _viewer(), name, said == "yes", request.form.get("by", ""))
    except owning.OwnerError as error:  # the same answer whether there is such a list or not
        return render_template("error.html", message=str(error)), 404
    return redirect(url_for("share_pages.shared_with_me", done=said))


@share_pages.post("/shared-with-me/seeing/<name>/<owner>")
def seeing(name: str, owner: str):
    """Stop seeing a list somebody shares, or see it again; only for the person who presses it (decision 0383)."""
    conn, viewer, away = _conn(), _viewer(), request.form.get("see") != "again"
    if not any((p.name, p.owner) == (name, owner) for p in sharing.shared_with(conn, _every(_on()), viewer, away=not away)):
        return render_template("error.html", message=offers.NOT_SHARED), 404
    offers.stop_seeing(conn, viewer, name, owner, away)
    return redirect(url_for("share_pages.shared_with_me", done="away" if away else "again"))


@share_pages.post("/shared-with-me/show/<name>/<owner>/<record>")
def show(name: str, owner: str, record: str):
    """One shared detail that waits behind Show: a pressed button with the page's token, never a link, and never kept by
    the browser (decision 0123)."""
    conn, lists = _conn(), _on()
    every, column = _every(lists), request.form.get("column", "")
    found = sharing.show(conn, every, _viewer(), name, owner, record, column)
    if found is None:
        abort(404)
    part, value = found
    info = every[name]
    words = _Words(conn, lists, sharing.shared_with(conn, every, _viewer()))
    text = words.text(info, info.table.columns[column], value)
    if request.accept_mimetypes.best == "application/json":
        response = jsonify({"text": text})
    else:
        response = make_response(render_template(
            "reveal.html", info=info, label=display.column_label(info, info.table.columns[column]), text=text,
            title=display.table_title(info), shared_by=_names(conn).get(part.owner, "")))
    response.headers["Cache-Control"] = "no-store"
    return response


# ----- Settings, What I share ----------------------------------------------------------------------------------------

def _lists() -> dict:
    """Every list this person may see, switched on or not."""
    return current_app.config["LISTS_FOR_REQUEST"]()


def _who(conn, to: tuple[str, str], names: dict[str, str]) -> str:
    kind, uid = to
    if kind == owning.PERSON:
        return names.get(uid, "somebody who is no longer here")
    if uid == owning.HOUSEHOLD:
        return "Everyone in the household"
    found = next((g for g in owning.my_groups(conn, _viewer()) if g["uid"] == uid), None)
    return f"The group {found['name']}" if found else "A group you are not in"


def _labels(info, details) -> list[str]:
    return [display.column_label(info, c) for c in info.table.columns.values() if c.name in details]


def _choices(conn) -> list[tuple[str, str]]:
    """Who this person can share with: anybody else, a group they are in, or the household."""
    viewer = _viewer()
    return [c for c in owning.choices(conn, viewer) if c != (owning.PERSON, viewer.uid)]


def _changes(conn, lists: dict, names: dict[str, str]) -> list[dict]:
    style, several, found = dates.household_style(conn), users.more_than_one(conn), []
    for line in sharing.history(conn, _viewer()):
        info, who = _every(lists).get(line["list"]), _who(conn, line["to"], names)
        title = display.table_title(info) if info is not None and line["list"] in lists else "a list you no longer see"
        shared = _labels(info, line["after"]) if info is not None and line["list"] in lists else []
        what = (f"{title}: {who} can now read {', '.join(shared) or 'some details'}" if line["after"]
                else f"stopped sharing {title} with {who[:1].lower() + who[1:] if line['to'][0] == owning.GROUP else who}")
        found.append({"at": dates.show(dates.saved_day(line["at"]), style), "who": display.actor_text(line["actor"], conn, several),
                      "what": what})
    return found


@share_pages.get("/settings/shares")
def shares_page():
    conn, lists, viewer = _conn(), _lists(), _viewer()
    names, rows = _names(conn), []
    if viewer.uid is not None:
        now, choices = sharing.given(conn, _every(lists), viewer), _choices(conn)
        mine = sharing.owned(conn, _every(lists), viewer.uid)
        for name in (n for n in lists if n in mine):
            info, shared = lists[name], now.get(name, {})
            rows.append({"name": name, "title": display.table_title(info), "shared": [
                {"kind": to[0], "uid": to[1], "who": _who(conn, to, names), "can_change": to in choices,
                 "details": _labels(info, [d for d, works in details.items() if works]),
                 "waiting": _labels(info, [d for d, works in details.items() if not works])}
                for to, details in shared.items()],
                "others": [{"kind": to[0], "uid": to[1], "who": _who(conn, to, names)} for to in choices if to not in shared]})
    return render_template("setup_shares.html", lists=rows, signed_in_now=viewer.uid is not None,
                           history=_changes(conn, lists, names), done=DONE.get(request.args.get("done", "")))


def _share_page(name: str, to: tuple[str, str], problem: str | None = None, status: int = 200, chosen=None):
    conn, lists, viewer = _conn(), _lists(), _viewer()
    every = _every(lists)
    if viewer.uid is None or name not in sharing.owned(conn, every, viewer.uid) or to not in _choices(conn):
        abort(404)
    info, marks, names = lists[name], sensitive.marks(conn), _names(conn)
    shared = sharing.given(conn, every, viewer).get(name, {}).get(to, {})
    ticked = set(shared) if chosen is None else chosen
    plain, private = [], []
    for column in sharing.shareable(info):
        words = None
        if column.type in ("link", "links"):
            target = every.get(target_table(info.module.name, column))
            if target is not None:
                words = (f"Shows the name from {display.table_title(target)}, to anyone who can see that list or its name."
                         if target.name in lists else None)
        reason = None
        if sharing.asks(marks, info, column):
            why = sensitive.reason(info.table, column) or sensitive.list_reason(info.table)
            reason = (sensitive.REASONS[why] if why else "who to ask, or where a code is kept"
                      if column.guard == "where_kept" else sensitive.YOURS)
        (private if reason else plain).append(
            {"name": column.name, "label": display.column_label(info, column), "words": words, "reason": reason,
             "ticked": column.name in ticked, "waiting": shared.get(column.name) is False})
    return render_template("setup_share.html", name=name, title=display.table_title(info), to=to, who=_who(conn, to, names),
                           group=to[0] == owning.GROUP, plain=plain, private=private, shared=bool(shared),
                           problem=problem), status


@share_pages.get("/settings/shares/<name>/<kind>/<uid>")
def share_page(name: str, kind: str, uid: str):
    return _share_page(name, (kind, uid))


@share_pages.post("/settings/shares/<name>/<kind>/<uid>")
def change_share(name: str, kind: str, uid: str):
    conn, viewer, stop = _conn(), _viewer(), bool(request.form.get("stop"))
    every = _every(_lists())
    if viewer.uid is None or name not in sharing.owned(conn, every, viewer.uid):
        abort(404)
    chosen = set() if stop else set(request.form.getlist("detail"))
    try:
        done = sharing.set_share(conn, every, viewer, name, (kind, uid), chosen,
                                 request.form.get("password", "")[:passwords.MOST + 50])
    except (owning.OwnerError, passwords.PasswordError) as error:
        return _share_page(name, (kind, uid), str(error), 422, chosen)
    return redirect(url_for("share_pages.shares_page", done=("changed" if chosen else "stopped") if done else "same"))
