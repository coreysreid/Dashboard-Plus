"""Settings, Sync (decision 0381): turn it on or off, connect a household's computers with a one-use code, Sync now and when it last worked; what needs a choice on Review; and the few addresses a joined computer asks at, through the encrypted door only."""
from __future__ import annotations

import logging
import sqlite3

from flask import Blueprint, Response, abort, current_app, g, redirect, render_template, request, url_for

from dashboard.core import dates, db, records, sensitive, sync, sync_consent, sync_exchange as exchange, sync_link as links
from dashboard.core import sync_merge as merging, sync_sharing as sharing, tls, tls_devices as devices, users
from dashboard.core import users_password as passwords, users_sign_in as sign_in
from dashboard.errors import PlainError
from dashboard.web import display, tls_pages, users_sign_in_page as signing

log = logging.getLogger("dashboard.sync")
sync_pages = Blueprint("sync_pages", __name__)
ASK, JOIN = "/sync/", "/connect/computer"  # what a joined computer asks, and where a computer joins with a code
DONE = {"on": "Sync is on. Nothing is sent until you connect a computer below.",
        "off": "Sync is off. Nothing is sent or brought in. Your computers stay in the list, and each keeps the records it has.",
        "joined": "Connected. Press Sync now for the first sync. A backup is made just before it.",
        "synced": "Synced.", "removed": "Taken off the list. Each computer keeps the records it has, and they no longer sync.",
        "gone": "Nothing was changed: that computer was not in the list any more.", "moved": "Address saved. Press Sync now.",
        "yes": "Saved. It holds from the next sync.", "code-off": "The code was stopped.",
        "mine": "Saved. Your own lists go with the next sync, once that computer has them as only yours too."}
WORDS = {"sync_on": "turned Sync on", "sync_off": "turned Sync off", "sync_joined": "connected {name}",
         "sync_taken_off": "took {name} off the list", "sync_moved": "changed the address of {name}",
         "sync_code_stopped": f"stopped a code after {devices.CODE_TRIES} wrong tries"}
STAYS = {merging.KEPT: "Kept on this computer",
         merging.MONEY: "Money does not sync yet", merging.GROUP: "Belongs to a group, and groups do not sync yet",
         merging.NEEDED: "A detail every record needs stays on this computer, so the list does too",
         merging.WITH: "It goes only together with another list, and that one stays"}
ASKED = "Not answered yet: share it or keep it here?"
REASONS = {"rule_main": "The main computer could not save what the other one has for this record, because it does not fit the "
                        "rules there, such as two places joined twice.",
           "rule_joined": "The joined computer could not save what the main one has for this record, because it does not fit the "
                          "rules there, such as two places joined twice."}
OWNERS = "Only an owner, with their own password, can do that. Nothing was changed."
NOT_ANSWERED = ("Some lists have no answer yet to “Share them or keep them here?”. Answer each one first in What your other "
                "computers get. Nothing was changed.")


def _conn():
    return current_app.config["CONNECT"]()


def _data():
    return current_app.config["DATA_DIR"]


def _joining() -> links.Joining:
    return current_app.config["JOINING"]


def _whole() -> dict:
    """Every list switched on here, whoever it belongs to: only for working out what crosses, never shown."""
    return exchange.registry_of(_conn(), current_app.config["LOADED"])


def _owner() -> dict:
    """The signed-in owner, whose own password was typed, or a refusal."""
    me = signing.me()
    if me is None or me["uid"] not in [p["uid"] for p in passwords.approvers(_conn())]:
        raise links.LinkError(OWNERS)
    passwords.check(_conn(), me["uid"], request.form.get("password", "")[:passwords.MOST + 50])
    return me


# ----- Settings, Sync ---------------------------------------------------------------------------------------------------

