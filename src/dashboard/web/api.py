"""The helper API (/api/v1): programs the household gave a key to can look at records and suggest new ones or changes."""
from __future__ import annotations

import json
import logging
import math
import secrets
import threading
import time
from collections import Counter, deque
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from flask import Blueprint, Response, current_app, g, request

from dashboard import __version__
from dashboard.core import (connections, connections_crossed, fraud_guard, hello, helpers,
                            proposals, proposals_change, records, samples, schema, watch)
from dashboard.core.proposals import MAX_ENTRIES, MAX_WAITING, ProposalError
from dashboard.web import display

log = logging.getLogger("dashboard.helpers")
helper_api = Blueprint("helper_api", __name__, url_prefix="/api/v1")
PREFIX = "/api/v1/"
OPENAPI_FILE = Path(__file__).with_name("openapi-v1.json")  # served as is at /api/v1/openapi.json (decision 0084)
MAX_BODY = 65536
DEFAULT_PAGE, MAX_PAGE = 50, 200  # records per page
DEFAULT_BATCHES, MAX_BATCHES = 20, 100  # batches per page of GET /batches
JSON_TYPE = "application/json; charset=utf-8"
REQUESTS_PER_MINUTE = 120  # per helper; app.config["HELPER_REQUESTS_PER_MINUTE"] can change it (decision 0074)
HELLO_PATH = PREFIX + "hello"  # the one route that needs no key: it proves this is the real Dashboard (0086)
HELLO_MAX_BODY = 1024
HELLOS_PER_MINUTE = 600  # for everyone together; app.config["HELLOS_PER_MINUTE"] can change it (decision 0086)
_UNKNOWN_NAME_SECRET = secrets.token_bytes(32)  # new each time Dashboard starts; signs answers for unknown keys
QUEUE_LIMIT_KEY = "HELPER_REVIEW_QUEUE_LIMIT"  # app.config can change MAX_WAITING (decision 0085)
NOT_FOUND = ("That table or record could not be found. The dashboard_tables tool (GET /api/v1/tables) lists what this "
             "connection may use.")
_recent_lock = threading.Lock()


def api_error(status: int, code: str, message: str, **extra) -> Response:
    """An error in the one shape helpers can rely on: {"error": code, "message": plain sentence, ...}."""
    return reply({"error": code, "message": message, **extra}, status)


def reply(payload: dict, status: int = 200) -> Response:
    return Response(json.dumps(payload, ensure_ascii=False), status=status, content_type=JSON_TYPE)


def authenticate():
    """Run before every /api/v1 request: who is this helper? Returns an error response, or None to carry on.

    Helpers are programs, not web pages: a request that carries an Origin header (every browser adds one to
    a cross-site request) is refused, and only `Authorization: Bearer <key>` is read. Cookies, the address
    and form fields are never looked at, and pages never look at this header. The one route without a key is
    the hello (decision 0086), which has its own small limits and reveals nothing."""
    if "Origin" in request.headers:
        return api_error(403, "from_a_web_page", "The helper API cannot be used from a web page.")
    request.max_content_length = MAX_BODY
    if request.path == HELLO_PATH:
        return _hello_gate()
    if current_app.config["DATA_DIR"] is None:
        return api_error(401, "no_key", "This helper's access key is missing or no longer works. "
                                        "Ask the household to check Helpers in Settings.")
    conn = current_app.config["CONNECT"]()
    helper = helpers.verify(conn, current_app.config["DATA_DIR"], request.headers.get("Authorization"))
    if helper is None:
        log.warning("helper key refused")
        return api_error(401, "no_key", "This helper's access key is missing or no longer works. "
                                        "Ask the household to check Helpers in Settings.")
    wait = _too_soon(helper)
    if wait:
        response = api_error(429, "too_many_requests", "This helper is sending requests too quickly. "
                                                       f"Wait {wait} seconds, then try again.")
        response.headers["Retry-After"] = str(wait)
        return response
    helpers.touch(conn, helper)
    g.helper = helper
    current_app.config["LEAVE_OUT"]()  # the lists this connection's person may not see (decision 0375)
    if request.method == "POST":  # only once we know who is asking
        if (request.content_length or 0) > MAX_BODY:
            return api_error(413, "too_large", "This request is too large. Send fewer suggestions at a time.")
        if request.mimetype != "application/json":
            return api_error(415, "needs_json", "Send the body as JSON (Content-Type: application/json).")
    return None


