"""Sharing between people (decision 0312): a person offers to let another person who uses Dashboard Plus see some of their health, private or Money records, or hands records or a child's care over; nothing shows until every owner involved and then the receiver say yes, and any one of them stops it at once.

Stage 4 of per-person logins, only between people on this computer: nothing goes over a network. An offer holds the
records chosen when it is made (one record, everything about one subject, or a whole list), so a record added later
is never shared by an earlier yes. Shared records are to see only: the receiver cannot change, delete or add to them.
While sign-in is on, `ownership.hide` shows a person what is shared with them now, in the same one question that
says whom they see. Every offer, yes, no, hand-over and stop is a line in history named `user:<permanent ID>`.
A restore keeps the stricter of the copy and today (`keep_stricter`). Helpers, sync and the helper API never read
these tables (stage 5).
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from dashboard.core import db, ownership
from dashboard.core.schema import target_table
from dashboard.errors import PlainError

SHARES, ITEMS, OWNERS = ownership.SHARES, ownership.SHARE_ITEMS, ownership.SHARE_OWNERS
USERS, CARERS, PEOPLE = ownership.USERS, ownership.CARERS, ownership.PEOPLE
KINDS = ("see", "hand")
SCOPES = ("record", "subject", "list")
WAITING = ("owners", "receiver")
LIVE = ("owners", "receiver", "active")
FOLLOW_STEPS = 3  # how far records that follow a record they link to are followed (a dose of a medicine)
RESTORE_ACTOR = "system:restore"

NOT_FOUND = "That could not be found, or it is not yours to offer. Nothing was offered."
NOTHING_TO_OFFER = "You have no records there to offer. Nothing was offered."
SOMEONE_ELSE = "Choose someone else who uses Dashboard Plus and is on. Nothing was offered."
NOT_A_CHOICE = "Choose what to offer and how. Nothing was offered."
NO_SUCH_OFFER = "That offer could not be found."
NOT_WAITING = "That offer is no longer waiting for your yes. Nothing was changed."
NOT_SHARED_NOW = "That is not shared now. Nothing was changed."
NOT_CARER = "Only {child}'s carer can offer to hand their care to someone else. Nothing was offered."
NOT_A_CHILD = "That People record is not a child here. Nothing was offered."
CARER_WAITING = "An offer to hand over {child}'s care is already waiting. Nothing was offered."


class ShareError(PlainError):
    """An offer, answer or stop that was refused; nothing was changed. `status` is the page's answer code."""

    def __init__(self, message: str, status: int = 409):
        super().__init__(message)
        self.status = status


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


def _columns(conn: sqlite3.Connection, name: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA main.table_info({name})")}


def _audit(conn: sqlite3.Connection, actor: str, action: str, share_id: int, after: dict) -> None:
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, ?, NULL, ?)", (_now(), actor, action, SHARES, share_id,
                                                     json.dumps(after, sort_keys=True)))


def _person(conn: sqlite3.Connection, uid) -> sqlite3.Row | None:
    """Someone who uses Dashboard Plus and is on."""
    if not isinstance(uid, str):
        return None
    return conn.execute(f"SELECT uid, name FROM {USERS} WHERE uid = ? AND disabled_at IS NULL", (uid,)).fetchone()


def _carer(conn: sqlite3.Connection, people_gid: str | None) -> str | None:
    if not people_gid:
        return None
    row = conn.execute(f"SELECT carer_uid FROM {CARERS} WHERE people_global_id = ?", (people_gid,)).fetchone()
    return row[0] if row else None


# ----- whose records a person may offer, and whose yes an offer needs -----------------------------------------

def _is_mine(owner: str | None, owners: list[str], first: bool) -> bool:
    return owner in owners if owner is not None else first


def _row(conn: sqlite3.Connection, name: str, record_id: int) -> dict | None:
    row = conn.execute(f"SELECT * FROM main.{name} WHERE id = ?", (record_id,)).fetchone()
    return dict(row) if row is not None else None