def _went(line: dict) -> str:
    if line["action"] != "sync_done":
        return WORDS.get(line["action"], "made a change").format(name=line.get("name", ""))
    if g.get("lists_hidden"):  # the numbers cover every list, so they would tell of changes in another person's (0387)
        return f"synced with {line['name']}"
    counts = [f"{line['got']} {'change' if line['got'] == 1 else 'changes'} came in", f"{line['sent']} went out"]
    if line["waiting"]:
        counts.append(f"{line['waiting']} {'needs' if line['waiting'] == 1 else 'need'} a choice")
    return f"synced with {line['name']}: " + ", ".join(counts)


def _computer(conn, computer: dict, whole: dict, me: dict | None) -> dict:
    """One connected computer as the page shows it: how it is going in words, and a light only when it needs somebody."""
    peer = conn.execute("SELECT * FROM core__sync_peers WHERE link_id = ?", (computer["id"],)).fetchone()
    person = users.get(conn, computer["person"])
    problem = peer["problem"] if peer else ""
    open_ones = [c for c in merging.waiting(conn, _registry()) if c["link_id"] == computer["id"]]
    consent = sync_consent.latest(conn, computer["id"])
    lists = merging.lists_for(conn, whole, computer["person"] if computer["own"] else None)
    more = [] if consent is None else sync_consent.needs_fresh_yes(conn, lists, consent)["more"]
    seen = _registry()
    mine = bool(me and person and me["uid"] == person["uid"])
    light = "issue" if exchange.needs_person(problem) or consent is None else "warning" if problem or open_ones else None
    if consent is None:
        words = exchange.words("yes_here", computer["name"])
    elif problem:
        words = exchange.words(problem, computer["name"])
    elif not (peer and peer["synced_at"]):
        words = "Not synced yet."
    else:
        words = "The last sync finished. Both computers got each other's changes up to then" + \
            (", except what needs a choice." if open_ones else ".")
    return {"id": computer["id"], "name": computer["name"], "main": computer["role"] == links.JOINED, "light": light, "words": words,
            "person": person["name"] if person else "Somebody no longer here", "waiting": len(open_ones),
            "address": f"{computer['address']}:{computer['port']}" if computer["address"] else "",
            "synced": _when(conn, peer["synced_at"]) if peer and peer["synced_at"] else None,
            "again": consent is None or bool(more),
            "more": [display.table_title(m["info"]) for m in more if m["table"] in seen],
            "include": mine and not computer["own"] and len(merging.lists_for(conn, whole, computer["person"])) > len(lists)}


def _when(conn, at: str) -> str:
    from dashboard.core import daily
    local = daily.local(at, daily.household_zone(conn))
    return f"{dates.show(local.date().isoformat(), dates.household_style(conn))} at {local:%H:%M}"


def _registry() -> dict:
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _crossing(conn, person: str | None) -> dict:
    """What would cross now, and what stays, for this person's own eyes."""
    shown = _registry()
    goes, stays = merging.offers(conn, shown, person, None)
    marked, asked = sensitive.marks(conn), sharing.unanswered(conn, shown)
    return {"goes": [{"title": display.table_title(o.info), "yours": o.who == merging.YOURS,
                      "private": [display.column_label(o.info, o.info.table.columns[f]) for f in o.fields
                                  if o.info.table.columns[f].sensitive or (o.info.name, f) in marked]} for o in goes.values()],
            "stays": [{"title": display.table_title(shown[n]), "why": ASKED if n in asked else STAYS[why]} for n, why in stays.items()]}


