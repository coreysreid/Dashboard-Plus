"""Settings, Connections: give an assistant a key, choose what it may do, give it a new key, and turn its access off."""
from __future__ import annotations

import json
import secrets
import sys
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from flask import Blueprint, abort, current_app, g, redirect, render_template, request, url_for

import dashboard
from dashboard.connector.config import ADDRESS_FILE_VARIABLE, KEY_VARIABLE, URL_VARIABLE
from dashboard.core import connections_approval, connections_cleared, connections_crossed, dates, helper_address, helpers, proposals, settings, users, users_owners
from dashboard.errors import PlainError
from dashboard.web import display, helper_guide, users_approval_page

helper_settings = Blueprint("helper_settings", __name__)
ACCESS_WORDS = {"read": "May look", "suggest": "May look and suggest new records"}
KEY_PLACEHOLDER = "YOUR-KEY-HERE"  # the real key is never put into this block (decision 0083)
ALREADY_MADE = ("A key was already made from this form. It cannot be shown again. "
                "Return to Connections if you want to make another.")
OUT_OF_DATE = "This form is out of date, so no key was made. Please fill it in again."
NO_LONGER_HERE = "A list this copy of Dashboard Plus no longer has"
FORMS_KEPT = 50  # open Add a helper forms remembered at once; older ones must be filled in again
NEW_KEY_FORMS_KEPT = 200  # open Make a new key buttons remembered at once (one per helper card shown)
ALREADY_CHANGED = ("A new key was already made from this button. It cannot be shown again. "
                   "Return to Connections to make another new key if you did not copy it.")
NEW_KEY_OUT_OF_DATE = "This page is out of date, so no key was changed. Open Connections and try again."
NOT_FINISHED = "Key change did not finish. Make a new key to reconnect."
CONNECTED_WITHIN = timedelta(minutes=10)  # "Connected from this computer" only after a key was used this recently
NO_ADDRESS_FILE = ("Dashboard Plus could not write its address file in this folder, so an assistant set up with "
                   "these settings cannot find it right now. Check the data folder, or use the current address "
                   "under Settings for your assistant's app.")
NOT_YOURS = "This connection belongs to {name}, so only they can change it. You can turn its access off. Nothing was changed."
_forms_lock = threading.Lock()


def _forms() -> dict:
    """One-use tokens for Add a helper forms: a form makes at most one key, even if it is sent twice (0087)."""
    return current_app.config.setdefault("HELPER_FORMS", {"open": [], "used": []})


def _new_form_token() -> str:
    token = secrets.token_urlsafe(16)
    with _forms_lock:
        forms = _forms()
        forms["open"] = (forms["open"] + [token])[-FORMS_KEPT:]
    return token


def _spend_form_token(token: str) -> str | None:
    """None if this form may make a key now (and it is spent); otherwise the plain reason it may not."""
    with _forms_lock:
        forms = _forms()
        if token and token in forms["open"]:
            forms["open"].remove(token)
            forms["used"] = (forms["used"] + [token])[-FORMS_KEPT:]
            return None
        return ALREADY_MADE if token and token in forms["used"] else OUT_OF_DATE


def _give_back_form_token(token: str) -> None:
    """A refused key (a problem with the name or parts) leaves the form usable once it is corrected."""
    with _forms_lock:
        forms = _forms()
        if token in forms["used"]:
            forms["used"].remove(token)
        forms["open"] = (forms["open"] + [token])[-FORMS_KEPT:]


def _new_key_forms() -> dict:
    """One-use tokens for Make a new key buttons, each bound to one helper (decision 0093, like 0087)."""
    return current_app.config.setdefault("HELPER_NEW_KEY_FORMS", {"open": {}, "used": {}})


def _new_key_token(helper_id: int) -> str:
    token = secrets.token_urlsafe(16)
    with _forms_lock:
        forms = _new_key_forms()
        forms["open"][token] = helper_id
        while len(forms["open"]) > NEW_KEY_FORMS_KEPT:
            forms["open"].pop(next(iter(forms["open"])))
    return token


