"""Who uses Dashboard Plus (decision 0309): the people who use the program, each with a role and an optional "This is me" link to People; nothing is enforced yet and the list never leaves this computer.

Stage 1 of per-person logins. A person who uses the program is not a People record: People describes everyone the
household knows (a child, the vet), while this list says who sits at the computer. There is no PIN, password or
hash here (decision 0141), nobody signs in, and everyone at this computer still sees everything, as before.

An existing household gets exactly one owner the first time it starts with this change (`ensure_owner`), named
from its only People record that lives here, otherwise "Me". A new household gets its first owner when the setup
wizard finishes, by the same rule. Each change is one line in core__audit (table core__users); nothing here writes
a sync change line, and the export, the helper API and sync never read this table.
"""
from __future__ import annotations

import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

from dashboard.core import db, fraud_guard, settings
from dashboard.errors import PlainError

TABLE = "core__users"
PEOPLE = "people__people"
ROLES = {"owner": "Owner", "member": "Member"}
NAME_MAX = 40
FIRST_NAME = "Me"  # the first owner's name when no single People record that lives here names them
ACTOR_PREFIX = "user:"
UID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
ACTOR = re.compile(rf"^{ACTOR_PREFIX}({UID})$")
# How history names a change made before anyone could sign in (actor "person"): never relabelled as one person.
BEFORE_SIGN_IN = "Someone using this computer (before sign-in)"
UNKNOWN_USER = "Someone who uses Dashboard Plus"  # a user:<uid> line whose person is not in this list

NAME_NEEDED = "Write a name, so nothing was changed."
NAME_TOO_LONG = f"A name can be up to {NAME_MAX} characters, so nothing was changed."
NAME_ONE_LINE = "A name must be one line, so nothing was changed."
LAST_OWNER = ("At least one owner must stay on, so this person was not turned off. Nothing was changed.")
NOT_FOUND = "That person is not in the list any more. Nothing was changed."
NO_PERSON = "That People record could not be found. Nothing was changed."
LINKED_ALREADY = "That People record is already linked to {name}. Nothing was changed."


class UserError(PlainError):
    """A change to the list of people who use Dashboard Plus was refused; nothing was changed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


def check_name(text) -> str:
    """A person's name as kept: trimmed, one line, 1 to 40 characters, and nothing decision 0141 refuses."""
    name = " ".join(text.split()) if isinstance(text, str) else ""
    if not name:
        raise UserError(NAME_NEEDED)
    if len(name) > NAME_MAX:
        raise UserError(NAME_TOO_LONG)
    if not name.isprintable():
        raise UserError(NAME_ONE_LINE)
    refusal = fraud_guard.check(name, None)
    if refusal:
        raise UserError(f"That {refusal} Nothing was changed.")
    return name


def listing(conn: sqlite3.Connection) -> list[dict]:
    """Everyone in the list, owners first, then by when they were added; turned-off people last."""
    if not _has_table(conn, TABLE):
        return []
    rows = conn.execute(f"SELECT * FROM {TABLE} ORDER BY disabled_at IS NOT NULL, role != 'owner', id").fetchall()
    return [dict(r) for r in rows]


def get(conn: sqlite3.Connection, uid: str) -> dict | None:
    row = conn.execute(f"SELECT * FROM {TABLE} WHERE uid = ?", (uid,)).fetchone()
    return dict(row) if row else None


def more_than_one(conn: sqlite3.Connection | None) -> bool:
    """True when Who uses Dashboard Plus lists two or more people (on or off); False with no connection or no list yet."""
    if conn is None:
        return False
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0] > 1
    except sqlite3.OperationalError:
        return False


def active_owners(conn: sqlite3.Connection) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {TABLE} WHERE role = 'owner' AND disabled_at IS NULL").fetchone()[0]


def _audit(conn, actor: str, action: str, user_id: int, before, after, at: str | None = None) -> None:
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (at or _now(), actor, action, TABLE, user_id,
                  None if before is None else json.dumps(before, sort_keys=True),
                  None if after is None else json.dumps(after, sort_keys=True)))