def _page(problem: str | None = None, status: int = 200, code: str | None = None):
    conn, data, me = _conn(), _data(), signing.me()
    state, whole = links.read(data), _whole()
    door = current_app.config["DOOR"]
    computers = [_computer(conn, c, whole, me) for c in state["computers"]]
    several = users.more_than_one(conn)
    unanswered = sharing.unanswered(conn, _registry())
    chosen = conn.execute(f"SELECT 1 FROM {merging.CHOICES} WHERE keep = 1 LIMIT 1").fetchone()
    return render_template(
        "setup_sync.html", on=state["on"], paused=state["on"] and not sign_in.is_on(data), blocked=not sign_in.is_on(data),
        needs_sign_in=links.SIGN_IN, computers=computers, main=next((c for c in computers if c["main"]), None),
        crossing=_crossing(conn, me["uid"] if me else None), unanswered=len(unanswered), chosen=bool(chosen),
        door_open=bool(door and door.open), addresses=[f"{a}:{door.port}" for a in door.open] if door else [],
        code=code, waiting=_joining().waiting(), minutes=devices.CODE_MINUTES, people=[u for u in users.listing(conn) if not u["disabled_at"]],
        me=me, owner=bool(me and me["uid"] in [p["uid"] for p in passwords.approvers(conn)]), problem=problem,
        done=DONE.get(request.args.get("done", "")), typed=request.form if problem else {},
        history=[{"at": _when(conn, h["at"]), "who": "" if h["action"] == "sync_done" else display.actor_text(h["actor"], conn, several),
                  "what": _went(h)} for h in links.history(conn)]), status


def _done(word: str):
    return redirect(url_for("sync_pages.page", done=word))


@sync_pages.get("/settings/sync")
def page():
    return _page()


def _refused(error) -> tuple:
    return _page(str(error), 422)


@sync_pages.post("/settings/sync/on")
def turn_on():
    try:
        if not sign_in.is_on(_data()):
            raise links.LinkError(links.SIGN_IN)
        _owner()
        links.turn_on(_conn(), _data())
    except PlainError as error:
        return _refused(error)
    return _done("on")


@sync_pages.post("/settings/sync/off")
def turn_off():
    """Stopping asks nobody."""
    links.turn_off(_conn(), _data())
    _joining().cancel()
    return _done("off")


def _answers_ready(conn, lists: dict) -> dict:
    """The sharing choices for these lists, once each is answered and nothing is wrong with the records."""
    if sharing.unanswered(conn, lists):
        raise links.LinkError(NOT_ANSWERED)
    problems = sync.check(conn, lists, every_list=False)
    if problems:
        log.warning("Computers cannot be connected yet: %s", " ".join(problems))
        raise links.LinkError("Some records have a link that leads nowhere, so nothing can be sent yet. Save a report "
                              "from Settings and ask whoever helps you. Nothing was changed.")
    return exchange.rules_now(conn, lists)


def _agree() -> None:
    if not request.form.get("agree"):
        raise links.LinkError("Tick that you have looked at what crosses first. Nothing was changed.")


@sync_pages.post("/settings/sync/code")
def make_code():
    """On the main computer: a code for one other computer, and the yes to what it gets."""
    conn, data, door = _conn(), _data(), current_app.config["DOOR"]
    try:
        links.check_can_be_main(data)
        found = tls.home(data)
        if not (door and door.open) or found is None:
            raise links.LinkError("Turn on Other devices at home first, so that the other computer can reach this one. "
                                  "Nothing was changed.")
        name = links.check_name(request.form.get("name", "")[:200])
        person = users.get(conn, request.form.get("person", "")[:64])
        if person is None or person["disabled_at"]:
            raise links.LinkError("Choose whose computer it is. Nothing was changed.")
        _agree()
        me = _owner()
        own = person["uid"] == me["uid"]  # nobody else can say yes to lists that are only one person's
        lists = merging.lists_for(conn, _whole(), person["uid"] if own else None)
        yes = {"person": person["uid"], "own": own, "by": me["name"], "rules": _answers_ready(conn, lists)}
    except PlainError as error:
        return _refused(error)
    return _page(code=_joining().make_for(name, found["der"], yes), status=201)


@sync_pages.post("/settings/sync/code/stop")
def stop_code():
    _joining().cancel()
    return _done("code-off")


@sync_pages.post("/settings/sync/join")
def join():
    """On the other computer: join the main one with its address and code."""
    conn = _conn()
    try:
        _agree()
        me = _owner()
        lists = merging.lists_for(conn, _whole(), me["uid"])
        exchange.join(conn, current_app.config["LOADED"], _data(), request.form.get("address", ""), request.form.get("code", ""),
                      me, _answers_ready(conn, lists))
    except PlainError as error:
        return _refused(error)
    return _done("joined")