def _spend_new_key_token(token: str, helper_id: int) -> str | None:
    """None if this button may make a new key for this helper now (and it is spent); otherwise the reason."""
    with _forms_lock:
        forms = _new_key_forms()
        if token and forms["open"].get(token) == helper_id:
            del forms["open"][token]
            forms["used"][token] = helper_id
            while len(forms["used"]) > NEW_KEY_FORMS_KEPT:
                forms["used"].pop(next(iter(forms["used"])))
            return None
        return ALREADY_CHANGED if token and forms["used"].get(token) == helper_id else NEW_KEY_OUT_OF_DATE


ALLOW_FORMS_KEPT = 200  # open "Allow 200 more today" buttons remembered at once
ALLOW_USED = ("That button was already pressed, so nothing more was allowed this time. If the connection needs still "
              "more, press Allow 200 more today again.")
ALLOW_OUT_OF_DATE = "This page was out of date, so nothing more was allowed. Press Allow 200 more today again."


def _allow_forms() -> dict:
    """One-use tokens for "Allow 200 more today" buttons, each bound to one helper (decision 0101, like 0093).

    A button pressed twice (a double click, a resent form) allows 200 more once. A helper can never press it:
    the API has no such route, and a page's form needs the browser's own cookie, page token and this token."""
    return current_app.config.setdefault("HELPER_ALLOW_FORMS", {"open": {}, "used": {}})


def allow_token(helper_id: int) -> str:
    token = secrets.token_urlsafe(16)
    with _forms_lock:
        forms = _allow_forms()
        forms["open"][token] = helper_id
        while len(forms["open"]) > ALLOW_FORMS_KEPT:
            forms["open"].pop(next(iter(forms["open"])))
    return token


def _spend_allow_token(token: str, helper_id: int) -> str | None:
    """None if this button may allow more for this helper now (and it is spent); otherwise the reason."""
    with _forms_lock:
        forms = _allow_forms()
        if token and forms["open"].get(token) == helper_id:
            del forms["open"][token]
            forms["used"][token] = helper_id
            while len(forms["used"]) > ALLOW_FORMS_KEPT:
                forms["used"].pop(next(iter(forms["used"])))
            return None
        return ALLOW_USED if token and forms["used"].get(token) == helper_id else ALLOW_OUT_OF_DATE


def near_limits(conn) -> list[dict]:
    """Helpers that have used (or nearly used) today's suggestions, each with a fresh Allow 200 more button."""
    found = []
    for helper in helpers.all_helpers(conn):
        near = proposals.near_limit(conn, helper)
        if near:
            found.append(dict(near, id=helper.id, name=helper.name, allow_token=allow_token(helper.id)))
    return found


def _address() -> str:
    return f"http://127.0.0.1:{current_app.config['PORT']}/api/v1"


def _address_file() -> str | None:
    """The full path of this data folder's address file, for the settings to paste (decision 0092)."""
    data_dir = current_app.config["DATA_DIR"]
    return str(helper_address.path(data_dir).resolve()) if data_dir is not None else None


def _connection() -> dict:
    """What the Connect an AI assistant section shows: the preferred settings and the manual ones."""
    address, address_file = _address(), _address_file()
    return {"address": address, "address_file": address_file,
            "assistant": assistant_settings(address_file=address_file) if address_file
            else assistant_settings(address),
            "manual": assistant_settings(address),
            # set by the server at start: None means the file could not be written (absent in tests)
            "address_file_problem": NO_ADDRESS_FILE if address_file and current_app.config.get(
                "HELPER_ADDRESS_RUN", "") is None else None}