def _hello_gate():
    """The rules for the hello, which carries no key: no web pages (checked before this), a shared limit per
    minute, and a small JSON body. It never touches a helper's own limit, so it cannot use one up."""
    wait = _count("hello", "everyone", current_app.config.get("HELLOS_PER_MINUTE", HELLOS_PER_MINUTE))
    if wait:
        response = api_error(429, "too_many_requests", "Too many connection checks have been sent in the last "
                                                       f"minute. Wait {wait} seconds, then try again.")
        response.headers["Retry-After"] = str(wait)
        return response
    if request.method == "POST":
        if (request.content_length or 0) > HELLO_MAX_BODY:
            return api_error(413, "too_large", "This request is too large. A connection check is two short values.")
        if request.mimetype != "application/json":
            return api_error(415, "needs_json", "Send the body as JSON (Content-Type: application/json).")
    return None


def _too_soon(helper) -> int:
    """Count this request against the helper's limit per minute. Returns 0 to carry on, or seconds to wait."""
    return _count("helper_requests", helper.id,
                  current_app.config.get("HELPER_REQUESTS_PER_MINUTE", REQUESTS_PER_MINUTE))


def _count(bucket: str, who, limit: int) -> int:
    """Count one request in `bucket` for `who`, at most `limit` a minute. Returns 0 to carry on, or seconds to wait.

    Kept in memory only: it starts again when Dashboard restarts, which is fine for one household's computer."""
    now = time.monotonic()
    with _recent_lock:
        recent = current_app.extensions.setdefault(bucket, {}).setdefault(who, deque())
        while recent and now - recent[0] >= 60:
            recent.popleft()
        if len(recent) >= limit:
            return max(1, math.ceil(60 - (now - recent[0])))
        recent.append(now)
    return 0


def _queue_limit() -> int:
    return current_app.config.get(QUEUE_LIMIT_KEY, MAX_WAITING)


def _full() -> dict:
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _allowed() -> dict:
    return connections.lists_crossing(g.helper, _full(), _asks_sensitive())


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), _full())


def _hidden(info) -> set[str]:
    """Columns this helper never sees in this table: links into parts it was not given."""
    return {c.name for c in connections.links_hidden(info, g.helper, _full(), _asks_sensitive())}


def _private(info) -> set[str]:
    """Columns left out as private for this helper: private fields, and access hints without its yes (0305)."""
    return helpers.private_columns(info, g.helper)


def _asks_sensitive() -> bool:
    """Whether this request asks for sensitive details too (`?include=sensitive`, decision 0368). A program that does
    not ask is answered exactly as before; one that asks is sent only what an owner said yes to for it. Only a route
    that keeps the word in `g.include` can be asked, so no other route can ever send them."""
    return g.get("include") == "sensitive"


def _sensitive(info) -> set[str]:
    """The sensitive details this request may be sent from a list: none unless it asks and an owner said yes."""
    if not _asks_sensitive():
        return set()
    return set(connections.may_cross(g.helper, _full(), info.name, include_sensitive=True).sensitive)


def _grant_refusal(name: str) -> Response | None:
    """The refusal for a table this helper may not use, or None if it may.

    A table in a part the helper was not given gets exactly the same answer as a table that does not exist,
    so a helper cannot find out what else the household keeps (decision 0074). /me says what it may use."""
    if name not in _allowed():
        return api_error(404, "not_found", NOT_FOUND)
    return None


def _out(column, value):
    """A stored value as the helper sees it: money in whole units (not cents), yes/no as true/false."""
    if value is None or value == []:
        return value
    if column.type == "money":
        return float(Decimal(int(value)) / 100)
    if column.type == "boolean":
        return bool(value)
    return fraud_guard.mask_cards(value)  # a card number saved before decision 0141 is sent only as ••••1234


