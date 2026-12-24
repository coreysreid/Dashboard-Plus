"""Sync between a household's computers, the records part (decision 0381): which lists and details one connected computer may get, what differs since both last agreed, bringing changes in, and what needs a choice."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field

from dashboard.core import db, naming, sync, users_owners as owning
from dashboard.core import sync_sharing as sharing
from dashboard.core.records import Records, TableInfo, ValidationError
from dashboard.core.schema import join_table_name, table_name, target_table
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.sync")
BASE, UNCONFIRMED, CHOICES, PEERS = ("core__sync_base", "core__sync_unconfirmed", "core__sync_choices", "core__sync_peers")
GONE, FORCE = "_gone", "_force"  # beside a record's details in its marks: deleted or not, and a chosen delete
GLOBAL_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
EVERYONE, YOURS = "everyone", "yours"
# Why a list a person can see is not exchanged, for the Sync page.
KEPT, MONEY, NEEDED, WITH, GROUP = "kept", "money", "needed", "with", "group"


@dataclass
class Offer:
    """One list as one connected computer may get it: whose it is, and the details that may cross."""
    info: TableInfo
    who: str  # everyone in the household, or only the person the connected computer belongs to
    rules: sharing.Rules
    fields: tuple = ()
    amount: str | None = None  # the amount stock in and out changes, where both sides' changes are added up
    unit: str | None = None  # the unit that amount was saved in: with two different ones nothing is added up

    def manifest(self) -> dict:
        return {"who": self.who, "version": self.info.module.version, "fields": list(self.fields)}


@dataclass
class Row:
    """One record as it may cross: links as permanent IDs, and nothing that stays here."""
    id: int
    gone: bool
    values: dict
    created: str = ""
    kept_effect: bool = False


@dataclass
class Applied:
    done: list = field(default_factory=list)  # [{"list", "id", "marks"}]
    refused: list = field(default_factory=list)  # [{"list", "id", "why"}]


# ----- which lists and details may cross ---------------------------------------------------------------------------

def lists_for(conn: sqlite3.Connection, registry: dict, person: str | None) -> dict:
    """The lists that may be asked about for the computer of `person`: the household's, and those that are only theirs.
    None is nobody in particular: the household's alone, for a person who has not said yes themselves (decision 0375:
    nobody else can give away their lists)."""
    hidden, held = owning.hidden(conn, registry, owning.Viewer(person)), owning.owners(conn)
    return {n: i for n, i in registry.items() if n not in hidden and held.get(n) in (None, (owning.PERSON, person))}


def offers(conn: sqlite3.Connection, registry: dict, person: str | None, agreed: dict | None) -> tuple[dict, dict]:
    """({list: Offer}, {list: why it stays}) for the computer of `person`. Only what that person may see here
    (decision 0375: the household's lists and their own), only what the household shares with its other computers
    (0140, 0306), and never more than was agreed when the computers were connected (0302). A list `person` cannot see
    is in neither. `agreed` None means no agreement to hold against, for showing what one would be."""
    hidden = owning.hidden(conn, registry, owning.Viewer(person))
    held, stays, found = owning.owners(conn), {}, {}
    store = Records(conn, registry)
    for name, info in registry.items():
        if name in hidden:
            continue
        owner = held.get(name)
        if owner is not None and owner != (owning.PERSON, person):
            stays[name] = GROUP  # a group's list: its people are not on the other computer in this version
            continue
        rules = sharing.rules(conn, info)
        if agreed is not None:
            rules = sharing.stricter(rules, sharing.agreed_rules(info, agreed))
        if sharing.kept_here(rules.list) or not sync.has_identity(conn, name):
            stays[name] = KEPT
        elif info.table.ledger:
            stays[name] = MONEY  # its entries balance each other, which needs its own rules
        else:
            found[name] = Offer(info, EVERYONE if owner is None else YOURS, rules)
    for name, offer in found.items():
        rule = next((o.table.adjusts for o in registry.values() if o.table.adjusts and
                     table_name(o.module.name, o.table.adjusts["target"]) == name), None)
        offer.amount = rule["quantity"] if rule else None
        kept = store._unit_owner(offer.info)
        offer.unit = kept[2] if kept else None
    while _settle(store, found, stays):
        pass
    return found, stays


def _settle(store: Records, found: dict, stays: dict) -> bool:
    """Work out each list's details again, and take out a list that cannot go without what stays; True when one went."""
    registry = store.registry
    for name, offer in list(found.items()):
        info, worked_out, fields = offer.info, store._derived(offer.info), []
        why = None
        for column in info.table.columns.values():
            if column.name in worked_out:
                continue
            link = target_table(info.module.name, column) if column.type in ("link", "links") else None
            goes = offer.rules.status(column) > 0 and column.type != "file" and (link is None or link in found)
            if goes:
                fields.append(column.name)
            elif column.required:
                why = why or (WITH if link is not None else NEEDED)
        for rule in (info.table.adjusts, info.table.total):
            if rule and table_name(info.module.name, rule["target"]) not in found:
                why = why or WITH
        for other in registry.values():  # a batch without its stock in and out, or an item without its batches
            for rule in (other.table.adjusts, other.table.total):
                if rule and table_name(other.module.name, rule["target"]) == name and other.name not in found:
                    why = why or WITH
        offer.fields = tuple(fields)
        if why is not None:
            del found[name]
            stays[name] = why
            return True
    return False


def in_both(store: Records, mine: dict, theirs) -> dict:
    """The offers of `mine` the other computer offers too, for the same people, from the same version of that part of
    the program, with only the details both let cross. `theirs` is what the other computer said, so it is checked."""
    theirs = theirs if isinstance(theirs, dict) else {}
    found = {}
    for name, offer in mine.items():
        other = theirs.get(name)
        if isinstance(other, dict) and (other.get("who"), other.get("version")) == (offer.who, offer.info.module.version):
            found[name] = Offer(offer.info, offer.who, offer.rules, offer.fields, offer.amount, offer.unit)
    stays: dict = {}
    while True:
        lost = _settle(store, found, stays)
        for name in list(found):
            given = theirs[name].get("fields")
            given = set(given) if isinstance(given, list) and all(isinstance(f, str) for f in given) else set()
            columns = found[name].info.table.columns
            if any(columns[f].required and f not in given for f in found[name].fields):
                del found[name]
                lost = True
                break
            found[name].fields = tuple(f for f in found[name].fields if f in given)
        if not lost:
            return found


# ----- records as they may cross -------------------------------------------------------------------------------------

def state(conn: sqlite3.Connection, both: dict) -> dict[str, dict[str, Row]]:
    """{list: {permanent ID: Row}} of every record that may cross, deleted ones too (without their details). A record
    waiting on Review, one erased for good, and one whose needed detail stays here (such as where a spare key is) are
    left out whole."""
    raw: dict[str, dict[int, dict]] = {}
    for name, offer in both.items():
        held = defaultdict(set)
        for r in conn.execute("SELECT global_id, column_name FROM core__sync_held WHERE table_name = ?", (name,)):
            held[r[0]].add(r[1])
        erased = {r[0] for r in conn.execute("SELECT record_id FROM core__audit WHERE table_name = ? AND action = ?",
                                             (name, naming.ERASED_ACTION))}
        rows = raw[name] = {}
        columns = [offer.info.table.columns[f] for f in offer.fields]
        joins = {c.name: defaultdict(list) for c in columns if c.type == "links"}
        for column, pairs in joins.items():
            for a, b in conn.execute("SELECT from_id, to_id FROM "
                                     f"{join_table_name(offer.info.module.name, offer.info.table.name, column)}"):
                pairs[a].append(b)
        for found in conn.execute(f"SELECT * FROM {name} WHERE review_status = 'confirmed'"):
            row = dict(found)
            if row["id"] in erased or not row[sync.ID]:
                continue
            values = {c.name: joins[c.name].get(row["id"], []) if c.type == "links" else _tidy(c, row[c.name])
                      for c in columns if sync.travels(c, row, c.name in held[row[sync.ID]], offer.rules)}
            if any(c.required and c.name not in values for c in columns):
                continue
            rows[row["id"]] = {"row": row, "values": values}
    links = {name: [(c, target_table(o.info.module.name, c)) for c in map(o.info.table.columns.get, o.fields)
                    if c.type in ("link", "links")] for name, o in both.items()}
    again = True
    while again:  # a record that needs one left out is left out too
        again = False
        for name, rows in raw.items():
            needed = [(c.name, target) for c, target in links[name] if c.type == "link" and c.required]
            out = [i for i, r in rows.items() if any(r["values"].get(c) not in raw[t] for c, t in needed)]
            for i in out:
                del rows[i]
                again = True
    ids = {name: {i: r["row"][sync.ID] for i, r in rows.items()} for name, rows in raw.items()}
    result: dict[str, dict[str, Row]] = {}
    for name, rows in raw.items():
        found = result[name] = {}
        for i, r in rows.items():
            values, row = r["values"], r["row"]
            for column, target in links[name]:
                if column.name not in values:
                    continue
                if column.type == "links":
                    values[column.name] = sorted(ids[target][x] for x in values[column.name] if x in ids[target])
                elif values[column.name] is not None:
                    if values[column.name] in ids[target]:
                        values[column.name] = ids[target][values[column.name]]
                    else:
                        del values[column.name]  # it points at a record that stays here (decision 0304)
            gone = bool(row["deleted_at"])
            found[row[sync.ID]] = Row(i, gone, {} if gone else values, row["created_at"], gone and _kept_effect(conn, name, i))
    return result


def _tidy(column, value):
    return round(value, 6) if isinstance(value, float) else value


def _kept_effect(conn, name: str, record_id: int) -> bool:
    """Whether a deleted stock in or out still counts in its batch (decision 0050), so a restore adds it only once."""
    line = conn.execute("SELECT after FROM core__audit WHERE action = 'delete' AND table_name = ? AND record_id = ? "
                        "ORDER BY id DESC LIMIT 1", (name, record_id)).fetchone()
    return bool(line and line[0] and json.loads(line[0]).get("kept_effect"))


def to_wire(found: dict[str, dict[str, Row]]) -> dict:
    return {name: {gid: {"gone": 1, "kept": int(r.kept_effect)} if r.gone else {"v": r.values, "made": r.created}
                   for gid, r in rows.items()} for name, rows in found.items()}


def from_wire(both: dict, sent) -> dict[str, dict[str, Row]]:
    """The other computer's records as sent, with anything not agreed on dropped. Values are checked when saved."""
    found: dict[str, dict[str, Row]] = {}
    if not isinstance(sent, dict):
        raise ValueError("records")
    for name, offer in both.items():
        rows = sent.get(name)
        if not isinstance(rows, dict):
            raise ValueError(name)
        found[name] = {}
        for gid, r in rows.items():
            if not GLOBAL_ID.fullmatch(gid) or not isinstance(r, dict):
                raise ValueError(name)
            given = r.get("v") if isinstance(r.get("v"), dict) else {}
            found[name][gid] = Row(0, bool(r.get("gone")), {f: given[f] for f in offer.fields if f in given},
                                   str(r.get("made", ""))[:40], bool(r.get("kept")))
    return found


class Marks:
    """The one-way checks both computers keep of what they last agreed on, for one connected computer."""

    def __init__(self, link_id: str, both: dict):
        self.link_id, self.both = link_id, both

    def of(self, name: str, gid: str, detail: str, value):
        if detail == self.both[name].amount:
            return value if value is None or isinstance(value, (int, float)) else str(value)
        text = json.dumps([self.link_id, name, gid, detail, value], sort_keys=True)
        return hashlib.sha256(text.encode()).hexdigest()[:24]

    def all(self, name: str, gid: str, row: Row) -> dict:
        return {GONE: int(row.gone), **{f: self.of(name, gid, f, v) for f, v in row.values.items()}}


def read_marks(conn, table: str, link_id: str) -> dict[tuple[str, str], dict]:
    return {(r[0], r[1]): json.loads(r[2]) for r in
            conn.execute(f"SELECT list_name, global_id, marks FROM {table} WHERE link_id = ?", (link_id,))}


def write_marks(conn, table: str, link_id: str, found: dict, before: dict | None = None) -> None:
    before = before or {}
    conn.executemany(f"INSERT INTO {table} (link_id, list_name, global_id, marks) VALUES (?, ?, ?, ?) "
                     "ON CONFLICT(link_id, list_name, global_id) DO UPDATE SET marks = excluded.marks",
                     [(link_id, *key, json.dumps(m, sort_keys=True)) for key, m in found.items() if before.get(key) != m])


def forget(conn, link_id: str, but: dict | None = None) -> None:
    """Drop what was agreed for lists no longer exchanged (`but` names those that are), or for all of them."""
    for table in (BASE, UNCONFIRMED, CHOICES):
        for (name,) in conn.execute(f"SELECT DISTINCT list_name FROM {table} WHERE link_id = ?", (link_id,)).fetchall():
            if name not in (but or {}):
                conn.execute(f"DELETE FROM {table} WHERE link_id = ? AND list_name = ?", (link_id, name))


# ----- comparing (on the main computer only) --------------------------------------------------------------------------

def compare(marks: Marks, base: dict, here: dict, there: dict) -> tuple[list, list, list]:
    """(changes to save here, changes to send there, what needs a choice). `base` is what both last agreed, and gains
    what turns out to be the same now. A detail changed on one side only is that side's; one changed on both is never
    decided here."""
    mine, theirs, choices = [], [], []
    for name in marks.both:
        for gid in sorted(set(here[name]) | set(there[name])):
            _one(marks, name, gid, here[name].get(gid), there[name].get(gid), base, mine, theirs, choices)
    return mine, theirs, choices


def _new(name, gid, row: Row) -> dict:
    return {"list": name, "id": gid, "new": 1, "v": row.values, "made": row.created}


def _one(marks, name, gid, h: Row | None, g: Row | None, base, mine, theirs, choices) -> None:
    agreed = base.get((name, gid))
    if h is None or g is None:
        live = h if g is None else g
        if not live.gone:  # a missing record is never read as a deleted one
            (theirs if g is None else mine).append(_new(name, gid, live))
        return
    if h.gone and g.gone:
        base[(name, gid)] = dict(agreed or {}, **{GONE: 1})
        base[(name, gid)].pop(FORCE, None)
        return
    if h.gone != g.gone:
        _deleted_on_one(marks, name, gid, h, g, agreed, mine, theirs, choices)
        return
    kept = base[(name, gid)] = dict(agreed or {}, **{GONE: 0})
    kept.pop(FORCE, None)
    offer, to_mine, to_theirs, was = marks.both[name], {}, {}, {}
    units = h.values.get(offer.unit) == g.values.get(offer.unit) if offer.unit else True
    for f in offer.fields:
        if f not in h.values or f not in g.values:
            continue
        ours, other = marks.of(name, gid, f, h.values[f]), marks.of(name, gid, f, g.values[f])
        last = kept.get(f)
        if ours == other:
            kept[f] = ours
        elif f in kept and other == last:
            to_theirs[f], was[f] = h.values[f], other
        elif f in kept and ours == last:
            to_mine[f] = g.values[f]
        elif f not in kept and h.values[f] in (None, [], ""):  # nothing agreed before: an empty detail is filled in
            to_mine[f] = g.values[f]
        elif f not in kept and g.values[f] in (None, [], ""):
            to_theirs[f], was[f] = h.values[f], other
        elif f == offer.amount and units and all(isinstance(x, (int, float)) for x in (ours, other, last)) \
                and round(ours + other - last, 6) >= 0:
            total = round(ours + other - last, 6)  # stock in and out on both computers: both count
            to_mine[f] = to_theirs[f] = total
            was[f] = other
        else:
            choices.append({"list": name, "id": gid, "detail": f, "kind": "detail", "reason": "",
                            "here": h.values[f], "there": g.values[f], "marks_here": {f: ours}, "marks_there": {f: other}})
    if to_mine:
        mine.append({"list": name, "id": gid, "v": to_mine,
                     "agreed": {f: marks.of(name, gid, f, g.values[f]) for f in to_mine}})
    if to_theirs:
        theirs.append({"list": name, "id": gid, "v": to_theirs, "was": was})


def _deleted_on_one(marks, name, gid, h: Row, g: Row, agreed, mine, theirs, choices) -> None:
    live, target, back = (g, theirs, mine) if h.gone else (h, mine, theirs)
    now = marks.all(name, gid, live)
    if agreed is not None and agreed.get(GONE) == 1:  # both had it deleted, and one brought it back since
        back.append({"list": name, "id": gid, "gone": 0, "v": live.values})
    elif agreed is not None and (agreed.get(FORCE) or all(agreed.get(f, m) == m for f, m in now.items())):
        op = {"list": name, "id": gid, "gone": 1, "was": now, "kept": int((h if h.gone else g).kept_effect)}
        target.append(dict(op, force=1) if agreed.get(FORCE) else op)
    else:
        choices.append(deleted_choice(marks, name, gid, h, g))


def deleted_choice(marks, name, gid, h: Row, g: Row, reason: str = "") -> dict:
    return {"list": name, "id": gid, "detail": "", "kind": "deleted", "reason": reason, "here": h.gone, "there": g.gone,
            "marks_here": marks.all(name, gid, h), "marks_there": marks.all(name, gid, g)}


# ----- bringing changes in --------------------------------------------------------------------------------------------

class _Waits(Exception):
    """A link points at a record that is not here (yet), or is deleted here."""


class _Refused(Exception):
    """A change this computer cannot save, with a word for why."""


def bring_in(store: Records, marks: Marks, changes: list, actor: str) -> Applied:
    """Save the other computer's changes, inside the caller's transaction. Each record is saved whole or not at all.
    Values are written as they are, without the effects this computer would add: the other computer's own effects (a
    batch's new amount) come with them. Amounts worked out from batches are worked out again here."""
    result, conn = Applied(), store.conn
    now = state(conn, marks.both)
    owners: set[tuple[str, int]] = set()
    left, deletes = [c for c in changes if c.get("gone") != 1], [c for c in changes if c.get("gone") == 1]
    late = []
    for last in (False, True):  # then once more, without optional links that lead nowhere
        moved = True
        while moved and left:
            moved, waiting = False, []
            for change in left:
                outcome = _try(store, marks, now, change, actor, owners, result, skip=last, late=late)
                if outcome is _Waits:
                    waiting.append(change)
                else:
                    moved = True
            left = waiting
    result.refused += [{"list": c["list"], "id": c["id"], "why": "parent"} for c in left]
    if late:
        now = state(conn, marks.both)
    for change in late:  # a link left out above, now that the record it needs may have arrived
        _try(store, marks, now, change, actor, owners, result, skip=False, late=[])
    _delete_all(store, marks, now, deletes, actor, owners, result)
    for name, owner in sorted(owners):
        store._retotal(store.registry[name], owner, actor)
    return result


def _try(store, marks, now, change, actor, owners, result, skip, late):
    conn = store.conn
    conn.execute("SAVEPOINT bring_in")
    try:
        done = _save(store, marks, now, change, actor, owners, skip, late)
        conn.execute("RELEASE bring_in")
    except (_Waits, _Refused, ValueError, PlainError, sqlite3.IntegrityError) as error:
        conn.execute("ROLLBACK TO bring_in")
        conn.execute("RELEASE bring_in")
        if isinstance(error, _Waits):
            return _Waits
        result.refused.append({"list": change["list"], "id": change["id"], "why": "rule"})
        return None
    if done:
        result.done.append({"list": change["list"], "id": change["id"], "marks": done})
    return None


def _local(conn, table: str, gid) -> int:
    found = conn.execute(f"SELECT id, deleted_at FROM {table} WHERE {sync.ID} = ?", (gid,)).fetchone() \
        if isinstance(gid, str) else None
    if found is None or found["deleted_at"]:
        raise _Waits()
    return found["id"]


def _value(store: Records, info: TableInfo, column, value, record_id: int | None):
    """A value from the other computer as this one keeps it, checked as if it was typed here."""
    if column.type == "link":
        return None if value is None else _local(store.conn, target_table(info.module.name, column), value)
    if column.type == "links":
        if not isinstance(value, list):
            raise ValueError(column.name)
        return sorted({_local(store.conn, target_table(info.module.name, column), v) for v in value})
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        raise ValueError(column.name)
    if column.type == "money":  # already whole cents
        if type(value) is not int or abs(value) >= 10 ** 14 or (column.min is not None and value < column.min * 100):
            raise ValueError(column.name)
        return value
    checked = store._clean_value(info, column, value)
    return value if column.type in ("text", "longtext") and checked is not None else checked


def _save(store, marks, now, change, actor, owners, skip, late) -> dict | None:
    """Create, change or bring back one record. Returns the marks of what is the same on both computers now, or None
    when the record changed here in the meantime (the next sync looks again)."""
    name, gid = change["list"], change["id"]
    info, conn, columns = marks.both[name].info, store.conn, marks.both[name].info.table.columns
    row, found, back = now[name].get(gid), {}, change.get("gone") == 0
    here = conn.execute(f"SELECT * FROM {name} WHERE {sync.ID} = ?", (gid,)).fetchone()
    new = bool(change.get("new"))
    if new:
        if here is not None:
            return None  # it is here and stays here (or was changed since)
    elif row is None or row.gone != back:
        return None
    for f, value in change["v"].items():
        if f not in marks.both[name].fields:
            raise ValueError(f)
        if "was" in change and marks.of(name, gid, f, row.values.get(f)) != change["was"].get(f):
            continue
        try:
            found[f] = _value(store, info, columns[f], value, None if here is None else here["id"])
        except _Waits:
            if not skip or columns[f].required:
                raise
            late.append({"list": name, "id": gid, "v": {f: value}})
    if any(c.required and found.get(c.name, 0 if not new else None) in (None, "") for c in columns.values()
           if new or c.name in found):
        raise ValueError(name)
    if not found and not new and not back:
        return None
    before = {} if here is None else store._row(info, here["id"], include_deleted=True)
    for f, column in columns.items():  # a link into a record that stays here is kept beside what the other one says
        if f in found and column.type == "links" and here is not None:
            sendable = {r.id for r in now[target_table(info.module.name, column)].values()}
            found[f] = sorted(set(found[f]) | {i for i in before[f] if i not in sendable})
    record_id = _write(store, info, gid, None if here is None else here["id"], found, change, actor, back)
    after = store._row(info, record_id)
    parent = info.table.parent
    store._check_nesting(info, record_id, {parent: after[parent]} if parent else {})
    store._check_pair(info, record_id, after)
    store._check_date_order(info, after)
    store._check_guard_when(info, after, found)
    if info.table.total:
        owners |= {(name, r[info.table.total["link"]]) for r in (before, after) if r.get(info.table.total["link"])}
    if back:
        store._audit(actor, "restore", info, record_id, None, None)
    if new:
        store._audit(actor, "create", info, record_id, None, found)
    else:
        changed = {f: v for f, v in found.items() if before.get(f) != v}
        if changed:
            store._audit(actor, "update", info, record_id, {f: before.get(f) for f in changed}, changed)
    agreed = change.get("agreed", {})
    return {GONE: 0, **{f: agreed.get(f, marks.of(name, gid, f, change["v"][f])) for f in found}}


def _write(store, info, gid, record_id, found, change, actor, back) -> int:
    conn, now = store.conn, store.clock()
    stored = {f: v for f, v in found.items() if info.table.columns[f].type != "links"}
    if record_id is None:
        made = change.get("made", "")
        fixed = {"created_at": made if re.fullmatch(r"\d{4}-\d\d-\d\dT[0-9:.+]{8,24}", made) and made <= now else now,
                 "updated_at": now, "source": actor, "review_status": "confirmed", "edited_by_person": 1, sync.ID: gid}
        values = {**fixed, **stored}
        record_id = conn.execute(f"INSERT INTO {info.name} ({', '.join(values)}) VALUES ({', '.join('?' * len(values))})",
                                 list(values.values())).lastrowid
    else:
        values = {"updated_at": now, "edited_by_person": 1, **({"deleted_at": None} if back else {}), **stored}
        conn.execute(f"UPDATE {info.name} SET {', '.join(f'{k} = ?' for k in values)} WHERE id = ?",
                     [*values.values(), record_id])
    store._write_links(info, record_id, found)
    return record_id


def _in_use(store, info, record_id: int) -> bool:
    """Whether a record that is not deleted still needs this one."""
    return any(store.conn.execute(f"SELECT 1 FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL LIMIT 1",
                                  (record_id,)).fetchone()
               for other, column in store._dependents(info, every=True) if column.on_delete != "clear")


def _delete_all(store, marks, now, deletes, actor, owners, result) -> None:
    waiting = []
    for change in deletes:
        name, gid = change["list"], change["id"]
        row = now[name].get(gid)
        if row is None or row.gone:
            continue
        if not change.get("force") and change["was"] != marks.all(name, gid, row):
            continue  # changed here since: the next sync asks
        waiting.append((change, row))
    moved = True
    while moved and waiting:
        moved, left = False, []
        for change, row in waiting:
            info = marks.both[change["list"]].info
            if not change.get("force") and _in_use(store, info, row.id):
                left.append((change, row))
                continue
            moved = True
            store.conn.execute("SAVEPOINT bring_in")
            try:
                _delete(store, info, row.id, change, actor, owners)
            except PlainError:
                store.conn.execute("ROLLBACK TO bring_in")
                result.refused.append(_used(marks, change, row))
            else:
                result.done.append({"list": change["list"], "id": change["id"], "marks": {GONE: 1}})
            store.conn.execute("RELEASE bring_in")
        waiting = left
    result.refused += [_used(marks, change, row) for change, row in waiting]


def _used(marks: Marks, change: dict, row: Row) -> dict:
    return {"list": change["list"], "id": change["id"], "why": "used", "marks": marks.all(change["list"], change["id"], row)}


def _delete(store, info, record_id, change, actor, owners) -> None:
    conn, now, key = store.conn, store.clock(), f"{info.name}:{record_id}"
    row = conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
    if row["deleted_at"]:
        return  # it went with another one just now
    if change.get("force"):  # a person chose to delete it: what goes with it goes too, as when they press Delete here
        store._delete(info, record_id, actor, set(), key)
        return
    for other, column in store._dependents(info, every=True):  # only links that are emptied are left
        for (child,) in conn.execute(f"SELECT id FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL",
                                     (record_id,)).fetchall():
            conn.execute(f"UPDATE {other.name} SET {column.name} = NULL, updated_at = ? WHERE id = ?", (now, child))
            store._audit(actor, "update", other, child, {column.name: record_id}, {column.name: None, "_cleared_with": key})
    conn.execute(f"UPDATE {info.name} SET deleted_at = ?, updated_at = ? WHERE id = ?", (now, now, record_id))
    store._audit(actor, "delete", info, record_id, None, {"with": key, "kept_effect": bool(change.get("kept"))})
    if info.table.total:
        owners.add((info.name, row[info.table.total["link"]]))


# ----- what needs a choice --------------------------------------------------------------------------------------------

def write_choices(conn, link_id: str, found: list, side: str, at: str) -> int:
    """Replace what waits for one connected computer with what this sync found, as `side` ("here" is the main
    computer) sees it. A choice already pressed and not yet told stays pressed while nothing changed. Returns how many."""
    other = "there" if side == "here" else "here"
    pressed = {(r["list_name"], r["global_id"], r["detail"], r["kind"], r["marks"])
               for r in conn.execute(f"SELECT * FROM {CHOICES} WHERE link_id = ? AND keep = 1", (link_id,))}
    conn.execute(f"DELETE FROM {CHOICES} WHERE link_id = ?", (link_id,))
    for c in found:
        marks = json.dumps(c.get(f"marks_{other}", {}), sort_keys=True)
        keep = int((c["list"], c["id"], c["detail"], c["kind"], marks) in pressed)
        conn.execute(f"INSERT OR IGNORE INTO {CHOICES} (link_id, list_name, global_id, detail, kind, reason, theirs, marks, "
                     "keep, found_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (link_id, c["list"], c["id"], c["detail"], c["kind"], c.get("reason", ""),
                      json.dumps(c.get(other)), marks, keep, at))
    return conn.execute(f"SELECT COUNT(*) FROM {CHOICES} WHERE link_id = ? AND keep = 0", (link_id,)).fetchone()[0]