def assistant_settings(address: str | None = None, address_file: str | None = None) -> str:
    """The settings to paste into an AI assistant's app (MCP), with a placeholder where the key goes.

    Given the address file, the connector reads Dashboard's current address from it for every call, so a
    restart needs no new copy (decision 0092). Given only an address, that address is used as it is.
    The command is the Python running Dashboard now, so it is right for the portable folder too. When the
    program is run from its source folder, that folder is added so the connector can be found."""
    where = {ADDRESS_FILE_VARIABLE: address_file} if address_file else {URL_VARIABLE: address}
    env = {**where, KEY_VARIABLE: KEY_PLACEHOLDER}
    package_home = Path(dashboard.__file__).resolve().parent.parent
    portable = any(Path(sys.executable).parent.glob("python3*._pth"))
    if not portable and "site-packages" not in package_home.parts:
        env["PYTHONPATH"] = str(package_home)
    block = {"mcpServers": {"dashboard-plus": {"command": sys.executable, "args": ["-m", "dashboard.connector"],
                                               "env": env}}}
    return json.dumps(block, indent=2)


def _starting_message(helper: helpers.Helper) -> str:
    """The starting message to paste into the assistant's chat (decision 0102): no records and never the key."""
    conn = current_app.config["CONNECT"]()
    return helper_guide.guide_text(conn, users_owners.seen(conn, current_app.config["REGISTRY_FOR_REQUEST"](),
                                                           users_owners.Viewer(helper.owner)), helper)


def _when(text: str | None) -> str | None:
    when = dates.saved_at(text) if text else None  # the day here, not in UTC (decision 0399)
    return when.strftime("%d %b %Y").lstrip("0") if when else None


def _all_lists(helper: helpers.Helper | None = None) -> dict:
    """Every list of every module loaded, switched on or not: what a helper's list ticks are checked against. Only those
    the person here may see and, with `helper`, that it may be given at all (decision 0375): the household's own
    connection only the household's lists, a person's only what that person may see."""
    lists = current_app.config["LISTS_FOR_REQUEST"]()
    if helper is None:
        return lists
    return users_owners.seen(current_app.config["CONNECT"](), lists, users_owners.Viewer(helper.owner))


def _mine(helper: helpers.Helper) -> bool:
    """Whether the person here may give this connection something or a new key: the one it belongs to, or anyone for the
    household's own. Anybody may turn one off (decision 0375)."""
    return helper.owner is None or helper.owner == current_app.config["VIEWER"]().uid


def _whose(helper: helpers.Helper) -> str | None:
    """The name of the person a connection belongs to, or None for the household's own."""
    if helper.owner is None:
        return None
    return users.actor_name(current_app.config["CONNECT"](), users.ACTOR_PREFIX + helper.owner)


def _list_boxes(registry: dict, part: str) -> list[dict]:
    """The lists of one part that get their own tick (decision 0308): only for a part with two lists or more, since a
    part with one list gives that list by its own tick. Plain names; a health list says so."""
    names = helpers.part_lists(registry).get(part, [])
    if len(names) < 2:
        return []
    return [{"name": n, "title": display.table_title(registry[n]), "health": registry[n].table.health} for n in names]


def _shown_lists(registry: dict, parts) -> set[str]:
    """The lists a form showed a box for, in these parts."""
    return {box["name"] for part in parts for box in _list_boxes(registry, part)}


def _parts() -> list[dict]:
    """The modules a helper could be allowed to use: the ones switched on, each with its own list boxes (0308)."""
    conn = current_app.config["CONNECT"]()
    on = settings.enabled_modules(conn)
    registry = _all_lists()
    # A module whose every list is private (decision 0120), such as Medicine doses, has nothing a helper may use. A
    # health list (decision 0301) is a helper's only with its yes (decision 0305), so a part of health lists is offered.
    # A part with a money ledger (decision 0147) is read without amounts and never added to (decision 0158).
    # `hints`: the part has access hints, which a helper reads only with its own yes (decision 0305).
    # A part none of whose lists this person may see (decision 0375) is not offered.
    tables = {}
    for info in registry.values():
        tables.setdefault(info.module.name, []).append(info.table)
    return [{"name": m.name, "title": m.title, "money": any(t.ledger for t in tables[m.name]),
             "hints": any(helpers.access_hints(t) for t in tables[m.name]), "lists": _list_boxes(registry, m.name)}
            for m in current_app.config["LOADED"] if m.name in on and not all(t.private for t in tables.get(m.name, []))]