def record_out(info: records.TableInfo, row: dict, hidden: set[str], revision: int | None = None,
               private: set[str] | None = None) -> dict:
    """One record for a helper: its ordinary fields, never those in `private` (`private`: by default the `sensitive` ones and
    access hints; a helper with that yes is sent its access hints, decision 0305), links it may not follow, or the
    program's own bookkeeping. `revision` is what a suggested change sends back to say which version it read
    (decision 0173): how many history lines the record has, so it says nothing a helper could not count itself."""
    private = helpers.private_columns(info, None) if private is None else private
    found = {"id": row["id"], "created_at": row["created_at"], "updated_at": row["updated_at"], "source": row["source"],
             "values": {c.name: _out(c, row.get(c.name)) for c in info.table.columns.values()
                        if c.name not in private and c.name not in hidden and not c.unseen}}
    if revision is not None:
        found["revision"] = revision
    if samples.is_sample(row):  # invented, so never something to rely on (decision 0411)
        found["sample"] = True
    return found


def table_spec(info: records.TableInfo, store: records.Records, may_suggest: bool, hidden: set[str],
               private: set[str] | None = None, readable: set[str] = frozenset()) -> dict:
    """What a helper needs to know to read or suggest into one table. Private columns are left out and only
    counted (`private`: by default the `sensitive` ones and access hints; a helper with that yes sees its access
    hints, decision 0305), and so are links into parts it was not given (`hidden`), without saying where they lead. `readable` are private
    columns an owner let this helper read (decision 0368): listed as sensitive, and never to be suggested."""
    worked_out = sorted(store._derived(info))
    starts = starting_fields(store, info)
    private = helpers.private_columns(info, None) if private is None else private
    columns, left_out = [], 0
    for column in info.table.columns.values():
        if column.name in private and column.name not in readable:
            left_out += 1
            continue
        if column.name in hidden or column.unseen:  # `unseen` too: a way of sorting this household does not use (0406)
            continue
        item = {"name": column.name, "label": display.column_label(info, column), "type": column.type,
                "required": column.required, "help": display.column_help(info, column), "unit": column.unit,
                "min": column.min, "max": column.max,
                "can_suggest": column.type != "file" and (column.name not in worked_out or column.name in starts),
                "can_change": may_suggest and column.type != "file" and column.name not in worked_out}
        if column.type in ("link", "links"):
            item["to"] = schema.target_table(info.module.name, column)
        if column.type == "choice":
            item["choices"] = [{"key": c.key, "label": c.label} for c in column.choices]
        if column.used_when:
            item["note"] = display.used_note(info, column)
        if column.type == "money":
            item["note"] = "Send and read in whole units, like 12.50. It is stored in cents."
        if column.name in starts:
            item["note"] = (f"Only when suggesting a new record: it starts the record's first entry in "
                            f"{display.table_title(starts[column.name])}, as the household's own add form does. "
                            f"After that it changes only through that list.")
        if column.name in readable:
            item.update({"sensitive": True, "can_suggest": False, "can_change": False})
        columns.append(item)
    spec = {"table": info.name, "module": info.module.name, "title": display.table_title(info),
            "can_suggest": may_suggest, "columns": columns, "worked_out": worked_out,
            "private_columns_left_out": left_out}
    needs_private = any(c.name in private and c.required for c in info.table.columns.values())
    needs_file = any(c.type == "file" and c.required for c in info.table.columns.values())
    needs_hidden = any(c.required for c in info.table.columns.values() if c.name in hidden)
    if may_suggest and not info.table.suggestions:  # the same words as a refused send (decision 0158)
        spec["can_suggest"] = False
        spec["reason"] = helpers.NOT_SUGGESTED_MONEY if helpers.in_ledger(store.registry, info) else helpers.NOT_SUGGESTED
    elif may_suggest and (needs_private or needs_file or needs_hidden):
        spec["can_suggest"] = False
        spec["reason"] = (helpers.NEEDS_PRIVATE if needs_private else helpers.NEEDS_FILE if needs_file
                          else helpers.NEEDS_HIDDEN_LINK)
    elif not may_suggest:
        spec["reason"] = helpers.LOOK_ONLY
    # Changes to records already there (decision 0173): wherever new records may be suggested, except an entry that
    # moves an amount in or out, or a batch. Deleting is never suggested.
    spec["can_suggest_changes"] = bool(spec["can_suggest"] and proposals_change.can_change(store, info))
    for item in columns:
        item["can_change"] = item["can_change"] and spec["can_suggest_changes"]
    return spec


