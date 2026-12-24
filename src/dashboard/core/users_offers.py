"""Consent between people (decision 0383, reworked from 0312): a list handed to another person waits for that person's yes and stays where it is until then; and "Stop seeing" puts away what somebody shares with you."""
from __future__ import annotations

import json
import sqlite3

from dashboard.core import db, users, users_owners as owning, users_password

OFFERS, AWAY = "core__list_offers", "core__shares_put_away"
GONE = "That is not waiting any more. Nothing was changed."
NOT_SHARED = "That is not shared with you. Nothing was changed."


def _set_of(registry: dict, name) -> list[str] | None:
    return next((names for names in owning.sets(registry).values() if name in names), None)


def _line(conn, actor: str, names: list[str], owner, to_uid: str, state: str) -> None:
    owning._history(conn, actor, "list_offer", OFFERS, 0, None, {"lists": names, "owner": owner, "to": to_uid, "state": state})


# ----- handing a list over -------------------------------------------------------------------------------------------

def give(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, name, owner, password=None,
         actor: str = "person") -> str:
    """What the page does with the answer to "Who may see it?". Another person is asked first ("offered"); anything else
    holds at once ("changed" or "same"). The rules of `users_owners.set_owner` hold for both, the password too."""
    if owner[0] != owning.PERSON or owner[1] == viewer.uid:
        done = owning.set_owner(conn, registry, viewer, name, owner, password, actor)
        if done:
            with db.transaction(conn):
                conn.execute(f"DELETE FROM {OFFERS} WHERE list_name = ?", (done[0],))
        return "changed" if done else "same"
    names, now = owning.may_give(conn, registry, viewer, name, owner)
    if owner == now:
        return "same"
    if owning.sensitive(conn, registry, names):
        users_password.check(conn, viewer.uid, password)
    with db.transaction(conn):
        names, now = owning.may_give(conn, registry, viewer, name, owner)
        conn.execute(f"INSERT OR REPLACE INTO {OFFERS} (list_name, from_kind, from_uid, offered_by, to_uid, offered_at) "
                     "VALUES (?, ?, ?, ?, ?, ?)", (names[0], *now, viewer.uid, owner[1], owning._now()))
        _line(conn, actor, names, now, owner[1], "offered")
    return "offered"


def _holds(conn, registry: dict, row: dict) -> bool:
    """Whether an offer still means what it meant: the list belongs to whoever it did, the person who offered it still
    looks after it, and both are still here."""
    names, owner = _set_of(registry, row["list_name"]), (row["from_kind"], row["from_uid"])
    people = [users.get(conn, uid) for uid in (row["offered_by"], row["to_uid"])]
    return (names is not None and owning.owner_of(owning.owners(conn), names) == owner
            and all(p is not None and not p["disabled_at"] for p in people)
            and owning.decides(conn, owner, row["offered_by"]))


def waiting(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer) -> list[dict]:
    """The lists offered to `viewer`: {list, lists, by, at}. `registry` is every list; only names of lists are given, never
    a record or how many there are."""
    if viewer.uid is None:
        return []
    return [{"list": r["list_name"], "lists": _set_of(registry, r["list_name"]), "by": r["offered_by"], "at": r["offered_at"]}
            for r in conn.execute(f"SELECT * FROM {OFFERS} WHERE to_uid = ? ORDER BY offered_at, list_name", (viewer.uid,))
            if _holds(conn, registry, r)]


def offered(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer) -> dict[str, str]:
    """{first list: who it is offered to} of the lists the viewer looks after, that still wait."""
    return {r["list_name"]: r["to_uid"] for r in conn.execute(f"SELECT * FROM {OFFERS}")
            if owning.decides(conn, (r["from_kind"], r["from_uid"]), viewer.uid) and _holds(conn, registry, r)}


def _offer(conn, name) -> dict:
    row = conn.execute(f"SELECT * FROM {OFFERS} WHERE list_name = ?", (name,)).fetchone()
    if row is None:
        raise owning.OwnerError(GONE)
    return row


def answer(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, name, yes: bool, by,
           actor: str = "person") -> None:
    """The person it is offered to says yes, and the list is theirs, or no, and nothing changes. `by` is who the page
    said offers it, so a yes never answers a newer offer from somebody else."""
    with db.transaction(conn):
        row = _offer(conn, name)
        if viewer.uid is None or row["to_uid"] != viewer.uid or row["offered_by"] != by or not _holds(conn, registry, row):
            raise owning.OwnerError(GONE)
        names, now = _set_of(registry, name), (row["from_kind"], row["from_uid"])
        conn.execute(f"DELETE FROM {OFFERS} WHERE list_name = ?", (name,))
        if yes:
            owning.hand_over(conn, names, now, (owning.PERSON, viewer.uid), actor)
        else:
            _line(conn, actor, names, now, viewer.uid, "refused")


def take_back(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, name, actor: str = "person") -> None:
    """Whoever looks after the list takes the offer back before it is answered."""
    with db.transaction(conn):
        row = _offer(conn, name)
        now = (row["from_kind"], row["from_uid"])
        if not owning.decides(conn, now, viewer.uid):
            raise owning.OwnerError(GONE)
        conn.execute(f"DELETE FROM {OFFERS} WHERE list_name = ?", (name,))
        _line(conn, actor, _set_of(registry, name) or [name], now, row["to_uid"], "taken_back")


def history(conn: sqlite3.Connection, viewer: owning.Viewer, limit: int = 30) -> list[dict]:
    """The latest offers, refusals and take-backs that the viewer made, or that were made to them."""
    found, me = [], viewer.uid
    for r in conn.execute("SELECT at, actor, after FROM core__audit WHERE table_name = ? AND action = 'list_offer' "
                          "ORDER BY id DESC", (OFFERS,)):
        line = json.loads(r["after"])
        if me and (r["actor"] == users.ACTOR_PREFIX + me or line["to"] == me or tuple(line["owner"]) == (owning.PERSON, me)):
            found.append({"at": r["at"], "actor": r["actor"], **line})
            if len(found) == limit:
                break
    return found


# ----- Stop seeing ----------------------------------------------------------------------------------------------------

def put_away(conn: sqlite3.Connection, uid: str) -> set[tuple[str, str]]:
    """The (list, whose) pairs this person chose to stop seeing."""
    return {(r[0], r[1]) for r in conn.execute(f"SELECT list_name, shared_by FROM {AWAY} WHERE user_uid = ?", (uid,))}


def stop_seeing(conn: sqlite3.Connection, viewer: owning.Viewer, name: str, owner: str, away: bool = True,
                actor: str = "person") -> bool:
    """Put away one list somebody shares, or bring it back. Only for the person who asks: nothing changes for its owner or
    for anybody else. The page has checked that it is shared with them. One line in history."""
    if viewer.uid is None:
        raise owning.OwnerError(owning.NEEDS_SIGN_IN)
    with db.transaction(conn):
        key = (name, owner, viewer.uid)
        if away:
            done = conn.execute(f"INSERT OR IGNORE INTO {AWAY} (list_name, shared_by, user_uid, put_away_at) "
                                "VALUES (?, ?, ?, ?)", (*key, owning._now())).rowcount
        else:
            done = conn.execute(f"DELETE FROM {AWAY} WHERE list_name = ? AND shared_by = ? AND user_uid = ?", key).rowcount
        if done:
            owning._history(conn, actor, "share_put_away" if away else "share_seen_again", AWAY, 0, None,
                            {"list": name, "owner": owner, "user": viewer.uid})
    return bool(done)