def involved(conn: sqlite3.Connection, registry: dict, name: str, record_id: int, steps: int = 0) -> set[str]:
    """Everyone whose yes sharing this record needs: its owner (a child's carer for a child's record), the carer of a
    child it is about when someone else owns it, and the same for the record it follows (a dose's medicine)."""
    uids: set[str] = set()
    owner = ownership.owner_of(conn, name, record_id)
    if owner is None:
        first = ownership.first_owner(conn)
        if first:
            uids.add(first)
    elif owner.startswith(ownership.USER):
        uids.add(owner[len(ownership.USER):])
    else:
        carer = _carer(conn, owner[len(ownership.CHILD):])
        if carer:
            uids.add(carer)
    info = registry.get(name)
    row = _row(conn, name, record_id) if info is not None else None
    if row is None:
        return uids
    carer = _carer(conn, ownership.about(conn, registry, info, row))
    if carer:
        uids.add(carer)
    linked = ownership._linked_owned(registry, info, row, ownership.owned_names(registry))
    if linked and steps < FOLLOW_STEPS:
        uids |= involved(conn, registry, linked[0], linked[1], steps + 1)
    return uids


def _owner_map(conn: sqlite3.Connection, name: str) -> dict[int, str]:
    return {r[0]: r[1] for r in conn.execute(f"SELECT record_id, owner FROM main.{ownership.OWNERS} WHERE table_name = ?",
                                             (name,))}


def _subject_records(conn: sqlite3.Connection, registry: dict, name: str, record_id: int) -> dict[str, set[int]]:
    """The records of owned lists about one subject: the subject itself if it is in an owned list, records that link
    to it (or, for a person, to their pet), and the records that follow those (a treatment's given doses)."""
    owned = ownership.owned_names(registry)
    found: dict[str, set[int]] = {}
    if name in owned:
        found.setdefault(name, set()).add(record_id)
    for info in registry.values():
        if info.name not in owned:
            continue
        for column in info.table.columns.values():
            if column.type != "link" or not column.to:
                continue
            target = target_table(info.module.name, column)
            if target not in registry:
                continue
            if target == name:
                sql, args = f"SELECT id FROM main.{info.name} WHERE {column.name} = ?", (record_id,)
            elif name == PEOPLE and target not in owned and target != info.name:
                hop = ownership._people_link(registry[target], registry)
                if hop is None:
                    continue
                sql = (f"SELECT id FROM main.{info.name} WHERE {column.name} IN "
                       f"(SELECT id FROM main.{target} WHERE {hop.name} = ?)")
                args = (record_id,)
            else:
                continue
            found.setdefault(info.name, set()).update(r[0] for r in conn.execute(sql, args))
    for _ in range(FOLLOW_STEPS):
        added = False
        for info in registry.values():
            if info.name not in owned:
                continue
            for column in info.table.columns.values():
                if column.type != "link" or column.optional or not column.to:
                    continue
                target = target_table(info.module.name, column)
                ids = sorted(found.get(target, ()))
                if target not in owned or target == info.name or not ids:
                    continue
                for start in range(0, len(ids), 500):
                    part = ids[start:start + 500]
                    marks = ", ".join("?" for _ in part)
                    for (rid,) in conn.execute(f"SELECT id FROM main.{info.name} WHERE {column.name} IN ({marks})",
                                               part):
                        if rid not in found.setdefault(info.name, set()):
                            found[info.name].add(rid)
                            added = True
        if not added:
            break
    return found


def items_for(conn: sqlite3.Connection, registry: dict, giver: str, scope: str, name: str,
              record_id: int | None) -> list[tuple[str, int]]:
    """The records `giver` may offer for this choice, by (list, number): only their own (and a child's they care
    for), never deleted ones, never what others only share with them. Refused when the choice cannot be found."""
    owned = ownership.owned_names(registry)
    if scope not in SCOPES or name not in registry or not ownership._NAME.match(name):
        raise ShareError(NOT_FOUND, 404)
    if scope in ("record", "list") and name not in owned:
        raise ShareError(NOT_FOUND, 404)
    owners, first_uid = ownership.seen_by(conn, giver)
    first = first_uid == giver
    if scope == "list":
        wanted = {name: {r[0] for r in conn.execute(f"SELECT id FROM main.{name} WHERE deleted_at IS NULL")}}
    else:
        if not isinstance(record_id, int):
            raise ShareError(NOT_FOUND, 404)
        row = _row(conn, name, record_id)
        if row is None or row.get("deleted_at"):
            raise ShareError(NOT_FOUND, 404)
        if name in owned and not _is_mine(ownership.owner_of(conn, name, record_id), owners, first):
            raise ShareError(NOT_FOUND, 404)
        wanted = {name: {record_id}} if scope == "record" else _subject_records(conn, registry, name, record_id)
    found = []
    for table in sorted(wanted):
        if not wanted[table]:
            continue
        kept = _owner_map(conn, table)
        alive = {r[0] for r in conn.execute(f"SELECT id FROM main.{table} WHERE deleted_at IS NULL")}
        found += [(table, rid) for rid in sorted(wanted[table] & alive) if _is_mine(kept.get(rid), owners, first)]
    return found