def _hint_parts() -> set[str]:
    """Every module loaded that has access hints (decision 0305), switched on or not."""
    return {i.module.name for i in _all_lists().values() if helpers.access_hints(i.table)}


def _consent_words(helper: helpers.Helper, hints_shown: bool) -> str:
    """What a helper's card says it may read beyond its parts (decision 0305), in the words the page uses."""
    health = f"given {_when(helper.health_yes_at)}" if helper.reads_health else "not given"
    words = f"Health lists: {health}"
    if hints_shown:
        hints = f"given {_when(helper.access_hints_yes_at)}" if helper.reads_access_hints else "not given"
        words += f" · Access hints: {hints}"
    return words


def _parts_words(helper: helpers.Helper, registry: dict, titles: dict) -> str:
    """A helper card's parts, each with how many of its lists were given when not all (decision 0308)."""
    given, lists, words = helpers.given_lists(registry, helper), helpers.part_lists(registry), []
    for part in helper.modules:
        title, every = titles.get(part, part), lists.get(part, [])
        have = [n for n in every if n in given]
        words.append(title if len(have) == len(every) else f"{title} ({len(have)} of {len(every)} lists)")
    return ", ".join(words)


def _card_lists(helper: helpers.Helper, registry: dict, on: set, titles: dict) -> list[dict]:
    """A turned-on helper's list boxes, part by part, for the parts switched on that have two lists or more."""
    given = helpers.given_lists(registry, helper)
    return [{"title": titles.get(part, part), "lists": [dict(box, given=box["name"] in given) for box in boxes]}
            for part in helper.modules if part in on for boxes in [_list_boxes(registry, part)] if boxes]


def _card_sensitive(helper: helpers.Helper, registry: dict, on: set) -> list[dict]:
    """The lists a helper was given that hold sensitive details, each with its own tick (decision 0368): ticked once an
    owner said yes. `new` are details that became sensitive after that yes, so they are not included."""
    given, found = helpers.given_lists(registry, helper), []
    for name in connections_approval.possible_lists(registry, helper):
        wanted = connections_approval.details(registry, helper.marked, name)
        if name not in given or not wanted or name.partition("__")[0] not in on:
            continue
        have = [d for d in wanted if (name, d) in helper.sensitive_yes]
        found.append({"name": name, "title": display.table_title(registry[name]), "given": bool(have),
                      "health": registry[name].table.health,
                      "details": [display.column_label(registry[name], registry[name].table.columns[d]) for d in wanted],
                      "new": [display.column_label(registry[name], registry[name].table.columns[d]) for d in wanted
                              if d not in have]})
    return found


def _sensitive_words(helper: helpers.Helper, registry: dict) -> str:
    """Which lists a helper reads sensitive details of, for its card."""
    names = sorted({n for n, _detail in helper.sensitive_yes if n in registry}
                   & helpers.given_lists(registry, helper))
    if not names:
        return "not given"
    return "given for " + ", ".join(display.table_title(registry[n]) for n in names)


def _recent(text: str | None) -> bool:
    try:
        return bool(text) and datetime.now(timezone.utc) - datetime.fromisoformat(text) < CONNECTED_WITHIN
    except (TypeError, ValueError):
        return False


def _today(conn, helper: helpers.Helper) -> dict | None:
    """What a helper that may suggest has used of today's limit, and an Allow 200 more button when it is near."""
    if not helper.active or not helper.may_suggest:
        return None
    used, limit = proposals.used_today(conn, helper), proposals.limit_today(conn, helper)
    near = limit - used < proposals.MAX_ENTRIES
    return {"used": used, "limit": limit, "near": near, "allow_token": allow_token(helper.id) if near else None}