def starting_fields(store: records.Records, info) -> dict:
    """{column: batch table} for the fields a new record may carry to start its first batch (decision 0102)."""
    return {c: other for other in store._totals_into(info) for c in other.table.total["starts_from"]}


def limits_for(conn, helper) -> dict:
    """A helper's limits and how much of them is used now, as /me and the guide report them."""
    return {"entries_per_call": MAX_ENTRIES,
            "review_queue_limit": _queue_limit(),
            "suggestions_waiting": proposals.waiting_for(conn, helper),
            "max_body_bytes": MAX_BODY,
            "requests_per_minute": current_app.config.get("HELPER_REQUESTS_PER_MINUTE", REQUESTS_PER_MINUTE)}


@helper_api.get("/me")
def me():
    g.include = request.args.get("include")
    helper, conn = g.helper, current_app.config["CONNECT"]()
    titles = {i.module.name: i.module.title for i in _allowed().values()}
    words = ", ".join(titles[n] for n in sorted(titles, key=titles.get)) or "nothing yet"
    readable = any(_sensitive(info) for info in _allowed().values())  # only when it asks (decision 0368)
    return reply({"name": helper.name, "access": helper.access,
                  "modules": [{"name": n, "title": titles[n]} for n in sorted(titles)],
                  "message": f"{helper.name} may use: {words}. Ask the household to change its access in Settings.",
                  "private_details": readable, "limits": limits_for(conn, helper),
                  "api_version": "1", "program_version": __version__})


def _asked_for(table: str | None, module: str | None) -> dict | Response | None:
    """The lists named with ?table= or ?module= (decision 0414), or None for every one. A part or list this connection
    was not given is answered exactly like one that does not exist."""
    if table is None and module is None:
        return None
    found = {n: i for n, i in connections.lists_crossing(g.helper, _full(), True).items()
             if table in (None, n) and module in (None, i.module.name)}
    return found or api_error(404, "not_found", NOT_FOUND)


def _bad_detail(detail: str | None) -> Response | None:
    if detail not in (None, "summary", "full"):
        return api_error(400, "bad_request", "detail must be summary or full, or left out for full.")
    return None


@helper_api.get("/guide")
def guide():
    """How to help this household well, written for the assistant (decision 0102): the same words as the
    starting message on Settings, Helpers. Built from list and field names only; no records, no key."""
    from dashboard.web import helper_guide  # it reads table_spec from this file
    conn, only = current_app.config["CONNECT"](), _asked_for(request.args.get("table"), request.args.get("module"))
    refusal = _bad_detail(request.args.get("detail")) or (only if isinstance(only, Response) else None)
    if refusal:
        return refusal
    text = helper_guide.lists_text(conn, _full(), g.helper, only) if only is not None else \
        helper_guide.guide_text(conn, _full(), g.helper, short=request.args.get("detail") == "summary")
    return reply({"text": text,
                  "limits": limits_for(conn, g.helper),
                  "message": "Read this before you start. It holds no household records and never the key."})


@helper_api.get("/tables")
def tables():
    g.include = request.args.get("include")
    store, only = _store(), _asked_for(request.args.get("table"), request.args.get("module"))
    refusal = _bad_detail(request.args.get("detail")) or (only if isinstance(only, Response) else None)
    if refusal:
        return refusal
    found = [table_spec(info, store, g.helper.may_suggest, _hidden(info), _private(info), _sensitive(info))
             for name, info in _allowed().items() if only is None or name in only]
    if only is not None and not found:  # a whole sensitive list, not asked for with include=sensitive
        return api_error(404, "not_found", NOT_FOUND)
    if request.args.get("detail") == "summary":  # the names, short; the fields of one part or list are asked for (0414)
        return reply({"tables": [{k: t[k] for k in ("table", "module", "title", "can_suggest", "can_suggest_changes")}
                                 | {"fields": len(t["columns"])} for t in found],
                      "message": "Ask again with a table or a module for the fields."})
    return reply({"tables": found})


def _int_arg(name: str, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(int(request.args.get(name, default)), high))
    except (TypeError, ValueError):
        return default


