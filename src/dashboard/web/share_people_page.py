"""Settings, Sharing between people (decision 0312): offers waiting for your yes, what you share and with whom, what others share with you, each with a Stop button, offering one record, everything about a subject or a whole list, and handing a child's care over; works only while sign-in is on and you are signed in."""
from __future__ import annotations

from flask import Blueprint, current_app, g, redirect, render_template, request, url_for

from dashboard.core import dates, ownership, share_people, users
from dashboard.core.schema import target_table
from dashboard.core import users_sign_in as sign_in
from dashboard.web import display

share_people_pages = Blueprint("share_people_pages", __name__)
PAGE = "/settings/between-people"
SIGN_IN_FIRST = ("Sharing between people works while sign-in is on and you are signed in, so it knows who says yes. "
                 "Nothing was changed.")
DONE = {"offered": "Offered. Nothing is shared until they say yes.",
        "offered_owners": "Offered. It waits for every owner's yes first, then theirs. Nothing is shared until then.",
        "yes": "Saved: you said yes.", "no": "Saved: you said no. Nothing is shared.",
        "stopped": "Stopped. It is not shared any more.",
        "carer": "Offered. They become the carer only when they say yes."}
HOW = {"see": "Let them see it", "hand": "Hand it over"}
HISTORY_WORDS = {"share_offered": "made an offer", "share_yes": "said yes", "share_no": "said no",
                 "share_stopped": "stopped it", "share_handed": "took it over"}


def _conn():
    return current_app.config["CONNECT"]()


def _registry():
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _me() -> dict | None:
    return g.get("signed_in")


def _on() -> bool:
    return sign_in.is_on(current_app.config["DATA_DIR"])


def _titles(registry) -> dict[str, str]:
    return {name: display.table_title(info) for name, info in registry.items()}


def _names(conn) -> dict[str, str]:
    return {u["uid"]: u["name"] for u in users.listing(conn)}


def _counts_words(counts: dict[str, int], titles: dict[str, str]) -> str:
    """"1 record in Important details" or "2 records in Important details and 1 in Visits"."""
    parts = []
    for i, (name, n) in enumerate(sorted(counts.items(), key=lambda kv: titles.get(kv[0], kv[0]))):
        noun = ("record" if n == 1 else "records") if i == 0 else ""
        parts.append(f"{n} {noun} in {titles.get(name, name)}".replace("  ", " "))
    if not parts:
        return "no records now"
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def what_words(conn, registry, share: dict, style: str) -> str:
    """What an offer holds, in plain words, never a record's own words: how many records in which lists, and the
    person or pet it is about when that is a household-wide record."""
    titles = _titles(registry)
    counts = _counts_words(share_people.counts(conn, share["id"]), titles)
    about = share_people.about_person(conn, registry, share)
    if share["scope"] == "subject":
        lead = (f"everything about {about}" if about
                else f"everything linked to one record in {titles.get(share['table_name'], 'a list')}")
        return f"{lead}: {counts}"
    if share["scope"] == "list":
        since = dates.show(share["offered_at"][:10], style)
        return f"{counts} (the whole list as it was on {since})"
    return counts + (f" about {about}" if about else "")


def _child_name(conn, gid: str) -> str:
    found = next((c["name"] for c in ownership.children(conn) if c["global_id"] == gid), None)
    return found or "a child"


def sentence(conn, registry, share: dict, uid: str, names: dict, style: str) -> str:
    """One offer or share as one sentence, from this person's side."""
    giver = "You" if share["giver"] == uid else names.get(share["giver"], users.UNKNOWN_USER)
    receiver = "you" if share["receiver"] == uid else names.get(share["receiver"], users.UNKNOWN_USER)
    if share["kind"] == "carer":
        child = _child_name(conn, share["subject_gid"])
        whom = "you" if receiver == "you" else receiver
        if share["state"] in share_people.WAITING:
            return f"{giver} offers to make {whom} {child}'s carer." if giver != "You" else \
                f"You offered to make {whom} {child}'s carer."
        return f"{whom[:1].upper() + whom[1:]} became {child}'s carer."
    what = what_words(conn, registry, share, style)
    if share["state"] in share_people.WAITING:
        verb = "let {r} see" if share["kind"] == "see" else "hand over to {r}"
        if giver == "You":
            return f"You offered to {verb.format(r=receiver)} {what}."
        return f"{giver} offers to {verb.format(r=receiver)} {what}."
    if share["state"] == "active":
        if receiver == "you":
            return f"{giver} lets you see {what}."
        return f"{receiver} can see {what}."
    return f"{giver} offered {receiver} {what}."