# Each kind of line in a connection's history, in household words (decision 0368). A line of another kind, such as
# "Allow 200 more today", gives and takes nothing, so it is not shown.
ACCESS_LINES = {
    "helper_add": "made this connection", "helper_off": "turned its access off", "helper_rotate": "gave it a new key",
    "helper_health_yes": "let it use health lists", "helper_health_no": "took back health lists",
    "helper_hints_yes": "let it read access hints", "helper_hints_no": "took back access hints",
    "helper_narrowed": "kept its access as it was before a restore",
    connections_cleared.ACTION: "turned off some access given before passwords existed"}


def _list_names(names, registry: dict) -> str:
    """Lists in household words; one no longer here is not named, whatever history calls it."""
    return ", ".join(sorted({display.table_title(registry[n]) if n in registry else NO_LONGER_HERE for n in names}))


def _access_lines(conn, helper_id: int, registry: dict, style: str) -> list[dict]:
    """Who gave this connection what and when, newest first, by names of lists only (decision 0368). A list this person
    may not see is left out of a line, and a line about nothing else is left out whole (decision 0375)."""
    out = g.get("lists_hidden", set())
    several, found = users.more_than_one(conn), []
    lines, earlier = connections_approval.history(conn, helper_id), connections_cleared.line_for(conn, helper_id)
    if earlier is not None:  # one line for every connection it was about (decision 0372), put in its place by time
        lines = sorted([*lines, {**dict(earlier), "after": {}}], key=lambda line: line["at"], reverse=True)
    for line in lines:
        after = line["after"]
        given, back = ([n for n in after.get(side, []) if n.partition(".")[0] not in out]
                       for side in ("given", "taken_back"))
        words = [ACCESS_LINES[line["action"]]] if line["action"] in ACCESS_LINES else []
        if line["action"] == "helper_lists":
            words = ([f"gave it {_list_names(given, registry)}"] if given else []) + (
                [f"took back {_list_names(back, registry)}"] if back else [])
        elif line["action"] == connections_approval.ACTION:
            given, back = ({n.partition(".")[0] for n in side} for side in (given, back))
            words = ([f"let it read the sensitive details of {_list_names(given, registry)}"] if given else []) + (
                [f"took back the sensitive details of {_list_names(back, registry)}"] if back else [])
        if words:
            found.append({"at": dates.show(dates.saved_day(line["at"]), style), "who": display.actor_text(line["actor"], conn, several),
                          "what": " and ".join(words), "password": bool(after.get("password"))})
    return found


SPANS_SHOWN = 30  # days (then months) on one page of What crossed


def _crossed_words(conn, helper: helpers.Helper) -> str:
    """Today's line of What crossed on a helper's card (decision 0353)."""
    found = connections_crossed.on(conn, helper.id, date.today().isoformat())
    read, suggested = found[connections_crossed.READ], found[connections_crossed.SUGGESTED]
    if not read and not suggested:
        return "nothing read or suggested"
    return f"{read} record{'' if read == 1 else 's'} read, {suggested} suggested"


def _span_title(span: str, style: str) -> str:
    if span == connections_crossed.EARLIER:
        return "Before that"
    if len(span) == 7:  # a month, once its days are over a year old
        return f"{dates.MONTHS[int(span[5:]) - 1]} {span[:4]}"
    return dates.long(span, style)


@helper_settings.get("/settings/connections/<int:helper_id>/crossed")
def crossed(helper_id: int):
    """What crossed: how many records of each list this helper read or suggested, day by day (decision 0353)."""
    conn = current_app.config["CONNECT"]()
    helper = helpers.get(conn, helper_id)
    if helper is None or not _mine(helper):  # somebody else's is theirs to look at (decision 0375)
        abort(404)
    page = max(1, request.args.get("page", 1, type=int))
    spans, lists = connections_crossed.spans(conn, helper_id), _all_lists()
    style = dates.household_style(conn)
    shown = spans[(page - 1) * SPANS_SHOWN:page * SPANS_SHOWN]
    days = [{"title": _span_title(span, style), "lines": [
        dict(line, title=display.table_title(lists[line["list"]]) if line["list"] in lists else NO_LONGER_HERE,
             health=line["list"] in lists and lists[line["list"]].table.health)
        for line in connections_crossed.lines(conn, helper_id, span)]} for span in shown]
    return render_template("helper_crossed.html", helper=helper, days=days,
                           access=_access_lines(conn, helper_id, lists, style) if page == 1 else [], page=page, more=len(spans) > page * SPANS_SHOWN)