@helper_api.get("/tables/<table>/records")
def table_records(table):
    g.include = request.args.get("include")
    refusal = _grant_refusal(table)
    if refusal:
        return refusal
    limit = _int_arg("limit", DEFAULT_PAGE, 1, MAX_PAGE)
    store = _store()
    rows = store.after(table, _int_arg("after", 0, 0, 2 ** 62), limit)
    info = _full()[table]
    revisions = proposals_change.revisions(store.conn, table, [r["id"] for r in rows])
    sent = [_crossing(info, r, revisions[r["id"]]) for r in rows]
    sent = [r for r in sent if r is not None]
    _note_read({table: len(sent)} | _add_places(store, info, sent), {table: _with_sensitive(info, sent)})
    return reply({"table": table, "records": sent,
                  "next_after": rows[-1]["id"] if len(rows) == limit else None})


@helper_api.get("/tables/<table>/records/<int:record_id>")
def one_record(table, record_id):
    g.include = request.args.get("include")
    refusal = _grant_refusal(table)
    if refusal:
        return refusal
    store = _store()
    try:
        row = store.get(table, record_id)
    except records.RecordNotFound:
        return api_error(404, "not_found", NOT_FOUND)
    info = _full()[table]
    record = _crossing(info, row, proposals_change.revision(store.conn, table, record_id))
    if record is None:
        return api_error(404, "not_found", NOT_FOUND)
    _note_read({table: 1} | _add_places(store, info, [record]), {table: _with_sensitive(info, [record])})
    return reply({"table": table, "record": record})


def _crossing(info, row: dict, revision: int) -> dict | None:
    """One record as it may cross to this helper, decided for this record (decision 0352), or None if it may not."""
    crossing = connections.may_cross(g.helper, _full(), info.name, row, include_sensitive=_asks_sensitive())
    return record_out(info, row, set(crossing.hidden), revision, set(crossing.kept)) if crossing.yes else None


def _open(info, *names: str) -> bool:
    """Whether every one of these details of a list is an ordinary one for this connection: never one that is private,
    marked sensitive by the household, or a link into a list it was not given."""
    crossing = connections.may_cross(g.helper, _full(), info.name)
    return crossing.yes and not set(names) & (crossing.hidden | crossing.kept)


def _add_places(store, info, sent: list[dict]) -> dict[str, int]:
    """Give each record its `kept_at`, where its batches are and how much is in each place, since an item's own place is
    blank once a batch holds it (decision 0414). Only where this connection may read the batches and the places; gives
    {batch list: batches read}, which are kept as read like any other."""
    from dashboard.core import move_in
    ids, counts = {r["id"]: r for r in sent}, {}
    for batch in store._totals_into(info):
        rule, column = batch.table.total, batch.table.columns.get("place")
        if column is None or not ids or not _open(batch, "place", rule["amount"], rule["link"]) \
                or not _open(info, *{"place", rule["into"]} & info.table.columns.keys()):  # marked on either, it is kept back
            continue
        rows = store.conn.execute(
            f"SELECT {rule['link']} AS item, place, {rule['amount']} AS amount FROM {batch.name} WHERE deleted_at IS NULL "
            f"AND {rule['amount']} > 0 AND {rule['link']} IN (SELECT value FROM json_each(?)) ORDER BY id",
            (json.dumps(list(ids)),)).fetchall()
        places = _full()[schema.target_table(batch.module.name, column)]
        named = move_in.name_column(places)
        paths = move_in.link_matches(store.conn, places) if rows and named is not None and _open(places, named.name) else {}
        for record in sent:
            held = {}
            for row in (r for r in rows if r["item"] == record["id"]):
                held[row["place"]] = round(held.get(row["place"], 0) + float(row["amount"]), 6)
            record["kept_at"] = [{"place": p, "path": fraud_guard.mask_cards(paths.get(p)), "amount": a} for p, a in held.items()]
        if rows:
            counts[batch.name] = len(rows)
    return counts


def _with_sensitive(info, sent: list[dict]) -> int:
    """How many of these records hold something in a sensitive detail that is being sent (decision 0368)."""
    if info.table.private:  # the whole list is sensitive (decision 0408)
        return len(sent)
    names = _sensitive(info)
    return sum(any(r["values"].get(n) not in (None, "", []) for n in names) for r in sent)


