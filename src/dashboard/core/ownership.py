"""Whose records are whose (decision 0311): each record of a health, private or Money list has one owner kept beside it, and while sign-in is on a signed-in person sees only their own records and those of a child they care for.

Stage 3 of per-person logins. Every other list stays household-wide. Ownership is kept in its own table
(`core__record_owners`), never in the household's records, so nothing a household saved changes and a backup made
before this step still restores. An upgraded household's records all go to its first owner (the person who used the
computer before), so nobody loses access and nobody new gains it.

Hiding works on one page's own connection only, and only while sign-in is on and someone is signed in: each owned
list is covered by a temporary view of the same name that holds only the records this person may see. Every page,
search, card, calendar, chart, count and export reads through it, so nothing has to remember to hide a record; the
program's own writes name the real list (`main.`), so they are unchanged. A helper, sync and the export of a page
nobody signed in to never meet these views (decision 0311 leaves them to stage 5).
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timezone

from dashboard.core import db
from dashboard.core.schema import table_name, target_table
from dashboard.errors import PlainError

OWNERS = "core__record_owners"
CARERS = "core__carers"
USERS = "core__users"
PEOPLE = "people__people"
USER, CHILD = "user:", "child:"
SHARES, SHARE_ITEMS, SHARE_OWNERS = "core__shares", "core__share_items", "core__share_owners"  # decision 0312
# The Money tables a ledger names that belong to one person; its category changes and tags stay household-wide:
# they are the household's shared words, never an amount, an account or a payee (decision 0311).
LEDGER_OWNED = ("accounts", "transfers", "layouts", "budgets", "money_back")
CANNOT_SEE = "a record you cannot see"
CHILD_YEARS = 18
_OWNER = re.compile(r"^(user|child):[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_NAME = re.compile(r"^[a-z0-9_]+$")

CARER_SET = ("{child} already has a carer: {carer}. Changing it is a hand-over: {carer} offers it on Sharing between "
             "people, and the new carer says yes. Nothing was changed.")
NOT_A_CHILD = "That People record is not a child here. Nothing was changed."
NO_CARER = "That person is not in the list or is turned off. Nothing was changed."


class OwnershipError(PlainError):
    """A carer could not be named; nothing was changed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _has_table(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


# ----- which lists belong to one person ---------------------------------------------------------------------

def owned_names(registry: dict) -> set[str]:
    """Every health list, private list and Money list among these tables, by real table name."""
    names = set()
    for name, info in registry.items():
        table = info.table
        if table.health or table.private:
            names.add(name)
        if table.ledger:
            names.add(name)
            for key in LEDGER_OWNED:
                other = table.ledger.get(key)
                if isinstance(other, str) and other:
                    names.add(table_name(info.module.name, other))
    return {n for n in names if n in registry}


def is_owned(registry: dict, name: str) -> bool:
    return name in owned_names(registry)


def first_owner(conn: sqlite3.Connection) -> str | None:
    """The household's first owner by permanent ID: the earliest owner in Who uses Dashboard Plus, on or off."""
    try:
        row = conn.execute(f"SELECT uid FROM {USERS} WHERE role = 'owner' ORDER BY id LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return None
    return row[0] if row else None


# ----- an upgraded household, and records found without an owner ---------------------------------------------

def settle(conn: sqlite3.Connection, registry: dict) -> int:
    """Give every record of an owned list that has no owner yet to the household's first owner. The first time (the
    upgrade) that is every record; later only records made while nobody was listed. Re-running finds nothing to do.
    The household's records are never changed. Returns how many owners were written."""
    if not _has_table(conn, OWNERS):
        return 0
    first = first_owner(conn)
    if first is None:
        return 0
    how = "filled" if conn.execute(f"SELECT 1 FROM {OWNERS} LIMIT 1").fetchone() else "upgrade"
    written, at = 0, _now()
    with db.transaction(conn):
        for name in sorted(owned_names(registry)):
            if not _NAME.match(name) or not _has_table(conn, name):
                continue
            written += conn.execute(
                f"INSERT INTO {OWNERS} (table_name, record_id, owner, how, at) SELECT ?, id, ?, ?, ? FROM main.{name} "
                f"WHERE id NOT IN (SELECT record_id FROM {OWNERS} WHERE table_name = ?)",
                (name, USER + first, how, at, name)).rowcount
    return written


# ----- a new record's owner ---------------------------------------------------------------------------------

def _people_link(info, registry: dict):
    """The first link to People in a table (a required one first): who its records are about."""
    links = [c for c in info.table.columns.values()
             if c.type == "link" and not c.optional and c.to and target_table(info.module.name, c) == PEOPLE]
    links.sort(key=lambda c: not c.required)
    return links[0] if links else None


def about(conn: sqlite3.Connection, registry: dict, info, values: dict) -> str | None:
    """The People permanent ID a new record is about, if its own fields say: a link to People, or one step on, a
    link to a record (such as a pet) whose own first People link names its person (the pet's owner)."""
    if PEOPLE not in registry:
        return None
    column = _people_link(info, registry)
    if column is not None:
        value = values.get(column.name)
        if value in (None, ""):
            return None
        row = conn.execute(f"SELECT global_id FROM {PEOPLE} WHERE id = ?", (int(value),)).fetchone()
        return row[0] if row else None
    owned = owned_names(registry)
    for column in info.table.columns.values():
        if column.type != "link" or column.optional or not column.to:
            continue
        target = registry.get(target_table(info.module.name, column))
        value = values.get(column.name)
        if target is None or target.name in owned or value in (None, ""):
            continue
        hop = _people_link(target, registry)
        if hop is None:
            continue
        row = conn.execute(f"SELECT p.global_id FROM {target.name} x JOIN {PEOPLE} p ON p.id = x.{hop.name} "
                           f"WHERE x.id = ?", (int(value),)).fetchone()
        if row:
            return row[0]
    return None


def _linked_owned(registry: dict, info, values: dict, owned: set[str]) -> tuple[str, int] | None:
    """The record in an owned list that a new record must link to (a dose's medicine, a transaction's account)."""
    for column in info.table.columns.values():
        if column.type != "link" or column.optional or not column.to:
            continue
        target = target_table(info.module.name, column)
        value = values.get(column.name)
        if target in owned and value not in (None, ""):
            return target, int(value)
    return None


def owner_for_new(conn: sqlite3.Connection, registry: dict, info, values: dict, creator: str | None) -> str | None:
    """Who owns a record about to be made in an owned list (decision 0311), in this order:
    1. a record it links to in an owned list (a dose's medicine, a transaction's account): the same owner;
    2. it is about a child who has a carer, and nobody is signed in or the carer made it: the child, so the carer
       sees it (a record someone else makes about the child stays theirs: its owner can hand it over on Sharing
       between people, decision 0312);
    3. someone is signed in: the person who made it, so nobody ever makes a record they cannot see;
    4. it is about a person who uses Dashboard Plus ("This is me"): that person;
    5. otherwise the household's first owner. None when nobody is listed yet (filled in at the next start)."""
    linked = _linked_owned(registry, info, values, owned_names(registry))
    if linked:
        row = conn.execute(f"SELECT owner FROM {OWNERS} WHERE table_name = ? AND record_id = ?", linked).fetchone()
        if row:
            return row[0]
    return _owner_otherwise(conn, registry, info, values, creator)


def _owner_otherwise(conn: sqlite3.Connection, registry: dict, info, values: dict, creator: str | None) -> str | None:
    """Rules 2 to 5 of `owner_for_new`."""
    person = about(conn, registry, info, values)
    carer = conn.execute(f"SELECT carer_uid FROM {CARERS} WHERE people_global_id = ?", (person,)).fetchone() \
        if person else None
    if carer and (not creator or carer[0] == creator):
        return CHILD + person
    if creator:
        return USER + creator
    if person:
        row = conn.execute(f"SELECT uid FROM {USERS} WHERE people_global_id = ?", (person,)).fetchone()
        if row:
            return USER + row[0]
    first = first_owner(conn)
    return USER + first if first else None


def keep_new(conn: sqlite3.Connection, registry: dict, info, record_id: int, values: dict,
             dry: bool = False) -> None:
    """Write a new record's owner beside it (inside the caller's transaction). Nothing for a household-wide list,
    and nothing in a dry run (rolled back) unless this page hides records, where the new record must stay readable.
    A record that follows an owned record it links to takes one question; never a look-up to see if the table is
    there (a household from before 0026 has none until start-up makes it, and then nothing is written)."""
    owned = owned_names(registry)
    if info.name not in owned or (dry and not hiding(conn)):
        return
    at = _now()
    try:
        linked = _linked_owned(registry, info, values, owned)
        if linked:
            written = conn.execute(
                f"INSERT OR REPLACE INTO {OWNERS} (table_name, record_id, owner, how, at) "
                f"SELECT ?, ?, owner, 'created', ? FROM {OWNERS} WHERE table_name = ? AND record_id = ?",
                (info.name, record_id, at, *linked)).rowcount
            if written:
                return
        owner = _owner_otherwise(conn, registry, info, values, creator(conn))
        if owner is None:
            return
        conn.execute(f"INSERT OR REPLACE INTO {OWNERS} (table_name, record_id, owner, how, at) "
                     f"VALUES (?, ?, ?, 'created', ?)", (info.name, record_id, owner, at))
    except sqlite3.OperationalError as error:
        if "no such table" not in str(error):
            raise  # otherwise the owners list is made at the next start, which then fills this record in


def see_only_ids(conn: sqlite3.Connection, name: str) -> set[int]:
    """The records of one list this person sees only because they are shared with them (decision 0312), in one
    question; empty at once when nothing of this list is shared with them."""
    held = _held(conn)
    if not held or not held[2] or not held[2]["shared"].get(name) or not _NAME.match(name):
        return set()
    mine = _literal(held[2]["owners"])
    numbers = ", ".join(str(int(n)) for n in held[2]["shared"][name])
    owned = (f"o.owner IS NOT NULL AND o.owner IN ({mine})" if not held[2]["first"]
             else f"(o.owner IS NULL OR o.owner IN ({mine}))")
    return {r[0] for r in conn.execute(
        f"SELECT i.record_id FROM main.{SHARE_ITEMS} i LEFT JOIN main.{OWNERS} o ON o.table_name = i.table_name AND "
        f"o.record_id = i.record_id WHERE i.table_name = ? AND i.stopped_at IS NULL AND i.share_id IN ({numbers}) "
        f"AND NOT ({owned})", (name,))}


def links_to_shared(conn: sqlite3.Connection, registry: dict, info, values: dict) -> str | None:
    """The link column of a new record that points at a record this person only sees because it is shared with them
    (decision 0312: nothing can be added to it), or None. No question unless this page hides records."""
    if not hiding(conn):
        return None
    owned = owned_names(registry)
    for column in info.table.columns.values():
        if column.type != "link" or column.optional or not column.to:
            continue
        target = target_table(info.module.name, column)
        value = values.get(column.name)
        if target in owned and value not in (None, "") and not can_change(conn, target, int(value)):
            return column.name
    return None


def owner_of(conn: sqlite3.Connection, name: str, record_id: int) -> str | None:
    row = conn.execute(f"SELECT owner FROM {OWNERS} WHERE table_name = ? AND record_id = ?", (name, record_id)).fetchone()
    return row[0] if row else None


# ----- one page's connection: who made it, and what it hides ------------------------------------------------

# By connection, like db's kept reads: (connection, signed-in uid, what it hides or None).
_pages: dict[int, tuple[sqlite3.Connection, str, dict | None]] = {}


def _held(conn: sqlite3.Connection):
    held = _pages.get(id(conn))
    return held if held is not None and held[0] is conn else None


def attach(conn: sqlite3.Connection, uid: str) -> None:
    """Remember who is signed in on this connection, so a record they make is theirs. Hides nothing."""
    if _held(conn) is None:
        _pages[id(conn)] = (conn, uid, None)


def creator(conn: sqlite3.Connection) -> str | None:
    held = _held(conn)
    return held[1] if held else None


def forget(conn: sqlite3.Connection) -> None:
    _pages.pop(id(conn), None)


def seen_by(conn: sqlite3.Connection, uid: str) -> tuple[list[str], str | None]:
    """The owners whose records this person sees (themselves, and each child they care for), and the household's
    first owner, in one question."""
    owners, first, _, _ = _seen_rows(conn, uid)
    return owners, first


def _seen_rows(conn: sqlite3.Connection, uid: str) -> tuple[list[str], str | None, dict[str, list[int]], int]:
    """In one question: the owners this person sees, the household's first owner, what others share with them now
    ({list: [share numbers]}, decision 0312) and how many offers wait for their yes."""
    common = (f"SELECT 'child:' || people_global_id FROM {CARERS} WHERE carer_uid = ? UNION ALL "
              f"SELECT 'first:' || uid FROM (SELECT uid FROM {USERS} WHERE role = 'owner' ORDER BY id LIMIT 1)")
    try:
        rows = conn.execute(
            common + f" UNION ALL SELECT 'share:' || s.id || ':' || i.table_name FROM {SHARES} s "
            f"JOIN {SHARE_ITEMS} i ON i.share_id = s.id WHERE s.receiver = ? AND s.kind = 'see' AND s.state = 'active' "
            f"AND i.stopped_at IS NULL GROUP BY s.id, i.table_name UNION ALL "
            f"SELECT 'wait:' || COUNT(*) FROM {SHARES} s WHERE (s.state = 'receiver' AND s.receiver = ?) OR "
            f"(s.state = 'owners' AND EXISTS (SELECT 1 FROM {SHARE_OWNERS} o WHERE o.share_id = s.id AND o.uid = ? "
            f"AND o.answer IS NULL))", (uid, uid, uid, uid)).fetchall()
    except sqlite3.OperationalError as error:
        if "no such table" not in str(error):
            raise
        rows = conn.execute(common, (uid,)).fetchall()  # a file from before decision 0312: nothing is shared yet
    first = next((r[0][6:] for r in rows if r[0].startswith("first:")), None)
    owners = [USER + uid] + sorted(r[0] for r in rows if r[0].startswith(CHILD))
    shared: dict[str, list[int]] = {}
    waiting = 0
    for (text,) in rows:
        if text.startswith("share:"):
            number, _, name = text[6:].partition(":")
            if number.isdecimal() and _NAME.match(name):
                shared.setdefault(name, []).append(int(number))
        elif text.startswith("wait:") and text[5:].isdecimal():
            waiting = int(text[5:])
    return [o for o in owners if _OWNER.match(o)], first, shared, waiting


def _literal(owners: list[str]) -> str:
    return ", ".join(f"'{o}'" for o in owners)


def hide(conn: sqlite3.Connection, registry: dict, uid: str, with_shares: bool = True) -> None:
    """Cover every owned list on this connection with a temporary view of the same name that holds only what this
    person may see: their own, a child's they care for, and what others share with them now (decision 0312; left out
    with `with_shares=False`, as for an export they did not tick it for). One question for all of that, then one per
    owned list in use; never one per record. The household's first owner also sees any record that has no owner
    written yet (none after start-up)."""
    held = _held(conn)
    if held is not None and held[2] is not None:
        return
    owners, first, shared, waiting = _seen_rows(conn, uid)
    if not with_shares:
        shared = {}
    hidden = _make_views(conn, registry, owners, uid == first, shared)
    _pages[id(conn)] = (conn, uid, {"tables": frozenset(hidden), "owners": owners, "first": uid == first,
                                    "shared": shared, "waiting": waiting})


def _shared_where(name: str, shares: list[int] | None) -> str:
    if not shares:
        return ""
    numbers = ", ".join(str(int(n)) for n in shares)
    return (f" OR id IN (SELECT record_id FROM main.{SHARE_ITEMS} WHERE table_name = '{name}' AND stopped_at IS NULL "
            f"AND share_id IN ({numbers}))")


def _make_views(conn: sqlite3.Connection, registry: dict, owners: list[str], first: bool,
                shared: dict[str, list[int]], only: set[str] | None = None) -> list[str]:
    """One temporary view per owned list (or per list in `only`); returns the lists covered."""
    literal = _literal(owners)
    made = []
    for name in sorted(owned_names(registry)):
        if not _NAME.match(name) or (only is not None and name not in only):
            continue
        if first:
            where = (f"id NOT IN (SELECT record_id FROM main.{OWNERS} WHERE table_name = '{name}' "
                     f"AND owner NOT IN ({literal}))")
        else:
            where = f"id IN (SELECT record_id FROM main.{OWNERS} WHERE table_name = '{name}' AND owner IN ({literal}))"
        try:
            conn.execute(f"CREATE TEMP VIEW IF NOT EXISTS {name} AS SELECT * FROM main.{name} "
                         f"WHERE {where}{_shared_where(name, shared.get(name))}")
        except sqlite3.OperationalError:
            continue  # a list whose module has not made its table: nothing to hide
        made.append(name)
    return made


def without_shares(conn: sqlite3.Connection, registry: dict) -> None:
    """Hide again what others share with this person, on this connection only (decision 0312: an export holds it
    only when they tick for it). Nothing changes when nothing is hidden or nothing is shared with them."""
    held = _held(conn)
    if not held or not held[2] or not held[2]["shared"]:
        return
    names = {n for n in held[2]["shared"] if _NAME.match(n)}
    for name in names:
        conn.execute(f"DROP VIEW IF EXISTS temp.{name}")
    _make_views(conn, registry, held[2]["owners"], held[2]["first"], {}, only=names)
    _pages[id(conn)] = (conn, held[1], dict(held[2], shared={}))


def waiting(conn: sqlite3.Connection | None) -> int:
    """How many offers wait for this person's yes (decision 0312), read with whom they see; no question of its own."""
    held = _held(conn) if conn is not None else None
    return held[2]["waiting"] if held and held[2] else 0


def shared_with_me(conn: sqlite3.Connection) -> bool:
    held = _held(conn)
    return bool(held and held[2] and held[2]["shared"])


def can_change(conn: sqlite3.Connection, name: str, record_id: int) -> bool:
    """False for a record this person sees only because someone shares it with them (decision 0312: to see, never
    to change). One question, asked only for a list this page hides; True at once everywhere else."""
    if not hides(conn, name):
        return True
    held = _held(conn)[2]
    if not held["shared"].get(name):
        return True
    row = conn.execute(f"SELECT owner FROM main.{OWNERS} WHERE table_name = ? AND record_id = ?",
                       (name, record_id)).fetchone()
    if row is None:
        return held["first"]
    return row[0] in held["owners"]


def hides(conn: sqlite3.Connection, name: str) -> bool:
    """True when this connection hides some records of this list from the person signed in."""
    held = _held(conn)
    return bool(held and held[2] and name in held[2]["tables"])


def hiding(conn: sqlite3.Connection) -> bool:
    held = _held(conn)
    return bool(held and held[2])


def visible_expr(conn: sqlite3.Connection, table_col: str = "table_name", id_col: str = "record_id",
                 own_only: bool = False) -> str | None:
    """An SQL condition true for a line about a record this person can see (or a line about no owned record), or None
    when nothing is hidden on this connection. One condition inside the same question, never a question per line.
    `own_only` leaves out what others only share with them (decision 0312), for a change such as Tidy or Review."""
    held = _held(conn)
    if not held or not held[2] or not held[2]["tables"]:
        return None
    literal = _literal(held[2]["owners"])
    shared = {} if own_only else held[2]["shared"]
    also = ""
    if shared:
        numbers = ", ".join(str(int(n)) for ids in shared.values() for n in ids)
        also = (f" OR EXISTS (SELECT 1 FROM main.{SHARE_ITEMS} si WHERE si.table_name = {table_col} AND "
                f"si.record_id = {id_col} AND si.stopped_at IS NULL AND si.share_id IN ({numbers}))")
    if held[2]["first"]:
        return (f"(NOT EXISTS (SELECT 1 FROM main.{OWNERS} o WHERE o.table_name = {table_col} "
                f"AND o.record_id = {id_col} AND o.owner NOT IN ({literal})){also})")
    tables = ", ".join(f"'{t}'" for t in sorted(held[2]["tables"]))
    return (f"({table_col} NOT IN ({tables}) OR EXISTS (SELECT 1 FROM main.{OWNERS} o WHERE "
            f"o.table_name = {table_col} AND o.record_id = {id_col} AND o.owner IN ({literal})){also})")


def history_filter(conn: sqlite3.Connection, table_col: str = "table_name", id_col: str = "record_id",
                   own_only: bool = False) -> str:
    """`visible_expr` as " AND <condition>", to leave out history lines of records this person cannot see; empty
    when nothing is hidden."""
    expr = visible_expr(conn, table_col, id_col, own_only)
    return f" AND {expr}" if expr else ""


# ----- children and their carer ------------------------------------------------------------------------------

def _is_child(row, today: date) -> bool:
    if (row["relationship"] or "") == "child":
        return True
    try:
        born = date.fromisoformat(str(row["birthday"])[:10]) if row["birthday"] else None
    except ValueError:
        return False
    if born is None or born > today:
        return False
    years = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return years < CHILD_YEARS


def children(conn: sqlite3.Connection, today: date | None = None) -> list[dict]:
    """People records that are children here: relationship "child", or a birthday under 18 years ago; never one that
    is a person who uses Dashboard Plus. Each with its carer, if one is named."""
    if not _has_table(conn, PEOPLE) or not _has_table(conn, CARERS):
        return []
    columns = {r[1] for r in conn.execute(f"PRAGMA table_info({PEOPLE})")}
    if not {"relationship", "birthday", "global_id"} <= columns:
        return []
    today = today or date.today()
    carers = {r[0]: r for r in conn.execute(f"SELECT c.people_global_id, c.carer_uid, c.named_at, u.name, u.disabled_at "
                                            f"FROM {CARERS} c LEFT JOIN {USERS} u ON u.uid = c.carer_uid")}
    users = {r[0] for r in conn.execute(f"SELECT people_global_id FROM {USERS} WHERE people_global_id IS NOT NULL")}
    found = []
    for row in conn.execute(f"SELECT id, name, relationship, birthday, global_id FROM main.{PEOPLE} "
                            f"WHERE deleted_at IS NULL ORDER BY name COLLATE NOCASE, id"):
        if not row["global_id"] or row["global_id"] in users or not _is_child(row, today):
            continue
        carer = carers.get(row["global_id"])
        found.append({"global_id": row["global_id"], "name": row["name"],
                      "carer_uid": carer["carer_uid"] if carer else None,
                      "carer_name": carer["name"] if carer else None,
                      "named_at": carer["named_at"] if carer else None})
    return found


def name_carer(conn: sqlite3.Connection, people_global_id: str, carer_uid: str, actor: str = "person") -> dict:
    """Name the one person who cares for a child, once. Records about the child made from now on are the child's,
    and only the carer sees them; records made before stay with whoever owns them. Changing the carer is a hand-over
    between adults with the new carer's yes (decision 0312, `share_people`)."""
    with db.transaction(conn):
        child = next((c for c in children(conn) if c["global_id"] == people_global_id), None)
        if child is None:
            raise OwnershipError(NOT_A_CHILD)
        if child["carer_uid"]:
            raise OwnershipError(CARER_SET.format(child=child["name"], carer=child["carer_name"] or "someone"))
        carer = conn.execute(f"SELECT uid, name FROM {USERS} WHERE uid = ? AND disabled_at IS NULL",
                             (carer_uid if isinstance(carer_uid, str) else "",)).fetchone()
        if carer is None:
            raise OwnershipError(NO_CARER)
        now = _now()
        conn.execute(f"INSERT INTO {CARERS} (people_global_id, carer_uid, named_at, named_by) VALUES (?, ?, ?, ?)",
                     (people_global_id, carer["uid"], now, actor))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, ?, 'carer_named', ?, 0, NULL, ?)",
                     (now, actor, CARERS, json.dumps({"people_global_id": people_global_id, "carer_uid": carer["uid"]},
                                                     sort_keys=True)))
    return {"child": child["name"], "carer": carer["name"]}