def _render(values: dict | None = None, error: str | None = None, status: int = 200,
            key_error: str | None = None):
    conn = current_app.config["CONNECT"]()
    parts = _parts()
    titles = {m.name: m.title for m in current_app.config["LOADED"]}
    hint_parts = _hint_parts()
    on = settings.enabled_modules(conn)
    rows = [{"whose": _whose(h), "mine": _mine(h), "id": h.id, "name": h.name, "access": ACCESS_WORDS[h.access], "active": h.active,
             "health": h.reads_health, "hints": h.reads_access_hints,
             "hints_shown": bool(set(h.modules) & hint_parts),
             "consent": _consent_words(h, bool(set(h.modules) & hint_parts)),
             "parts": _parts_words(h, every_list, titles), "made": _when(h.created_at),
             "lists": _card_lists(h, every_list, on, titles) if h.active else [],
             "sensitive": _card_sensitive(h, every_list, on) if h.active else [],
             "sensitive_words": _sensitive_words(h, every_list),
             "last_used": _when(h.last_used_at) or "not yet", "off_at": _when(h.revoked_at),
             "key_changed": _when(h.rotated_at), "unfinished": h.key_unfinished,
             "connected": h.active and not h.key_unfinished and _recent(h.last_used_at),
             "new_key_token": _new_key_token(h.id) if h.active else None,
             "today": _today(conn, h), "crossed": _crossed_words(conn, h),
             "starting_message": _starting_message(h) if h.active else None}
            for h in helpers.all_helpers(conn) for every_list in [_all_lists(h)]]
    turned_off = helpers.get(conn, request.args.get("off", 0, type=int)) if request.args.get("off") else None
    changed = helpers.get(conn, request.args.get("changed", 0, type=int)) if request.args.get("changed") else None
    if changed is not None and (changed.rotated_at is None or changed.key_unfinished):
        changed = None
    allowed = helpers.get(conn, request.args.get("allowed", 0, type=int)) if request.args.get("allowed") else None
    allow_error = ALLOW_MESSAGES.get(request.args.get("allow", ""))
    saved = helpers.get(conn, request.args.get("saved", 0, type=int)) if request.args.get("saved") else None
    return render_template("helpers.html", rows=rows, parts=parts, values=values or {}, error=error,
                           health_boxes=any(box["health"] for p in parts for box in p["lists"]),
                           any_hints=any(p["hints"] for p in parts), saved=saved, health_needed=request.args.get("health") == "needed",
                           saved_words=_consent_words(saved, bool(set(saved.modules) & hint_parts)) if saved else None,
                           allowed=allowed, allowed_limit=proposals.limit_today(conn, allowed) if allowed else None,
                           allow_error=allow_error, allow_more=proposals.ALLOW_MORE,
                           earlier_off=connections_cleared.notice(conn),
                           key_error=key_error, turned_off=turned_off, form_token=_new_form_token(),
                           changed=changed, changed_on=_when(changed.rotated_at) if changed else None,
                           not_finished=NOT_FINISHED, key_shown=False, **_connection()), status


@helper_settings.get("/settings/connections")
def helpers_page():
    return _render()


@helper_settings.post("/settings/connections/earlier-access/seen")
def earlier_seen():
    """Got it, under the notice that earlier access was turned off (decision 0372): it is not shown again."""
    connections_cleared.dismiss(current_app.config["CONNECT"]())
    return redirect(url_for("helper_settings.helpers_page"))