@sync_pages.post("/settings/sync/now")
def sync_now():
    current_app.config["RELEASE"]()  # this page's own connection must not wait for the sync's, or the other way round
    try:
        exchange.run(current_app.config["LOADED"], _data(), current_app.config["EXTRA_BACKUP_DIR"])
    except exchange.SyncStopped as stop:
        if stop.why == "busy":
            return _page(exchange.words("busy", ""), 409)
        return _page(status=409)  # the page reads why from the computer's own line
    return _done("synced")


@sync_pages.post("/settings/sync/address")
def address():
    try:
        _owner()
        links.move(_conn(), _data(), *links.split_address(request.form.get("address", "")))
    except PlainError as error:
        return _refused(error)
    return _done("moved")


@sync_pages.post("/settings/sync/<link_id>/yes")
def yes_again(link_id: str):
    """A fresh yes: more is shared now than was agreed, or the yes was lost with an old backup; or the computer's own
    person says yes to the lists that are only theirs."""
    conn, data = _conn(), _data()
    computer = next((c for c in links.read(data)["computers"] if c["id"] == link_id), None)
    if computer is None:
        return _done("gone")
    include = request.form.get("include") == "mine"
    try:
        me = signing.me()
        if include:
            if me is None or me["uid"] != computer["person"]:
                raise links.LinkError(OWNERS)
            passwords.check(conn, me["uid"], request.form.get("password", "")[:passwords.MOST + 50])
        else:
            me = _owner()
        lists = merging.lists_for(conn, _whole(), computer["person"] if include or computer["own"] else None)
        if computer["own"] and me["uid"] != computer["person"]:
            raise links.LinkError("This also covers lists that are only one person's, so only they can say yes. Nothing was changed.")
        _answers_ready(conn, lists)
        sync_consent.record(conn, lists, computer["name"], me["name"], pairing_id=link_id, joining=True, every_list=False)
        if include:
            links.include_own(data, link_id)
        conn.execute("UPDATE core__sync_peers SET problem = '' WHERE link_id = ? AND problem LIKE 'yes%'", (link_id,))
    except PlainError as error:
        return _refused(error)
    return _done("mine" if include else "yes")


@sync_pages.post("/settings/sync/<link_id>/off")
def take_off(link_id: str):
    return _done("removed" if links.take_off(_conn(), _data(), link_id) else "gone")


# ----- what needs a choice, on Review --------------------------------------------------------------------------------------

def choices(shown: int | None = None) -> list[dict]:
    """What needs a choice, for the Review page. A sensitive detail waits behind Show, as everywhere."""
    conn, registry = _conn(), _registry()
    found = merging.waiting(conn, registry)
    if not found:
        return []
    store, marked = records.Records(conn, registry), sensitive.marks(conn)
    formatter, rows = display.Formatter(store), []
    for c in found:
        info = registry[c["list_name"]]
        record = store.get(info.name, c["record_id"], include_deleted=True) if c["record_id"] else None
        row = {"id": c["id"], "kind": c["kind"], "computer": c["computer"], "list": display.table_title(info),
               "title": display.display_name(info, record, store) if record else "A record",
               "href": f"/t/{info.name}/{c['record_id']}" if record else None, "used": c["reason"] == "used",
               "reason": REASONS.get(c["reason"], ""), "theirs_deleted": bool(c["theirs"]) and c["kind"] == "deleted"}
        if c["kind"] == "detail":
            column = info.table.columns.get(c["detail"])
            if column is None or record is None:
                continue
            row["detail"] = display.column_label(info, column)
            row["hidden"] = shown != c["id"] and bool(column.sensitive or info.table.private or info.table.health
                                                      or (info.name, column.name) in marked)
            if not row["hidden"]:
                row["mine"] = formatter.text(info, column, record.get(column.name)) or "Empty"
                try:
                    theirs = merging.typed(conn, registry, info, column, c["theirs"])
                    theirs = c["theirs"] if column.type == "money" else theirs
                    row["theirs"] = formatter.text(info, column, theirs) or "Empty"
                except PlainError:
                    row["theirs"] = "A record that is not on this computer"
        rows.append(row)
    return rows