def _history(conn, found: dict, uid: str, style: str) -> list[dict]:
    several = users.more_than_one(conn)
    return [{"at": dates.show(h["at"][:10], style), "who": display.actor_text(h["actor"], conn, several),
             "what": HISTORY_WORDS.get(h["action"], "changed it"), "number": h["record_id"]} for h in found["history"]]


def _page(problem: str | None = None, status: int = 200):
    conn, me = _conn(), _me()
    if not _on() or me is None:
        return render_template("share_people.html", ready=False, problem=problem), status
    registry, style, names = _registry(), dates.household_style(conn), _names(conn)
    found = share_people.for_person(conn, me["uid"])

    def rows(entries):
        out = []
        for s in entries:
            waits = [names.get(u, users.UNKNOWN_USER) for u in s["waits_for"]]
            if s["state"] == "receiver" and s["receiver"] != me["uid"]:
                waits = [names.get(s["receiver"], users.UNKNOWN_USER)]
            out.append({"id": s["id"], "text": sentence(conn, registry, s, me["uid"], names, style),
                        "since": dates.show((s["answered_at"] or s["offered_at"])[:10], style),
                        "waits": waits, "kind": s["kind"],
                        "open": f"/t/{s['table_name']}/{s['record_id']}" if s["scope"] in ("record", "subject")
                        and s["table_name"] in ownership.owned_names(registry) else None})
        return out
    cared = [c for c in ownership.children(conn) if c["carer_uid"] == me["uid"]] if users.PEOPLE in registry else []
    others = [u for u in users.listing(conn) if not u["disabled_at"] and u["uid"] != me["uid"]]
    lists = [{"name": n, "title": display.table_title(registry[n])} for n in sorted(ownership.owned_names(registry))
             if n in registry]
    lists.sort(key=lambda x: x["title"])
    return render_template("share_people.html", ready=True, problem=problem, done=DONE.get(request.args.get("done", "")),
                           waiting=rows(found["waiting"]), sharing=rows(found["sharing"]),
                           offered=rows(found["offered"]), with_me=rows(found["with_me"]),
                           history=_history(conn, found, me["uid"], style), cared=cared, others=others,
                           lists=lists), status


def _ready_or_refuse(changing_more: bool = True):
    """Sign-in must be on and someone signed in to offer or say yes; stopping needs only someone signed in."""
    if _me() is None or (changing_more and not _on()):
        return _page(SIGN_IN_FIRST, 403)
    return None


@share_people_pages.get(PAGE)
def between_people():
    return _page()


def _offer_choice() -> tuple[str, str, int | None]:
    scope = request.values.get("scope", "")[:16]
    name = request.values.get("table", "")[:80]
    number = request.values.get("id", "")[:18]
    return scope, name, int(number) if number.isdecimal() else None