@helper_settings.get("/settings/helpers", defaults={"helper_id": None})
@helper_settings.get("/settings/helpers/<int:helper_id>/crossed")
def old_address(helper_id):
    """The addresses from when connections were called helpers (decision 0354): a bookmark goes to the page's own
    address, keeping what follows the "?". The buttons' old addresses still work above, for a page already open."""
    to = (url_for("helper_settings.helpers_page") if helper_id is None
          else url_for("helper_settings.crossed", helper_id=helper_id))
    more = request.query_string.decode("ascii", "ignore")
    return redirect(f"{to}?{more}" if more else to)


@helper_settings.post("/settings/connections")
@helper_settings.post("/settings/helpers")
def make_key():
    conn = current_app.config["CONNECT"]()
    chosen = [m for m in request.form.getlist("modules") if m in {p["name"] for p in _parts()}]
    values = {"name": request.form.get("name", ""), "access": request.form.get("access", ""), "modules": chosen,
              "health": request.form.get("health") == "yes", "access_hints": request.form.get("access_hints") == "yes"}
    # The lists of each part ticked (decision 0308). A part's boxes start ticked, so a form that showed none (an older
    # page) gives every list of the parts ticked, as before; a box left unticked keeps that list from the helper.
    registry = _all_lists()
    every = {n for part in chosen for n in helpers.part_lists(registry).get(part, [])}
    lists = every
    if request.form.get("lists_shown") == "yes":
        values["lists"] = set(request.form.getlist("lists"))
        lists = (every - _shown_lists(registry, chosen)) | (values["lists"] & every)
    token = request.form.get("form_token", "")
    refusal = _spend_form_token(token)
    if refusal:
        return _render(values if refusal == OUT_OF_DATE else None, refusal, 409)
    try:
        helper, key = helpers.issue(conn, current_app.config["DATA_DIR"], values["name"], values["access"], chosen,
                                    sorted(lists), current_app.config["VIEWER"]().uid)
    except PlainError as error:
        _give_back_form_token(token)
        return _render(values, str(error), 422)
    # Each yes is off unless ticked on this form (decision 0305); access hints only for a part that has them. Once
    # anyone here has a password, a yes waits for an owner's (decision 0368): the key page leads to it.
    waiting = connections_approval.save(conn, registry, helper, set(), set(), values["health"],
                                        values["access_hints"] and bool(set(chosen) & _hint_parts()), set(), set())
    helper = helpers.get(conn, helper.id)
    titles = {m.name: m.title for m in current_app.config["LOADED"]}
    # The key is shown in this one response, never in a redirect or an address, and never stored.
    return render_template("helper_key.html", helper=helper, key=key, can_suggest=helper.may_suggest,
                           parts=", ".join(titles.get(n, n) for n in helper.modules),
                           approval=users_approval_page.hold(conn, helper.id, waiting) if waiting else None,
                           key_shown=True, starting_message=_starting_message(helper), **_connection()), 201


@helper_settings.post("/settings/connections/<int:helper_id>/new-key")
@helper_settings.post("/settings/helpers/<int:helper_id>/new-key")
def new_key(helper_id):
    """Make a new key for a helper, once per button (decision 0093). The old key stops; nothing else changes."""
    conn = current_app.config["CONNECT"]()
    helper = helpers.get(conn, helper_id)
    if helper is None:
        return redirect(url_for("helper_settings.helpers_page"))
    if not _mine(helper):
        return _render(key_error=NOT_YOURS.format(name=_whose(helper)), status=403)
    if not helper.active:
        return _render(key_error=helpers.HELPER_OFF, status=409)
    refusal = _spend_new_key_token(request.form.get("new_key_token", ""), helper_id)
    if refusal:
        return _render(key_error=refusal, status=409)
    try:
        helper, key = helpers.rotate(conn, current_app.config["DATA_DIR"], helper_id)
    except helpers.HelperOff as error:
        return _render(key_error=str(error), status=409)
    except helpers.KeyNotChanged as error:
        return _render(key_error=str(error), status=500)
    # Like a first key: shown in this one response only, never in a redirect, an address or a file.
    return render_template("helper_new_key.html", helper=helper, key=key, key_shown=True,
                           starting_message=_starting_message(helper), **_connection()), 201