def waiting(conn, registry: dict) -> list[dict]:
    """What needs a choice, in lists this person may see, oldest first, with the other computer's name and the record's
    own number here (None when it is not here)."""
    try:
        rows = conn.execute(f"SELECT c.*, p.name AS computer FROM {CHOICES} c JOIN {PEERS} p USING (link_id) "
                            "WHERE c.keep = 0 ORDER BY c.id").fetchall()
    except sqlite3.OperationalError:  # a data file from before decision 0381
        return []
    found = []
    for r in rows:
        if r["list_name"] in registry:
            here = conn.execute(f"SELECT id FROM {r['list_name']} WHERE {sync.ID} = ?", (r["global_id"],)).fetchone()
            found.append(dict(r, theirs=json.loads(r["theirs"]), marks=json.loads(r["marks"]),
                              record_id=here[0] if here else None))
    return found


def waiting_count(conn, hidden: set) -> int:
    return sum(n for name, n in conn.execute(f"SELECT list_name, COUNT(*) FROM {CHOICES} WHERE keep = 0 GROUP BY list_name")
               if name not in hidden)


def typed(conn, registry: dict, info: TableInfo, column, value):
    """The other computer's value as a person here would type it, for the ordinary checked save."""
    if column.type in ("link", "links"):
        target = target_table(info.module.name, column)
        ids = {}
        for gid in value if isinstance(value, list) else [value] if value else []:
            here = conn.execute(f"SELECT id FROM {target} WHERE {sync.ID} = ? AND deleted_at IS NULL", (gid,)).fetchone()
            if here is None:
                raise ValidationError({column.name: "points at a record that is not on this computer."})
            ids[gid] = here[0]
        return sorted(ids.values()) if column.type == "links" else next(iter(ids.values()), None)
    if column.type == "money" and value is not None:
        return f"{value / 100:.2f}"
    return value