# ----- counts for the page, and what a restore keeps ----------------------------------------------------------

def counts(conn: sqlite3.Connection) -> dict[str, int]:
    """How many records each owner has, by owner key: shown to nobody but in tests and the decision's checks."""
    if not _has_table(conn, OWNERS):
        return {}
    return {r[0]: r[1] for r in conn.execute(f"SELECT owner, COUNT(*) FROM {OWNERS} GROUP BY owner")}


def by_permanent_id(conn: sqlite3.Connection, registry: dict) -> dict:
    """{(table, permanent ID): owner} for every owned record: what a restore compares with the copy."""
    found = {}
    if not _has_table(conn, OWNERS):
        return found
    for name in sorted(owned_names(registry)):
        if not _NAME.match(name) or not _has_table(conn, name):
            continue
        columns = {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}
        if "global_id" not in columns:
            continue
        for gid, owner in conn.execute(f"SELECT t.global_id, o.owner FROM main.{name} t JOIN {OWNERS} o "
                                       f"ON o.table_name = ? AND o.record_id = t.id", (name,)):
            if gid:
                found[(name, gid)] = owner
    return found


def carer_rows(conn: sqlite3.Connection) -> list[tuple]:
    if not _has_table(conn, CARERS):
        return []
    return [tuple(r) for r in conn.execute(f"SELECT people_global_id, carer_uid, named_at, named_by FROM {CARERS}")]


def keep_today(conn: sqlite3.Connection, registry: dict, today: dict, carers: list[tuple]) -> int:
    """In a prepared copy, keep today's owner for every record both hold (matched by permanent ID), and today's
    carers in place of the copy's: a restore never moves a record to another person or names another carer
    (decision 0311, after 0307). Records only the copy holds keep the copy's owner. Returns how many owners changed."""
    if not _has_table(conn, OWNERS):
        return 0
    changed = 0
    copy = by_permanent_id(conn, registry)
    with db.transaction(conn):
        for (name, gid), owner in sorted(today.items()):
            if copy.get((name, gid)) not in (None, owner):
                row = conn.execute(f"SELECT id FROM main.{name} WHERE global_id = ?", (gid,)).fetchone()
                if row:
                    conn.execute(f"UPDATE {OWNERS} SET owner = ? WHERE table_name = ? AND record_id = ?",
                                 (owner, name, row[0]))
                    changed += 1
        if _has_table(conn, CARERS):
            conn.execute(f"DELETE FROM {CARERS}")
            conn.executemany(f"INSERT INTO {CARERS} (people_global_id, carer_uid, named_at, named_by) "
                             f"VALUES (?, ?, ?, ?)", carers)
    return changed