def _note_read(counts: dict[str, int], sensitive: dict[str, int] | None = None) -> None:
    """What crossed (decision 0353), kept before the reply is sent: if it cannot be kept, nothing is sent."""
    connections_crossed.note_read(current_app.config["CONNECT"](), g.helper, counts, sensitive)


def _plain(items) -> list[dict]:
    # A supply's per-record working (`items`, `household`) is for the screen's breakdown only (decision 0109), and so
    # are Home's words on who it is for and where it is kept (decision 0213): the helper API's answer is unchanged.
    hidden = ("sort_key", "fix", "items", "household", "who", "kept_at", "kept_unknown", "important")
    return [{k: v for k, v in asdict(item).items() if k not in hidden}
            for item in items]


@helper_api.get("/attention")
def attention():
    # These lines repeat names, amounts and days, so a list with a detail marked sensitive has none here (0351).
    conn, allowed = current_app.config["CONNECT"](), helpers.without_marked(_allowed(), g.helper)
    low, getting_low = watch.low_and_getting_low(conn, allowed)
    found = {"running_low": _plain(low), "getting_low": _plain(getting_low),
             "expiring": _plain(watch.expiring(conn, allowed)),
             "supplies": _plain(watch.supplies(conn, allowed)),
             "gaps": _plain(watch.gaps(conn, allowed)),
             "late_orders": _plain(watch.late_orders(conn, allowed))}
    _note_read(Counter(line["table"] for lines in found.values() for line in lines))
    return reply(found)


@helper_api.post("/proposals")
def suggest():
    body = request.get_json(silent=True)
    try:
        result, created = proposals.submit(current_app.config["CONNECT"](), _full(), g.helper, body,
                                            _queue_limit())
    except ProposalError as error:
        extra = {"problems": error.problems} if error.problems else {}
        return api_error(error.status, error.code, str(error), **extra)
    return reply(result, 201 if created else 200)


@helper_api.get("/batches")
def batches():
    limit = _int_arg("limit", DEFAULT_BATCHES, 1, MAX_BATCHES)
    state = request.args.get("state")
    if state is not None and state not in proposals.BATCH_STATES:  # never repeated back (decision 0191)
        return api_error(400, "bad_request", "state must be waiting or decided, or left out for every batch.")
    found = proposals.helper_batches(current_app.config["CONNECT"](), g.helper, _int_arg("after", 0, 0, 2 ** 62) or None,
                                     limit, state)
    return reply({"batches": found, "next_after": found[-1]["id"] if len(found) == limit else None})


@helper_api.get("/batches/<int:batch_id>")
def one_batch(batch_id):
    conn = current_app.config["CONNECT"]()
    if not proposals.owns(conn, g.helper, batch_id):
        return api_error(404, "not_found", "That batch could not be found.")
    return reply(proposals.batch_result(conn, batch_id, detail=True, registry=_full(), helper=g.helper))


@helper_api.post("/hello")
def say_hello():
    """Prove this is the real Dashboard Plus to a connector that holds a key, without the key being sent (0086).

    Anyone may ask, so the answer gives nothing away: a key name that is not a working key gets an answer of
    exactly the same shape, signed with a secret that only this run of Dashboard holds."""
    body = request.get_json(silent=True)
    name = body.get("key_name") if isinstance(body, dict) else None
    nonce = body.get("nonce") if isinstance(body, dict) else None
    if not (isinstance(name, str) and hello.HEX64.match(name) and isinstance(nonce, str) and hello.HEX64.match(nonce)):
        return api_error(400, "bad_request", "Send key_name and nonce, each 64 lower-case hexadecimal characters.")
    data_dir = current_app.config["DATA_DIR"]
    known = helpers.active_fingerprints(data_dir) if data_dir is not None else []
    return reply({"hello": hello.VERSION,
                  "proof": hello.answer(known, name, nonce, request.host, _UNKNOWN_NAME_SECRET)})


@helper_api.get("/openapi.json")
def openapi():
    """The published description of this API (decision 0084): read-only, and behind the same key as every route."""
    return Response(OPENAPI_FILE.read_bytes(), content_type=JSON_TYPE)