def choose(store: Records, choice: dict, theirs: bool, main: bool, actor: str = "person") -> None:
    """Carry out a person's choice. Theirs is saved here as an ordinary change, with every ordinary check. Mine changes
    no record here: this computer's value counts as the newer one at the next sync."""
    conn, name, record_id = store.conn, choice["list_name"], choice["record_id"]
    info, key = store.info(name), (name, choice["global_id"])
    if choice["kind"] == "refused" or record_id is None:
        raise ValidationError({"choice": "there is nothing to choose here."})
    if theirs and choice["kind"] == "detail":
        column = info.table.columns[choice["detail"]]
        store.update(name, record_id, {column.name: typed(conn, store.registry, info, column, choice["theirs"])}, actor)
    elif theirs:
        (store.delete if choice["theirs"] else store.restore)(name, record_id, actor)
    with db.transaction(conn):
        if main and (not theirs or choice["kind"] == "detail"):
            row = conn.execute(f"SELECT marks FROM {BASE} WHERE link_id = ? AND list_name = ? AND global_id = ?",
                               (choice["link_id"], *key)).fetchone()
            write_marks(conn, BASE, choice["link_id"],
                        {key: agreed_after(json.loads(row[0]) if row else {}, choice["marks"], choice["kind"])})
        if theirs or main:
            conn.execute(f"DELETE FROM {CHOICES} WHERE id = ?", (choice["id"],))
        else:
            conn.execute(f"UPDATE {CHOICES} SET keep = 1 WHERE id = ?", (choice["id"],))
        if not theirs:
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, 'sync_kept_mine', ?, 0, NULL, ?)",
                         (store.clock(), actor, CHOICES, json.dumps({"list": name}, sort_keys=True)))


def agreed_after(agreed: dict, marks: dict, kind: str) -> dict:
    """What counts as agreed once a person chose the value `marks` does not describe: the other value was seen and
    turned down, so only the chosen side is newer. Turning down a record that is not deleted deletes it."""
    found = dict(agreed, **marks)
    return dict(found, **{FORCE: 1}) if kind == "deleted" and not marks.get(GONE) else found