@sync_pages.post("/review/computers/<int:choice_id>/show")
def show(choice_id: int):
    g.sync_shown = choice_id
    from dashboard.web.review import review
    return review()


@sync_pages.post("/review/computers/<int:choice_id>/<any(mine, theirs):which>")
def choose(choice_id: int, which: str):
    conn, registry = _conn(), _registry()
    choice = next((c for c in merging.waiting(conn, registry) if c["id"] == choice_id), None)
    if choice is None:
        return redirect(url_for("review.review", done="stale"))
    computer = next((c for c in links.read(_data())["computers"] if c["id"] == choice["link_id"]), None)
    try:
        merging.choose(records.Records(conn, registry), choice, which == "theirs", computer is None or computer["role"] == links.MAIN)
    except PlainError as error:
        g.sync_problem = str(error)
        from dashboard.web.review import review
        return review(), 422
    return redirect(url_for("review.review", done="computers"))


# ----- what a joined computer asks, through the encrypted door -------------------------------------------------------------

def _reply(found: dict | bytes, status: int = 200) -> Response:
    return Response(found if isinstance(found, bytes) else exchange.pack(found), status, mimetype="application/octet-stream")


@sync_pages.before_request
def the_right_way_in():
    """The asking addresses only through the door, and Settings never through it (web/tls_pages.py sees to that)."""
    if request.path.startswith((ASK, JOIN)) and not tls_pages.other_device():
        abort(404)
    return None


@sync_pages.post(JOIN)
def join_here():
    """The code typed on the other computer. Its certificate part was checked there; this is the secret part."""
    conn, data, joining = _conn(), _data(), _joining()
    try:
        sent = exchange.unpack(request.get_data())
        links.check_can_be_main(data)
    except ValueError:
        return _reply({"problem": "odd"}, 400)
    except links.LinkError:
        return _reply({"problem": "paused"}, 403)
    name, stopped = joining.use(sent.get("code"))
    if name is None:
        if stopped:
            links.note(conn, "sync_code_stopped", "system")
        return _reply({"problem": "unknown"}, 403)
    yes, key = joining.yes, links.new_key()
    try:
        lists = merging.lists_for(conn, _whole(), yes["person"] if yes["own"] else None)
        kept = sync_consent.record(conn, lists, name, yes["by"], shown=yes["rules"], every_list=False)
        links.add(conn, data, kept["pairing_id"], name, links.MAIN, yes["person"], yes["own"], key, actor="system")
    except PlainError:
        return _reply({"problem": "again"}, 409)
    return _reply({"id": kept["pairing_id"], "key": key, "name": (tls.local_name() or "Main computer")[:users.NAME_MAX]})


@sync_pages.post(ASK + "<any(start, exchange, confirm):step>")
def answer(step: str):
    key = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if not links.is_on(_data()):
        return _reply({"problem": "paused"}, 403)
    computer = links.known(_data(), key)
    if computer is None:
        return _reply({"problem": "unknown"}, 403)
    try:
        return _reply(exchange.answer(_conn(), current_app.config["LOADED"], _data(), computer, step,
                                      exchange.unpack(request.get_data())))
    except exchange.SyncStopped as stop:
        return _reply({"problem": stop.why}, 409)
    except db.LockedError:
        return _reply({"problem": "locked"}, 409)
    except (sqlite3.Error, OSError, PlainError) as error:  # such as a full drive: nothing of this step was kept
        log.warning("A joined computer could not be answered (%s)", type(error).__name__)
        return _reply({"problem": "saving_there"}, 503)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        log.warning("A joined computer sent something odd (%s)", type(error).__name__)
        return _reply({"problem": "odd"}, 400)