@helper_settings.post("/settings/connections/<int:helper_id>/turn-off")
@helper_settings.post("/settings/helpers/<int:helper_id>/turn-off")
def turn_off(helper_id):
    try:
        helpers.turn_off(current_app.config["CONNECT"](), current_app.config["DATA_DIR"], helper_id)
    except PlainError:
        return redirect(url_for("helper_settings.helpers_page"))
    return redirect(url_for("helper_settings.helpers_page", off=helper_id))


@helper_settings.post("/settings/connections/<int:helper_id>/consent")
@helper_settings.post("/settings/helpers/<int:helper_id>/consent")
def consent(helper_id):
    """Give or take back a helper's lists (decision 0308) and its yes for health lists and access hints (decision
    0305). An unticked box takes that list or yes back. It holds from the helper's next request; a turned-off helper
    can only have something taken back. A form that showed no list boxes leaves the lists as they are. What is sensitive
    waits for an owner's password on the next page (decision 0368); taking back never does."""
    conn = current_app.config["CONNECT"]()
    helper = helpers.get(conn, helper_id)
    if helper is None:
        return redirect(url_for("helper_settings.helpers_page"))
    if not _mine(helper):
        return _render(key_error=NOT_YOURS.format(name=_whose(helper)), status=403)
    registry, on = _all_lists(helper), settings.enabled_modules(conn)
    if request.form.get("everything") == "yes" and helper.active:
        waiting = connections_approval.everything({n: i for n, i in registry.items() if i.module.name in on}, helper)
        if waiting:
            return redirect(users_approval_page.hold(conn, helper_id, waiting))
        return redirect(url_for("helper_settings.helpers_page", saved=helper_id))
    offered = (_shown_lists(registry, [p for p in helper.modules if p in on])
               if request.form.get("lists_shown") == "yes" else set())
    try:
        waiting = connections_approval.save(
            conn, registry, helper, offered, set(request.form.getlist("lists")), request.form.get("health") == "yes",
            request.form.get("access_hints") == "yes", set(request.form.getlist("sensitive_shown")),
            set(request.form.getlist("sensitive")))
    except helpers.HelperOff as error:
        return _render(key_error=str(error), status=409)
    if waiting:
        return redirect(users_approval_page.hold(conn, helper_id, waiting))
    skipped = request.form.get("health") != "yes" and any(  # nothing was given, so say why (decision 0368)
        n in registry and registry[n].table.health for n in request.form.getlist("sensitive"))
    return redirect(url_for("helper_settings.helpers_page", saved=helper_id, health="needed" if skipped else None))


ALLOW_MESSAGES = {"used": ALLOW_USED, "stale": ALLOW_OUT_OF_DATE}  # fixed codes, never text from the address


@helper_settings.post("/settings/connections/<int:helper_id>/allow-more")
@helper_settings.post("/settings/helpers/<int:helper_id>/allow-more")
def allow_more(helper_id):
    """Allow a helper 200 more suggestions today, once per button (decision 0101). Pressing again adds 200 more."""
    back = "review.review" if request.form.get("back") == "review" else "helper_settings.helpers_page"
    helper = helpers.get(current_app.config["CONNECT"](), helper_id)
    if helper is not None and not _mine(helper):  # somebody else's (decision 0375)
        return redirect(url_for(back, allow="stale"))
    refusal = _spend_allow_token(request.form.get("allow_token", ""), helper_id)
    if refusal:
        return redirect(url_for(back, allow="used" if refusal == ALLOW_USED else "stale"))
    try:
        proposals.allow_more(current_app.config["CONNECT"](), helper_id)
    except PlainError:
        return redirect(url_for(back, allow="stale"))
    return redirect(url_for(back, allowed=helper_id))