def _insert(conn, name: str, role: str, people_global_id: str | None, actor: str, action: str) -> dict:
    now = _now()
    uid = str(uuid.uuid4())
    cursor = conn.execute(f"INSERT INTO {TABLE} (uid, name, role, people_global_id, created_at) VALUES (?, ?, ?, ?, ?)",
                          (uid, name, role, people_global_id, now))
    _audit(conn, actor, action, cursor.lastrowid, None,
           {"uid": uid, "name": name, "role": role, "people_global_id": people_global_id}, now)
    return get(conn, uid)


def _people_columns(conn) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({PEOPLE})")}


def people_ready(conn: sqlite3.Connection) -> bool:
    """True when a People table with names, lives here and permanent IDs is in the data file."""
    return {"name", "lives_here", "global_id", "deleted_at"} <= _people_columns(conn)


def first_owner(conn: sqlite3.Connection) -> tuple[str, str | None]:
    """The first owner's name and People link: the only People record that lives here, otherwise "Me", unlinked."""
    if people_ready(conn):
        rows = conn.execute(f"SELECT name, global_id FROM {PEOPLE} WHERE deleted_at IS NULL AND lives_here = 1 "
                            f"ORDER BY id LIMIT 2").fetchall()
        if len(rows) == 1 and rows[0]["global_id"]:
            try:
                return check_name(rows[0]["name"]), rows[0]["global_id"]
            except UserError:
                pass  # a People name this list cannot keep as it is: "Me", renamed on the page
    return FIRST_NAME, None


def ensure_owner(conn: sqlite3.Connection, actor: str = "system") -> dict | None:
    """Give a household that finished setup its first owner, once. Returns the owner made, or None when the list
    already has anyone in it (on or off) or setup is not finished. Changes nothing else."""
    if not _has_table(conn, TABLE) or not settings.get(conn, "setup.done", False):
        return None
    with db.transaction(conn):
        if conn.execute(f"SELECT 1 FROM {TABLE} LIMIT 1").fetchone():
            return None
        name, link = first_owner(conn)
        return _insert(conn, name, "owner", link, actor, "user_first_owner")


def add(conn: sqlite3.Connection, name, actor: str = "person") -> dict:
    """Add a person who uses Dashboard Plus, as a member."""
    name = check_name(name)
    with db.transaction(conn):
        return _insert(conn, name, "member", None, actor, "user_added")


def _found(conn, uid: str) -> dict:
    user = get(conn, uid) if isinstance(uid, str) else None
    if user is None:
        raise UserError(NOT_FOUND)
    return user


def rename(conn: sqlite3.Connection, uid: str, name, actor: str = "person") -> bool:
    """Change a person's name. Returns False when it was already that name (nothing written)."""
    name = check_name(name)
    with db.transaction(conn):
        user = _found(conn, uid)
        if user["name"] == name:
            return False
        conn.execute(f"UPDATE {TABLE} SET name = ? WHERE id = ?", (name, user["id"]))
        _audit(conn, actor, "user_renamed", user["id"], {"name": user["name"]}, {"name": name})
    return True


def link_person(conn: sqlite3.Connection, uid: str, people_global_id: str | None, actor: str = "person") -> bool:
    """Set or clear the "This is me" link to a People record (by its permanent ID). One People record is linked to
    one person at most. Returns False when nothing changed."""
    people_global_id = people_global_id or None
    with db.transaction(conn):
        user = _found(conn, uid)
        if user["people_global_id"] == people_global_id:
            return False
        if people_global_id is not None:
            if not people_ready(conn) or not conn.execute(
                    f"SELECT 1 FROM {PEOPLE} WHERE global_id = ? AND deleted_at IS NULL", (people_global_id,)).fetchone():
                raise UserError(NO_PERSON)
            other = conn.execute(f"SELECT name FROM {TABLE} WHERE people_global_id = ? AND id != ?",
                                 (people_global_id, user["id"])).fetchone()
            if other:
                raise UserError(LINKED_ALREADY.format(name=other["name"]))
        conn.execute(f"UPDATE {TABLE} SET people_global_id = ? WHERE id = ?", (people_global_id, user["id"]))
        _audit(conn, actor, "user_linked", user["id"], {"people_global_id": user["people_global_id"]},
               {"people_global_id": people_global_id})
    return True