@share_people_pages.get(f"{PAGE}/offer")
def offer_form():
    """The offer's own page: what it holds, to whom and how, before anything is offered."""
    refused = _ready_or_refuse()
    if refused is not None:
        return refused
    conn, registry, me = _conn(), _registry(), _me()
    scope, name, number = _offer_choice()
    try:
        items = share_people.items_for(conn, registry, me["uid"], scope, name, number if scope != "list" else None)
    except share_people.ShareError as error:
        return _page(str(error), error.status)
    titles = _titles(registry)
    counts: dict[str, int] = {}
    for table, _ in items:
        counts[table] = counts.get(table, 0) + 1
    fake = {"id": 0, "scope": scope, "table_name": name, "record_id": number, "offered_at": share_people._now()}
    about = share_people.about_person(conn, registry, fake)
    if scope == "subject":
        what = (f"Everything about {about}" if about else f"This record in {titles.get(name, name)} and everything "
                f"linked to it") + f": {_counts_words(counts, titles)}"
    elif scope == "list":
        what = f"Your whole list {titles.get(name, name)}: {_counts_words(counts, titles)}"
    else:
        what = f"This record in {titles.get(name, name)}" + (f", about {about}" if about else "")
    others = [u for u in users.listing(conn) if not u["disabled_at"] and u["uid"] != me["uid"]]
    return render_template("share_offer.html", what=what, scope=scope, table=name, number=number,
                           empty=not items, others=others, how=HOW)


@share_people_pages.post(f"{PAGE}/offer")
def offer():
    refused = _ready_or_refuse()
    if refused is not None:
        return refused
    conn, registry, me = _conn(), _registry(), _me()
    scope, name, number = _offer_choice()
    try:
        share = share_people.offer(conn, registry, me["uid"], request.form.get("receiver", "")[:40],
                                   request.form.get("kind", "")[:8], scope, name, number)
    except share_people.ShareError as error:
        return _page(str(error), error.status)
    state = conn.execute(f"SELECT state FROM {share_people.SHARES} WHERE id = ?", (share,)).fetchone()[0]
    return redirect(url_for("share_people_pages.between_people",
                            done="offered_owners" if state == "owners" else "offered"))


@share_people_pages.post(f"{PAGE}/carer")
def offer_carer():
    refused = _ready_or_refuse()
    if refused is not None:
        return refused
    try:
        share_people.offer_carer(_conn(), _me()["uid"], request.form.get("child", "")[:64],
                                 request.form.get("receiver", "")[:40])
    except share_people.ShareError as error:
        return _page(str(error), error.status)
    return redirect(url_for("share_people_pages.between_people", done="carer"))


@share_people_pages.post(f"{PAGE}/<int:share>/<word>")
def answer(share: int, word: str):
    """Yes, No, or Stop (Stop seeing for the receiver)."""
    if word not in ("yes", "no", "stop"):
        return _page(share_people.NO_SUCH_OFFER, 404)
    refused = _ready_or_refuse(changing_more=word == "yes")
    if refused is not None:
        return refused
    try:
        if word == "stop":
            share_people.stop(_conn(), share, _me()["uid"])
        else:
            share_people.answer(_conn(), _registry(), share, _me()["uid"], word == "yes")
    except share_people.ShareError as error:
        return _page(str(error), error.status)
    return redirect(url_for("share_people_pages.between_people", done="stopped" if word == "stop" else word))


def record_box(conn, registry, info, record) -> dict | None:
    """What a record's page says about sharing between people (decision 0312): None unless this page hides records
    (sign-in on and someone signed in). Asks one question on a record of an owned list, none on any other page."""
    me = _me()
    if me is None or not ownership.hiding(conn):
        return None
    owned = ownership.owned_names(registry)
    base = f"{PAGE}/offer?table={info.name}&id={record['id']}"
    followed = any(target_table(o.module.name, c) == info.name for o in registry.values() if o.name in owned
                   for c in o.table.columns.values() if c.type == "link" and c.to)
    if info.name in owned:
        if not ownership.can_change(conn, info.name, record["id"]):
            giver = share_people.shared_by(conn, info.name, record["id"], me["uid"])
            name = _names(conn).get(giver, users.UNKNOWN_USER) if giver else users.UNKNOWN_USER
            return {"note": f"Shared with you by {name} to see only. You cannot change it.", "links": []}
        links = [{"href": f"{base}&scope=record", "words": "Share or hand over"}]
        if followed:
            links.append({"href": f"{base}&scope=subject", "words": "Share or hand over with everything linked to it"})
        return {"note": None, "links": links}
    if followed:
        return {"note": None, "links": [{"href": f"{base}&scope=subject",
                                         "words": "Share or hand over your records about this one"}]}
    return None