# ----- offering ------------------------------------------------------------------------------------------------

def _check_receiver(conn: sqlite3.Connection, giver: str, receiver) -> sqlite3.Row:
    person = _person(conn, receiver)
    if person is None or receiver == giver or _person(conn, giver) is None:
        raise ShareError(SOMEONE_ELSE)
    return person


def _insert(conn: sqlite3.Connection, kind: str, scope: str, name: str | None, record_id: int | None,
            subject_gid: str | None, giver: str, receiver: str, state: str, at: str) -> int:
    return conn.execute(
        f"INSERT INTO {SHARES} (global_id, kind, scope, table_name, record_id, subject_gid, giver, receiver, state, "
        f"offered_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), kind, scope, name, record_id, subject_gid, giver, receiver, state, at)).lastrowid


def _gid(conn: sqlite3.Connection, name: str, record_id: int) -> str | None:
    if "global_id" not in _columns(conn, name):
        return None
    row = conn.execute(f"SELECT global_id FROM main.{name} WHERE id = ?", (record_id,)).fetchone()
    return row[0] if row else None


def offer(conn: sqlite3.Connection, registry: dict, giver: str, receiver, kind, scope, name, record_id) -> int:
    """Offer to let `receiver` see records (`kind` "see") or hand them over ("hand"). Waits for every other owner's yes
    first (a child's carer, say), then for the receiver's. Returns the offer's number."""
    if kind not in KINDS or scope not in SCOPES or not isinstance(name, str):
        raise ShareError(NOT_A_CHOICE)
    with db.transaction(conn):
        _check_receiver(conn, giver, receiver)
        items = items_for(conn, registry, giver, scope, name, record_id if scope != "list" else None)
        if not items:
            raise ShareError(NOTHING_TO_OFFER)
        needed: set[str] = set()
        for table, rid in items:
            needed |= involved(conn, registry, table, rid)
        others = sorted(needed - {giver, receiver})
        at = _now()
        subject = _gid(conn, name, record_id) if scope == "subject" else None
        share = _insert(conn, kind, scope, name, record_id if scope != "list" else None, subject, giver, receiver,
                        "owners" if others else "receiver", at)
        conn.executemany(f"INSERT INTO {ITEMS} (share_id, table_name, record_id, record_gid) VALUES (?, ?, ?, ?)",
                         [(share, t, r, _gid(conn, t, r)) for t, r in items])
        conn.execute(f"INSERT INTO {OWNERS} (share_id, uid, answer, at) VALUES (?, ?, 'yes', ?)", (share, giver, at))
        conn.executemany(f"INSERT INTO {OWNERS} (share_id, uid, answer, at) VALUES (?, ?, NULL, NULL)",
                         [(share, uid) for uid in others])
        _audit(conn, ownership.USER + giver, "share_offered", share,
               {"kind": kind, "scope": scope, "list": name, "receiver": receiver, "records": len(items),
                "waits_for": others})
    return share


def offer_carer(conn: sqlite3.Connection, giver: str, child_gid, receiver) -> int:
    """The carer of a child offers to hand the child's care to another adult; it changes only on their yes."""
    with db.transaction(conn):
        child = next((c for c in ownership.children(conn) if c["global_id"] == child_gid), None)
        if child is None:
            raise ShareError(NOT_A_CHILD)
        if child["carer_uid"] != giver:
            raise ShareError(NOT_CARER.format(child=child["name"]))
        _check_receiver(conn, giver, receiver)
        if conn.execute(f"SELECT 1 FROM {SHARES} WHERE kind = 'carer' AND subject_gid = ? AND state IN "
                        f"('owners', 'receiver')", (child_gid,)).fetchone():
            raise ShareError(CARER_WAITING.format(child=child["name"]))
        at = _now()
        share = _insert(conn, "carer", "child", None, None, child_gid, giver, receiver, "receiver", at)
        conn.execute(f"INSERT INTO {OWNERS} (share_id, uid, answer, at) VALUES (?, ?, 'yes', ?)", (share, giver, at))
        _audit(conn, ownership.USER + giver, "share_offered", share,
               {"kind": "carer", "scope": "child", "receiver": receiver, "child": child_gid})
    return share


# ----- answering and stopping ----------------------------------------------------------------------------------

def _share(conn: sqlite3.Connection, share_id) -> sqlite3.Row | None:
    if not isinstance(share_id, int):
        return None
    return conn.execute(f"SELECT * FROM {SHARES} WHERE id = ?", (share_id,)).fetchone()


def _relation(conn: sqlite3.Connection, share: sqlite3.Row, uid: str) -> str | None:
    """"owner" for an owner the offer asked (the giver too); "receiver" for the receiver once every owner said yes
    (before that the receiver is not told of it); otherwise None."""
    answers = {r[0]: r[1] for r in conn.execute(f"SELECT uid, answer FROM {OWNERS} WHERE share_id = ?", (share["id"],))}
    if uid in answers:
        return "owner"
    if uid == share["receiver"] and all(a == "yes" for a in answers.values()):
        return "receiver"
    return None


def answer(conn: sqlite3.Connection, registry: dict, share_id, uid: str, yes: bool) -> str:
    """Yes or no from an owner the offer waits for, or then from the receiver. A no from anyone ends it; the last yes
    shares it, hands the records over or changes the child's carer. Returns the offer's state after."""
    with db.transaction(conn):
        share = _share(conn, share_id)
        relation = _relation(conn, share, uid) if share is not None else None
        if relation is None:
            raise ShareError(NO_SUCH_OFFER, 404)
        at, actor = _now(), ownership.USER + uid
        if share["state"] == "owners" and relation == "owner":
            mine = conn.execute(f"SELECT answer FROM {OWNERS} WHERE share_id = ? AND uid = ?",
                                (share["id"], uid)).fetchone()
            if mine[0] is not None:
                raise ShareError(NOT_WAITING)
            conn.execute(f"UPDATE {OWNERS} SET answer = ?, at = ? WHERE share_id = ? AND uid = ?",
                         ("yes" if yes else "no", at, share["id"], uid))
            _audit(conn, actor, "share_yes" if yes else "share_no", share["id"], {"as": "owner"})
            if not yes:
                state = "declined"
            elif conn.execute(f"SELECT 1 FROM {OWNERS} WHERE share_id = ? AND answer IS NULL",
                              (share["id"],)).fetchone():
                state = "owners"
            else:
                state = "receiver"
        elif share["state"] == "receiver" and relation == "receiver":
            _audit(conn, actor, "share_yes" if yes else "share_no", share["id"], {"as": "receiver"})
            if not yes:
                state = "declined"
            elif share["kind"] == "see":
                state = "active"
            else:
                (_hand_over if share["kind"] == "hand" else _change_carer)(conn, registry, share, at, actor)
                state = "done"
        else:
            raise ShareError(NOT_WAITING)
        conn.execute(f"UPDATE {SHARES} SET state = ?, answered_at = ? WHERE id = ?", (state, at, share["id"]))
    return state


def stop(conn: sqlite3.Connection, share_id, uid: str) -> None:
    """Stop sharing, or take back an offer, at once: any one owner, or the receiver, with nobody else's yes."""
    with db.transaction(conn):
        share = _share(conn, share_id)
        relation = _relation(conn, share, uid) if share is not None else None
        if relation is None:
            raise ShareError(NO_SUCH_OFFER, 404)
        if share["state"] not in LIVE:
            raise ShareError(NOT_SHARED_NOW)
        at = _now()
        conn.execute(f"UPDATE {SHARES} SET state = 'stopped', stopped_at = ?, stopped_by = ? WHERE id = ?",
                     (at, ownership.USER + uid, share["id"]))
        _audit(conn, ownership.USER + uid, "share_stopped", share["id"], {"as": relation, "was": share["state"]})


def _stop_for(conn: sqlite3.Connection, pairs: list[tuple[str, int]], keep: int, at: str, actor: str,
              because: str) -> None:
    """Records whose owner just changed: stop showing them through any other share, and stop every other offer still
    waiting that holds them; the new owner never said yes to either (decision 0312)."""
    touched: set[int] = set()
    for table, rid in pairs:
        for (share_id,) in conn.execute(f"SELECT i.share_id FROM {ITEMS} i JOIN {SHARES} s ON s.id = i.share_id "
                                        f"WHERE i.table_name = ? AND i.record_id = ? AND i.stopped_at IS NULL "
                                        f"AND s.id != ? AND s.state IN ('owners', 'receiver', 'active')",
                                        (table, rid, keep)).fetchall():
            touched.add(share_id)
            conn.execute(f"UPDATE {ITEMS} SET stopped_at = ? WHERE share_id = ? AND table_name = ? AND record_id = ?",
                         (at, share_id, table, rid))
    for share_id in sorted(touched):
        state = conn.execute(f"SELECT state FROM {SHARES} WHERE id = ?", (share_id,)).fetchone()[0]
        left = conn.execute(f"SELECT 1 FROM {ITEMS} WHERE share_id = ? AND stopped_at IS NULL", (share_id,)).fetchone()
        if state in WAITING or not left:
            conn.execute(f"UPDATE {SHARES} SET state = 'stopped', stopped_at = ?, stopped_by = ? WHERE id = ?",
                         (at, actor, share_id))
            _audit(conn, actor, "share_stopped", share_id, {"because": because})


def _hand_over(conn: sqlite3.Connection, registry: dict, share: sqlite3.Row, at: str, actor: str) -> None:
    """Make the offer's records the receiver's (a child's, when they are about a child the receiver cares for)."""
    receiver = share["receiver"]
    pairs = [(r[0], r[1]) for r in conn.execute(f"SELECT table_name, record_id FROM {ITEMS} WHERE share_id = ? AND "
                                                f"stopped_at IS NULL ORDER BY table_name, record_id", (share["id"],))]
    for table, rid in pairs:
        info, row = registry.get(table), _row(conn, table, rid)
        person = ownership.about(conn, registry, info, row) if info is not None and row is not None else None
        owner = (ownership.CHILD + person if person and _carer(conn, person) == receiver
                 else ownership.USER + receiver)
        conn.execute(f"INSERT OR REPLACE INTO {ownership.OWNERS} (table_name, record_id, owner, how, at) "
                     f"VALUES (?, ?, ?, 'handed', ?)", (table, rid, owner, at))
    _audit(conn, actor, "share_handed", share["id"], {"records": len(pairs), "from": share["giver"], "to": receiver})
    _stop_for(conn, pairs, share["id"], at, actor, "handed_over")


def _change_carer(conn: sqlite3.Connection, registry: dict, share: sqlite3.Row, at: str, actor: str) -> None:
    """Name the receiver as the child's carer; the earlier carer no longer sees the child's records."""
    child = share["subject_gid"]
    conn.execute(f"UPDATE {CARERS} SET carer_uid = ?, named_at = ?, named_by = ? WHERE people_global_id = ?",
                 (share["receiver"], at, actor, child))
    pairs = [(r[0], r[1]) for r in conn.execute(f"SELECT table_name, record_id FROM {ownership.OWNERS} "
                                                f"WHERE owner = ?", (ownership.CHILD + child,))]
    _audit(conn, actor, "share_handed", share["id"], {"child": child, "from": share["giver"], "to": share["receiver"]})
    _stop_for(conn, pairs, share["id"], at, actor, "carer_changed")


# ----- what a person's page lists --------------------------------------------------------------------------------

def for_person(conn: sqlite3.Connection, uid: str) -> dict:
    """Everything one person's page lists: offers waiting for their yes, what they share (and their offers still
    waiting), what others share with them, and the history of all of these."""
    rows = conn.execute(f"SELECT * FROM {SHARES} WHERE receiver = ? OR id IN (SELECT share_id FROM {OWNERS} "
                        f"WHERE uid = ?) ORDER BY id", (uid, uid)).fetchall()
    found = {"waiting": [], "sharing": [], "offered": [], "with_me": [], "history": []}
    known = set()
    for share in rows:
        answers = {r[0]: r[1] for r in conn.execute(f"SELECT uid, answer FROM {OWNERS} WHERE share_id = ?",
                                                    (share["id"],))}
        relation = _relation(conn, share, uid)
        if relation is None:
            continue
        known.add(share["id"])
        entry = dict(share, answers=answers, relation=relation,
                     waits_for=[u for u, a in answers.items() if a is None])
        state = share["state"]
        if relation == "owner" and state == "owners" and answers.get(uid) is None:
            found["waiting"].append(entry)
        elif relation == "receiver" and state == "receiver":
            found["waiting"].append(entry)
        elif relation == "owner" and state in WAITING:
            found["offered"].append(entry)
        elif relation == "owner" and state == "active":
            found["sharing"].append(entry)
        elif relation == "receiver" and state == "active":
            found["with_me"].append(entry)
    if known:
        marks = ", ".join("?" for _ in known)
        found["history"] = [dict(r, after=json.loads(r["after"] or "{}")) for r in conn.execute(
            f"SELECT id, at, actor, action, record_id, after FROM core__audit WHERE table_name = ? AND record_id IN "
            f"({marks}) ORDER BY id DESC LIMIT 50", (SHARES, *sorted(known)))]
    return found


def counts(conn: sqlite3.Connection, share_id: int) -> dict[str, int]:
    """How many records of each list an offer holds now."""
    return {r[0]: r[1] for r in conn.execute(f"SELECT table_name, COUNT(*) FROM {ITEMS} WHERE share_id = ? AND "
                                             f"stopped_at IS NULL GROUP BY table_name ORDER BY table_name",
                                             (share_id,))}


def about_person(conn: sqlite3.Connection, registry: dict, share: dict) -> str | None:
    """The name of the household-wide record an offer is about, when it says (a person or a pet): everything about
    them, or one record about a child. Never the name of a record kept for one person."""
    owned = ownership.owned_names(registry)
    name, rid = share["table_name"], share["record_id"]
    if not name or rid is None or name not in registry:
        return None
    if share["scope"] == "subject" and name not in owned:
        row = _row(conn, name, rid)
        return str(row.get("name")) if row and row.get("name") else None
    if share["scope"] == "record" and PEOPLE in registry:
        row = _row(conn, name, rid)
        person = ownership.about(conn, registry, registry[name], row) if row else None
        if person and _carer(conn, person):
            found = conn.execute(f"SELECT name FROM main.{PEOPLE} WHERE global_id = ?", (person,)).fetchone()
            return found[0] if found else None
    return None


def shared_by(conn: sqlite3.Connection, name: str, record_id: int, uid: str) -> str | None:
    """Who shares this record with this person now (the earliest such share), by permanent ID."""
    row = conn.execute(f"SELECT s.giver FROM {SHARES} s JOIN {ITEMS} i ON i.share_id = s.id WHERE s.receiver = ? AND "
                       f"s.kind = 'see' AND s.state = 'active' AND i.table_name = ? AND i.record_id = ? AND "
                       f"i.stopped_at IS NULL ORDER BY s.id LIMIT 1", (uid, name, record_id)).fetchone()
    return row[0] if row else None


# ----- restore keeps the stricter of the copy and today -------------------------------------------------------

def snapshot(conn: sqlite3.Connection) -> list[dict]:
    """Every offer a data file holds, with its owners' answers and its records by permanent ID: what a restore
    compares. Sorted, so the same file gives the same answer twice."""
    if not _has_table(conn, SHARES):
        return []
    found = []
    for share in conn.execute(f"SELECT * FROM {SHARES} ORDER BY global_id"):
        entry = dict(share)
        entry["owners"] = [tuple(r) for r in conn.execute(f"SELECT uid, answer, at FROM {OWNERS} WHERE share_id = ? "
                                                          f"ORDER BY uid", (share["id"],))]
        entry["items"] = [tuple(r) for r in conn.execute(
            f"SELECT table_name, record_id, record_gid, stopped_at FROM {ITEMS} WHERE share_id = ? "
            f"ORDER BY table_name, record_id", (share["id"],))]
        found.append(entry)
    return found


def keep_stricter(conn: sqlite3.Connection, today: list[dict]) -> int:
    """In a prepared copy, keep the stricter of the copy's offers and today's (decision 0312, after 0307): a share is
    active only if it is active in both; one stopped today stays stopped; one only the copy or only today holds comes
    back stopped; every offer still waiting in either is dropped. Hand-overs and carers already follow today's
    (decision 0311). Returns how many shares were stopped or dropped."""
    if not _has_table(conn, SHARES):
        return 0
    copy = {s["global_id"]: s for s in snapshot(conn)}
    known = {s["global_id"] for s in today}
    kept, changed, at = [], [], _now()
    for share in today + [s for g, s in sorted(copy.items()) if g not in known]:
        other = copy.get(share["global_id"]) if share["global_id"] in known else None
        if share["state"] in WAITING:
            changed.append((share, "share_dropped"))
            continue
        share = dict(share)
        if share["state"] == "active" and (other is None or other["state"] != "active"):
            share.update(state="stopped", stopped_at=at, stopped_by=RESTORE_ACTOR)
            changed.append((share, "share_stopped"))
        elif share["state"] == "active":
            stopped = {(t, g or r) for t, r, g, s in other["items"] if s}
            share["items"] = [(t, r, g, s or (at if (t, g or r) in stopped else None)) for t, r, g, s in share["items"]]
        kept.append(share)
    with db.transaction(conn):
        conn.execute(f"DELETE FROM {ITEMS}")
        conn.execute(f"DELETE FROM {OWNERS}")
        conn.execute(f"DELETE FROM {SHARES}")
        used: set[int] = set()
        for share in kept:
            wanted = share["id"] if share["id"] not in used else None
            share_id = conn.execute(
                f"INSERT INTO {SHARES} (id, global_id, kind, scope, table_name, record_id, subject_gid, giver, "
                f"receiver, state, offered_at, answered_at, stopped_at, stopped_by) VALUES "
                f"(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (wanted, share["global_id"], share["kind"], share["scope"], share["table_name"], share["record_id"],
                 share["subject_gid"], share["giver"], share["receiver"], share["state"], share["offered_at"],
                 share["answered_at"], share["stopped_at"], share["stopped_by"])).lastrowid
            used.add(share_id)
            conn.executemany(f"INSERT INTO {OWNERS} (share_id, uid, answer, at) VALUES (?, ?, ?, ?)",
                             [(share_id, *o) for o in share["owners"]])
            for table, rid, gid, stopped_at in share["items"]:
                found = _find_again(conn, table, rid, gid)
                if found is not None:
                    conn.execute(f"INSERT OR IGNORE INTO {ITEMS} (share_id, table_name, record_id, record_gid, "
                                 f"stopped_at) VALUES (?, ?, ?, ?, ?)", (share_id, table, found, gid, stopped_at))
        for share, action in changed:
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, ?, ?, 0, NULL, ?)", (at, RESTORE_ACTOR, action, SHARES,
                                                             json.dumps({"share": share["global_id"],
                                                                         "kept": "stricter"}, sort_keys=True)))
    return len(changed)


def _find_again(conn: sqlite3.Connection, table: str, record_id: int, gid: str | None) -> int | None:
    """The record an offer held, in the prepared copy: by its permanent ID, or by its number when it has none."""
    if not ownership._NAME.match(table) or not _has_table(conn, table):
        return None
    if gid:
        if "global_id" not in _columns(conn, table):
            return None
        row = conn.execute(f"SELECT id FROM main.{table} WHERE global_id = ?", (gid,)).fetchone()
        return row[0] if row else None
    row = conn.execute(f"SELECT id FROM main.{table} WHERE id = ?", (record_id,)).fetchone()
    return row[0] if row else None