def turn_off(conn: sqlite3.Connection, uid: str, actor: str = "person") -> bool:
    """Turn a person off. Refused for the last owner who is on. Returns False when they were off already."""
    with db.transaction(conn):
        user = _found(conn, uid)
        if user["disabled_at"]:
            return False
        if user["role"] == "owner" and active_owners(conn) <= 1:
            raise UserError(LAST_OWNER)
        now = _now()
        conn.execute(f"UPDATE {TABLE} SET disabled_at = ? WHERE id = ?", (now, user["id"]))
        _audit(conn, actor, "user_off", user["id"], {"disabled_at": None}, {"disabled_at": now}, now)
    return True


def turn_on(conn: sqlite3.Connection, uid: str, actor: str = "person") -> bool:
    """Turn a person who was turned off back on. Returns False when they were on already."""
    with db.transaction(conn):
        user = _found(conn, uid)
        if not user["disabled_at"]:
            return False
        conn.execute(f"UPDATE {TABLE} SET disabled_at = NULL WHERE id = ?", (user["id"],))
        _audit(conn, actor, "user_on", user["id"], {"disabled_at": user["disabled_at"]}, {"disabled_at": None})
    return True


def history(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    """The latest changes to this list, newest first: when, who, what and which person."""
    rows = conn.execute("SELECT id, at, actor, action, record_id, before, after FROM core__audit WHERE table_name = ? "
                        "ORDER BY id DESC LIMIT ?", (TABLE, limit)).fetchall()
    return [dict(r, before=json.loads(r["before"]) if r["before"] else {},
                 after=json.loads(r["after"]) if r["after"] else {}) for r in rows]


def actor_name(conn: sqlite3.Connection | None, actor: str) -> str | None:
    """The name for a history line's `user:<uid>`, or None when the actor is not a person in this list."""
    match = ACTOR.match(actor or "")
    if not match:
        return None
    if conn is None:
        return UNKNOWN_USER
    try:  # every name read once per page, however many lines name a person (decision 0310)
        names = db.kept_read(conn, ("user_names",),
                             lambda: {r[0]: r[1] for r in conn.execute(f"SELECT uid, name FROM {TABLE}")})
    except sqlite3.OperationalError:
        return UNKNOWN_USER
    return names.get(match.group(1), UNKNOWN_USER)


# ----- restore keeps the stricter answer (decision 0309, after 0307) -------------------------------------------

def states(conn: sqlite3.Connection) -> dict:
    """{uid: {"id", "disabled_at"}} for everyone in the list: what a restore compares."""
    if not _has_table(conn, TABLE):
        return {}
    return {r["uid"]: {"id": r["id"], "disabled_at": r["disabled_at"]}
            for r in conn.execute(f"SELECT uid, id, disabled_at FROM {TABLE}")}


def keep_turned_off(conn: sqlite3.Connection, today: dict, watched: set | None, actor: str) -> int:
    """In a prepared copy, turn off everyone who is on in it but turned off in today's records (`today` from
    `states`), each with a history line. `watched` limits it to some people (by uid) on Undo. Returns how many."""
    kept = 0
    with db.transaction(conn):
        for uid, now_state in sorted(today.items()):
            if watched is not None and uid not in watched:
                continue
            row = conn.execute(f"SELECT id, role, disabled_at FROM {TABLE} WHERE uid = ?", (uid,)).fetchone()
            if row is None or row["disabled_at"] or not now_state["disabled_at"]:
                continue
            if row["role"] == "owner" and active_owners(conn) <= 1:
                continue  # at least one owner always stays on; stage 1 has no way to reach this (one owner, never off)
            conn.execute(f"UPDATE {TABLE} SET disabled_at = ? WHERE id = ?", (now_state["disabled_at"], row["id"]))
            _audit(conn, actor, "user_off_kept", row["id"], {"disabled_at": None},
                   {"disabled_at": now_state["disabled_at"]})
            kept += 1
    return kept
