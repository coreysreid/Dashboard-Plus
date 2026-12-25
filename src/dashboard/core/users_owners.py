"""Whose records these are (decision 0375): each list belongs to the household, one person or a named group; the one place that says which lists a person may see, and the groups, their members and their leaders."""
from __future__ import annotations

import json
import sqlite3
import uuid
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timezone

from dashboard.core import connections, db, users, users_password
from dashboard.core.schema import table_name, target_table
from dashboard.errors import PlainError

GROUPS, MEMBERS, OWNERS = "core__groups", "core__group_members", "core__list_owners"
OFFERS, AWAY = "core__list_offers", "core__shares_put_away"  # what waits for a yes, and Stop seeing (0383, users_offers)
SHARES = "core__list_shares"  # details of a list its owner lets others read (decision 0378, users_shares)
HOUSEHOLD = "household"  # the uid of the one group that holds everyone who uses Dashboard Plus
PERSON, GROUP = "person", "group"
LEADER, MEMBER = "leader", "member"
ROLES = {LEADER: "Leader", MEMBER: "Member"}
# Rules of a list that need its other lists beside it: they are one thing to a household, so they have one owner.
_AS_ONE = ("actions", "adjusts", "bars", "calendar", "compare", "ledger", "on_order", "plan", "takes_from", "total",
           "unit_change")

NEEDS_SIGN_IN = ("Dashboard Plus has to know who you are for this. Turn on Sign-in first. Nothing was changed.")
NOT_YOURS = "Only {who} can change who sees that list. Nothing was changed."
NOT_A_CHOICE = "Choose who the list belongs to from the choices shown. Nothing was changed."
NO_LIST = "That list could not be found. Nothing was changed."
NO_GROUP = "That group could not be found. Nothing was changed."
LEADERS_ONLY = "Only a leader of the group can do that. Nothing was changed."
NAME_TAKEN = "There is a group with that name already. Nothing was changed."
NO_PERSON = "That person is not in Who uses Dashboard Plus, or is turned off. Nothing was changed."
IN_ALREADY = "{name} is in that group already. Nothing was changed."
NOT_IN = "That person is not in the group. Nothing was changed."
LAST_LEADER = "A group needs a leader. Make somebody else a leader first. Nothing was changed."


class OwnerError(PlainError):
    """A change to an owner or a group was refused; nothing was changed."""


@dataclass(frozen=True)
class Viewer:
    """Who is looking: a person by uid, or nobody in particular (sign-in is off, or a connection that is the
    household's own), who sees what belongs to the whole household and nothing else."""
    uid: str | None = None


EVERYONE = Viewer()


class Seen(dict):
    """The lists a viewer may see. `every` is all of them, for the program's own rules when a record is deleted or
    changed (a link from a list the viewer cannot see still counts); nothing from it is ever shown."""

    def __init__(self, lists, every):
        super().__init__(lists)
        self.every = every


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ----- which lists go together --------------------------------------------------------------------------------------

def _words(value):
    """Every text inside a list's checked rules."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, inner in value.items():
            yield from _words(key)
            yield from _words(inner)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for inner in value:
            yield from _words(inner)


def _named(info, registry: dict, rules) -> set[str]:
    """The other lists a list's `rules` name: by their own name in the same part, or by their full name."""
    found = set()
    for rule in rules:
        for word in _words(getattr(info.table, rule)):
            for name in (word, table_name(info.module.name, word), word.replace(".", "__")):
                if name in registry and name != info.name:
                    found.add(name)
    return found


def sets(registry: dict) -> dict[str, list[str]]:
    """{the first list's name: every list of the set}. Lists of one part that only work together (an item, its batches
    and its stock in and out; all of Money) have one owner. Most sets are one list."""
    lead = {name: name for name in registry}

    def top(name: str) -> str:
        while lead[name] != name:
            name = lead[name]
        return name

    order = {name: place for place, name in enumerate(registry)}
    for name, info in registry.items():
        for other in _named(info, registry, _AS_ONE):
            if registry[other].module.name == info.module.name:
                first, second = sorted((top(name), top(other)), key=order.get)
                lead[second] = first
    found: dict[str, list[str]] = defaultdict(list)
    for name in registry:
        found[top(name)].append(name)
    return dict(found)


def needs(registry: dict) -> dict[str, set[str]]:
    """The lists each list cannot be read without: those its records must link to (a treatment's pet), and the dose list
    a plan is about. Whoever cannot see one of these does not see the list either."""
    found = {}
    for name, info in registry.items():
        wanted = {target_table(info.module.name, c) for c in info.table.columns.values()
                  if c.type in ("link", "links") and c.required and not c.optional}
        found[name] = ((wanted & set(registry)) | _named(info, registry, ("plan",))) - {name}
    return found


# ----- who may see what ----------------------------------------------------------------------------------------------

def owners(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """{list: (PERSON or GROUP, uid)} for every list that is not the household's. Empty for most households."""
    return {r[0]: (r[1], r[2]) for r in conn.execute(f"SELECT list_name, kind, owner_uid FROM {OWNERS}")}


def groups_of(conn: sqlite3.Connection, uid: str | None) -> set[str]:
    """The groups a person is in, never the household's. Nobody for a person who is turned off or not in the list."""
    if uid is None:
        return set()
    return {r[0] for r in conn.execute(f"SELECT m.group_uid FROM {MEMBERS} m JOIN {users.TABLE} u ON u.uid = m.user_uid "
                                       f"WHERE m.user_uid = ? AND u.disabled_at IS NULL", (uid,))}


def hidden(conn: sqlite3.Connection, registry: dict, viewer: Viewer) -> set[str]:
    """The names of the lists `viewer` may not see. This is the one place that decides it: the pages, the export, the
    sheets, search and every connection only repeat it. `registry` is every list of the parts loaded.

    A list is seen by the person it belongs to, or by the people in its group. A set of lists that work as one is
    hidden whole when any of it is, and a list is hidden with one it cannot be read without. A person who is turned off
    or gone from the list of people sees nothing."""
    if viewer.uid is not None and not conn.execute(f"SELECT 1 FROM {users.TABLE} WHERE uid = ? AND disabled_at IS NULL",
                                                   (viewer.uid,)).fetchone():
        return set(registry)
    held = owners(conn)
    if not held:
        return set()
    mine = {(PERSON, viewer.uid)} | {(GROUP, uid) for uid in groups_of(conn, viewer.uid)}
    found = {name for name, owner in held.items() if owner not in mine}
    return goes_with(registry, found) if found else found


def goes_with(registry: dict, names) -> set[str]:
    """`names` with every list that is hidden along with them: the rest of their sets, and the lists that need one."""
    found, together, wanted = set(names), sets(registry), needs(registry)
    while True:
        more = {n for names in together.values() if found & set(names) for n in names}
        more |= {name for name, others in wanted.items() if others & found}
        if more <= found:
            return found
        found |= more


def seen(conn: sqlite3.Connection, registry: dict, viewer: Viewer) -> dict:
    """The lists of `registry` that `viewer` may see. The same registry, untouched, when that is all of them."""
    return without(registry, hidden(conn, registry, viewer))


def without(registry: dict, out: set[str]) -> dict:
    """`registry` without the lists named in `out`. A link into one of those is kept in the record and left out of what
    is shown (`unseen`), and in every other way treated like a link into a part that is switched off (decision 0115)."""
    if not out & set(registry):
        return registry
    lists = {}
    for name, info in registry.items():
        if name in out:
            continue
        blind = {c.name for c in info.table.columns.values()
                 if c.type in ("link", "links") and target_table(info.module.name, c) in out}
        lists[name] = info if not blind else replace(info, table=replace(info.table, columns={
            n: replace(c, optional=True, unseen=True) if n in blind else c for n, c in info.table.columns.items()}))
    return Seen(lists, registry)


# ----- a second net under the pages -----------------------------------------------------------------------------------

def shade(conn: sqlite3.Connection, out: set[str], reading: bool) -> None:
    """Put this connection's own (temporary) views in front of the program's tables that name lists, so that no page
    has to remember to leave out what `out` names: a batch on Review with a row for such a list, a view in My views
    built from one, a Shopping list line for a Stock item, and what was kept or said about one. While the request only
    reads (`reading`), the lists themselves read as empty too. The program changes these tables by their full name
    (main.core__...), so nothing is ever written through a view. The views end with the connection."""
    if not out:
        return
    marks = ", ".join("'" + n.replace("'", "''") + "'" for n in sorted(out))
    batches = f"(SELECT batch_id FROM main.core__proposals WHERE table_name IN ({marks}))"
    parts = {n.partition("__")[0] for n in out}
    part_marks = ", ".join("'" + p.replace("'", "''") + "'" for p in sorted(parts))
    views = {
        "core__proposals": f"batch_id NOT IN {batches}",
        "core__helper_batches": f"id NOT IN {batches}",
        "core__views": f"NOT EXISTS (SELECT 1 FROM json_each(panels) p WHERE json_extract(p.value, '$.table') IN ({marks}) "
                       f"OR json_extract(p.value, '$.subject.table') IN ({marks}))",
        "core__connection_crossings": f"list_name NOT IN ({marks})",
        "core__connection_crossings_sensitive": f"list_name NOT IN ({marks})",
        "core__complete_through": f"substr(measure, 1, instr(measure || '.', '.') - 1) NOT IN ({marks})",
        "core__unit_conversions": f"list_name IS NULL OR list_name NOT IN ({marks})",  # decision 0383
        # Kept with how many people and pets there were, so it goes with either list too (decision 0393).
        "core__cover_kept": "0" if out & {"people__people", "pets__pets"} else f"supply NOT IN ({marks})",
        "core__low_kept": f"NOT EXISTS (SELECT 1 FROM json_each(items) i WHERE json_extract(i.value, '$.table') IN ({marks}))",
        "core__looked_at_kept": f"module NOT IN ({part_marks})",
    }
    if "stock__items" in out:
        views["core__shopping_lines"] = "item_id IS NULL"
    if reading:
        have = {r[0] for r in conn.execute("SELECT name FROM main.sqlite_master WHERE type = 'table'")}
        views |= {name: "0" for name in out if name in have}
    there = {r[0] for r in conn.execute("SELECT name FROM temp.sqlite_master WHERE type = 'view'")}  # a fresh connection has none: nothing to drop (0392)
    for name, keep in views.items():
        if name in there:
            conn.execute(f'DROP VIEW IF EXISTS temp."{name}"')
        conn.execute(f'CREATE TEMP VIEW "{name}" AS SELECT * FROM main."{name}" WHERE {keep}')


# ----- groups --------------------------------------------------------------------------------------------------------

def _history(conn, actor: str, action: str, table: str, record_id: int, before, after) -> None:
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)", (_now(), actor, action, table, record_id,
                                                  None if before is None else json.dumps(before, sort_keys=True),
                                                  None if after is None else json.dumps(after, sort_keys=True)))


def _on(conn, uid) -> dict:
    """A person who is on, or a refusal."""
    person = users.get(conn, uid) if isinstance(uid, str) else None
    if person is None or person["disabled_at"]:
        raise OwnerError(NO_PERSON)
    return person


def group(conn: sqlite3.Connection, uid) -> dict | None:
    row = conn.execute(f"SELECT * FROM {GROUPS} WHERE uid = ?", (uid,)).fetchone() if isinstance(uid, str) else None
    return dict(row) if row else None


def members(conn: sqlite3.Connection, uid: str) -> list[dict]:
    """The people in a group, leaders first: {uid, name, role, on}. For the household, everyone who uses the program;
    its owners look after it."""
    if uid == HOUSEHOLD:
        return [{"uid": u["uid"], "name": u["name"], "role": LEADER if u["role"] == "owner" else MEMBER,
                 "on": u["disabled_at"] is None} for u in users.listing(conn)]
    rows = conn.execute(f"SELECT m.user_uid, u.name, m.role, u.disabled_at FROM {MEMBERS} m JOIN {users.TABLE} u "
                        f"ON u.uid = m.user_uid WHERE m.group_uid = ? ORDER BY m.role != 'leader', m.added_at, u.id",
                        (uid,)).fetchall()
    return [{"uid": r[0], "name": r[1], "role": r[2], "on": r[3] is None} for r in rows]


def my_groups(conn: sqlite3.Connection, viewer: Viewer) -> list[dict]:
    """The household's group, then the groups the viewer is in, by name. A group they are not in is not mentioned."""
    mine = groups_of(conn, viewer.uid)
    rows = conn.execute(f"SELECT * FROM {GROUPS} ORDER BY kind != 'household', lower(name), id").fetchall()
    return [dict(r) for r in rows if r["kind"] == HOUSEHOLD or r["uid"] in mine]


def leads(conn: sqlite3.Connection, uid: str | None, group_uid: str) -> bool:
    """Whether a person looks after a group: a leader who is on. When no leader is on, every member who is on may, so a
    group is never stuck. The household's group is looked after by its owners."""
    if uid is None:
        return False
    inside = [m for m in members(conn, group_uid) if m["on"]]
    leaders = {m["uid"] for m in inside if m["role"] == LEADER}
    return uid in (leaders or {m["uid"] for m in inside})


def _led(conn, viewer: Viewer, group_uid) -> dict:
    """A group this viewer may change, or a refusal. One they are not in reads as not there."""
    if viewer.uid is None:
        raise OwnerError(NEEDS_SIGN_IN)
    found = group(conn, group_uid)
    if found is None or found["kind"] == HOUSEHOLD or found["uid"] not in groups_of(conn, viewer.uid):
        raise OwnerError(NO_GROUP)
    if not leads(conn, viewer.uid, found["uid"]):
        raise OwnerError(LEADERS_ONLY)
    return found


def _group_name(conn, name, viewer: Viewer, but: str = "") -> str:
    try:
        name = users.check_name(name)
    except users.UserError as error:
        raise OwnerError(str(error)) from None
    # Only names this person can see already count: a refusal must not tell them that another group exists.
    if any(g["uid"] != but and g["name"].casefold() == name.casefold() for g in my_groups(conn, viewer)):
        raise OwnerError(NAME_TAKEN)
    return name


def create_group(conn: sqlite3.Connection, viewer: Viewer, name, actor: str = "person") -> dict:
    """Make a group; whoever makes it is its leader and first member."""
    if viewer.uid is None:
        raise OwnerError(NEEDS_SIGN_IN)
    with db.transaction(conn):
        _on(conn, viewer.uid)
        name, uid, now = _group_name(conn, name, viewer), str(uuid.uuid4()), _now()
        number = conn.execute(f"INSERT INTO {GROUPS} (uid, name, kind, created_at) VALUES (?, ?, 'group', ?)",
                              (uid, name, now)).lastrowid
        conn.execute(f"INSERT INTO {MEMBERS} (group_uid, user_uid, role, added_at) VALUES (?, ?, ?, ?)",
                     (uid, viewer.uid, LEADER, now))
        _history(conn, actor, "group_added", GROUPS, number, None, {"name": name, "leader": viewer.uid})
    return group(conn, uid)


def rename_group(conn: sqlite3.Connection, viewer: Viewer, group_uid, name, actor: str = "person") -> bool:
    with db.transaction(conn):
        found = _led(conn, viewer, group_uid)
        name = _group_name(conn, name, viewer, but=found["uid"])
        if name == found["name"]:
            return False
        conn.execute(f"UPDATE {GROUPS} SET name = ? WHERE id = ?", (name, found["id"]))
        _history(conn, actor, "group_renamed", GROUPS, found["id"], {"name": found["name"]}, {"name": name})
    return True


def joining_asks(conn: sqlite3.Connection, registry: dict, group_uid: str) -> bool:
    """Whether somebody new in a group would see something sensitive: in one of its lists, or in the details one of its
    members shares with it (decision 0378)."""
    return any(sensitive(conn, registry, names) for names in _lists_of(conn, registry, GROUP, group_uid)) or bool(
        conn.execute(f"SELECT 1 FROM {SHARES} WHERE kind = ? AND to_uid = ? AND approved = 1", (GROUP, group_uid)).fetchone())


def add_member(conn: sqlite3.Connection, registry: dict, viewer: Viewer, group_uid, uid, password=None,
               actor: str = "person") -> None:
    """Let a person into a group: from now they see every list that belongs to it, and what is shared with it. Asks for
    the leader's own password when that holds something sensitive (decision 0368)."""
    _led(conn, viewer, group_uid)
    if joining_asks(conn, registry, group_uid):
        users_password.check(conn, viewer.uid, password)
    with db.transaction(conn):
        found, person = _led(conn, viewer, group_uid), _on(conn, uid)
        if any(m["uid"] == uid for m in members(conn, found["uid"])):
            raise OwnerError(IN_ALREADY.format(name=person["name"]))
        conn.execute(f"INSERT INTO {MEMBERS} (group_uid, user_uid, role, added_at) VALUES (?, ?, ?, ?)",
                     (found["uid"], uid, MEMBER, _now()))
        _history(conn, actor, "group_member_added", GROUPS, found["id"], None, {"user": uid})


def _member(conn, group_uid: str, uid) -> dict:
    found = next((m for m in members(conn, group_uid) if m["uid"] == uid), None)
    if found is None:
        raise OwnerError(NOT_IN)
    return found


def _keeps_a_leader(conn, group_uid: str, without) -> None:
    if not any(m["role"] == LEADER and m["on"] and m["uid"] != without for m in members(conn, group_uid)):
        raise OwnerError(LAST_LEADER)


def remove_member(conn: sqlite3.Connection, viewer: Viewer, group_uid, uid, actor: str = "person") -> None:
    """Take a person out of a group, or leave it: from now they do not see its lists, and the group no longer sees the
    details they shared with it (decision 0378)."""
    with db.transaction(conn):
        if viewer.uid is not None and uid == viewer.uid:  # anyone may leave
            found = group(conn, group_uid)
            if found is None or found["uid"] not in groups_of(conn, viewer.uid):
                raise OwnerError(NO_GROUP)
        else:
            found = _led(conn, viewer, group_uid)
        if _member(conn, found["uid"], uid)["role"] == LEADER:
            _keeps_a_leader(conn, found["uid"], uid)
        elif uid == viewer.uid and len([m for m in members(conn, found["uid"]) if m["on"]]) == 1:
            raise OwnerError(LAST_LEADER)
        conn.execute(f"DELETE FROM {MEMBERS} WHERE group_uid = ? AND user_uid = ?", (found["uid"], uid))
        _history(conn, actor, "group_member_removed", GROUPS, found["id"], {"user": uid}, None)
        stop_shares(conn, actor, "shared_by = ? AND kind = ? AND to_uid = ?", (uid, GROUP, found["uid"]))


def set_role(conn: sqlite3.Connection, viewer: Viewer, group_uid, uid, role, actor: str = "person") -> bool:
    with db.transaction(conn):
        found = _led(conn, viewer, group_uid)
        now = _member(conn, found["uid"], uid)
        if role not in ROLES:
            raise OwnerError(NOT_A_CHOICE)
        if now["role"] == role:
            return False
        if now["role"] == LEADER:
            _keeps_a_leader(conn, found["uid"], uid)
        conn.execute(f"UPDATE {MEMBERS} SET role = ? WHERE group_uid = ? AND user_uid = ?", (role, found["uid"], uid))
        _history(conn, actor, "group_member_role", GROUPS, found["id"], {"user": uid, "role": now["role"]},
                 {"user": uid, "role": role})
    return True


def group_history(conn: sqlite3.Connection, group_uid: str) -> list[dict]:
    """Every change to a group, newest first: {at, actor, action, line}, by uid and name of the group only."""
    found = group(conn, group_uid)
    rows = conn.execute("SELECT at, actor, action, before, after FROM core__audit WHERE table_name = ? AND record_id = ? "
                        "ORDER BY id DESC", (GROUPS, found["id"] if found else -1)).fetchall()
    return [{"at": r["at"], "actor": r["actor"], "action": r["action"],
             "line": json.loads(r["after"] or r["before"] or "{}")} for r in rows]


# ----- the owner of a list -------------------------------------------------------------------------------------------

def owner_of(held: dict, names: list[str]) -> tuple[str, str]:
    """Who a set of lists belongs to: the household unless one of its lists says otherwise."""
    return next((held[n] for n in names if n in held), (GROUP, HOUSEHOLD))


def _lists_of(conn, registry: dict, kind: str, uid: str) -> list[list[str]]:
    held = owners(conn)
    return [names for names in sets(registry).values() if owner_of(held, names) == (kind, uid)]


def group_lists(conn: sqlite3.Connection, registry: dict, group_uid: str) -> list[str]:
    """The first list of each set that belongs to a group."""
    return [names[0] for names in _lists_of(conn, registry, GROUP, group_uid)]


def sensitive(conn: sqlite3.Connection, registry: dict, names) -> bool:
    """Whether any of these lists is private or a health list, or has a sensitive detail (decision 0351)."""
    from dashboard.core import sensitive as marked
    marks = {name for name, _detail in marked.marks(conn)}
    return any(registry[n].table.private or registry[n].table.health or n in marks
               or any(c.sensitive for c in registry[n].table.columns.values()) for n in names if n in registry)


def decides(conn: sqlite3.Connection, owner: tuple[str, str], uid: str | None) -> bool:
    """Whether a person looks after what belongs to `owner`: the person themselves, or a leader of the group. For the
    household that is one of its owners. The same people say yes for a connection (decision 0368)."""
    return uid is not None and (owner == (PERSON, uid) or (owner[0] == GROUP and leads(conn, uid, owner[1])))


def choices(conn: sqlite3.Connection, viewer: Viewer) -> list[tuple[str, str]]:
    """Who the viewer may give a list to: themselves, the household, a group they are in, or another person."""
    if viewer.uid is None:
        return []
    return [(PERSON, viewer.uid), *((GROUP, g["uid"]) for g in my_groups(conn, viewer)),
            *((PERSON, u["uid"]) for u in users.listing(conn) if not u["disabled_at"] and u["uid"] != viewer.uid)]


def may_give(conn: sqlite3.Connection, registry: dict, viewer: Viewer, name, owner) -> tuple[list[str], tuple[str, str]]:
    """The lists that go together with `name` and whose they are now, when the viewer may give them to `owner`; else
    OwnerError. A list the viewer cannot see reads as not there."""
    if viewer.uid is None:
        raise OwnerError(NEEDS_SIGN_IN)
    if name not in seen(conn, registry, viewer):
        raise OwnerError(NO_LIST)
    names = next(names for names in sets(registry).values() if name in names)
    now = owner_of(owners(conn), names)
    if not decides(conn, now, viewer.uid):
        raise OwnerError(NOT_YOURS.format(who=who_decides(conn, now)))
    if owner not in choices(conn, viewer):
        raise OwnerError(NOT_A_CHOICE)
    return names, now


def set_owner(conn: sqlite3.Connection, registry: dict, viewer: Viewer, name, owner, password=None,
              actor: str = "person") -> list[str]:
    """Give a list, with the lists that work as one with it, to a person or a group. Only whoever looks after it may, by
    their own password when it holds something sensitive (decision 0368). One line in history. A list the viewer cannot
    see reads as not there. Every connection's tick for these lists is taken off, since the yes was given by whoever
    looked after them before, and what its earlier owner shared of them stops (decision 0378). The page asks another person first
    (`users_offers.give`, decision 0383). Returns the lists changed, or none when it was like that already."""
    names, now = may_give(conn, registry, viewer, name, owner)
    if owner == now:
        return []
    if sensitive(conn, registry, names):
        users_password.check(conn, viewer.uid, password)
    with db.transaction(conn):
        names, now = may_give(conn, registry, viewer, name, owner)
        hand_over(conn, names, now, owner, actor)
    return names


def hand_over(conn, names: list[str], now: tuple[str, str], owner: tuple[str, str], actor: str) -> None:
    """Write the new owner of lists that go together, inside the caller's transaction, with its line in history. Whoever
    calls it has checked who may (`set_owner`, or the yes in `users_offers.answer`)."""
    for each in names:
        conn.execute(f"DELETE FROM {OWNERS} WHERE list_name = ?", (each,))
        if owner != (GROUP, HOUSEHOLD):
            conn.execute(f"INSERT INTO {OWNERS} (list_name, kind, owner_uid, set_at) VALUES (?, ?, ?, ?)",
                         (each, *owner, _now()))
    _history(conn, actor, "list_owner", OWNERS, 0, {"lists": names, "owner": now}, {"lists": names, "owner": owner})
    _stop_connections(conn, set(names), actor)
    for each in names:
        stop_shares(conn, actor, "list_name = ?", (each,))


def share_history(conn, actor: str, name: str, owner: str, to: tuple[str, str], before, after) -> None:
    """The one line of history for a change to what is shared of a list with one person or group: names of details only."""
    who = {"list": name, "owner": owner, "to": to}
    _history(conn, actor, "list_share", SHARES, 0, who | {"details": sorted(before)}, who | {"details": sorted(after)})


def stop_shares(conn, actor: str, where: str, values: tuple) -> None:
    """Stop every share that matches, one line in history for each list and person or group."""
    stopped = defaultdict(list)
    for r in conn.execute(f"SELECT * FROM {SHARES} WHERE {where} ORDER BY list_name, kind, to_uid", values):
        stopped[r["list_name"], r["shared_by"], (r["kind"], r["to_uid"])].append(r["detail"])
    conn.execute(f"DELETE FROM {SHARES} WHERE {where}", values)
    for (name, owner, to), details in stopped.items():
        share_history(conn, actor, name, owner, to, details, [])


def _stop_connections(conn, names: set[str], actor: str) -> None:
    """Take the ticks for these lists off every connection, each with its own line in the connection's history."""
    for link in connections.load(conn):
        if link.lists is not None and names & set(link.lists):
            after = sorted(set(link.lists) - names)
            connections.write_lists(conn, link.id, after)
            _history(conn, actor, "helper_lists", "core__helpers", link.id, {"lists": sorted(link.lists)},
                     {"lists": after, "given": [], "taken_back": sorted(names & set(link.lists))})


def who_decides(conn: sqlite3.Connection, owner: tuple[str, str]) -> str:
    """Who looks after a list, by name."""
    names = [u["name"] for u in users.listing(conn) if not u["disabled_at"] and decides(conn, owner, u["uid"])]
    return " or ".join(names) or "its owner"


def history(conn: sqlite3.Connection, registry: dict, viewer: Viewer, limit: int = 30) -> list[dict]:
    """The latest changes of owner, newest first: only of lists the viewer can see now, or that they changed."""
    lists, me = seen(conn, registry, viewer), users.ACTOR_PREFIX + (viewer.uid or "")
    found = []
    for r in conn.execute("SELECT at, actor, before, after FROM core__audit WHERE table_name = ? AND action = "
                          "'list_owner' ORDER BY id DESC", (OWNERS,)):
        line = {"at": r["at"], "actor": r["actor"], "before": json.loads(r["before"]), "after": json.loads(r["after"])}
        if r["actor"] == me or any(n in lists for n in line["after"]["lists"]):
            found.append(line)
            if len(found) == limit:
                break
    return found


# ----- a restore never opens a list -----------------------------------------------------------------------------------

def rows(conn: sqlite3.Connection) -> dict:
    """Today's owners, groups and members, what is shared of a list, whose connection each is, and the people they name,
    for `put_rows`."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (OWNERS,)).fetchone():
        return {}
    found = {table: [dict(r) for r in conn.execute(f"SELECT * FROM {table}")] for table in (GROUPS, MEMBERS, OWNERS)}
    shared = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (SHARES,)).fetchone()
    found[SHARES] = [dict(r) for r in conn.execute(f"SELECT * FROM {SHARES}")] if shared else []
    away = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (AWAY,)).fetchone()
    found[AWAY] = [dict(r) for r in conn.execute(f"SELECT * FROM {AWAY}")] if away else []
    named = {r["user_uid"] for r in found[MEMBERS]} | {r["owner_uid"] for r in found[OWNERS] if r["kind"] == PERSON}
    named |= {r["shared_by"] for r in found[SHARES]} | {r["to_uid"] for r in found[SHARES] if r["kind"] == PERSON}
    links = {r[0]: r[1] for r in conn.execute("SELECT key_id, owner_uid FROM core__connections")}
    return {**found, "people": [u for u in users.listing(conn) if u["uid"] in named], "links": links}


def _shared_rows(conn) -> set[tuple]:
    return {tuple(r) for r in conn.execute(f"SELECT list_name, detail, kind, to_uid, approved FROM {SHARES}")}


def put_rows(conn: sqlite3.Connection, today: dict, actor: str) -> None:
    """Into a prepared copy: today's groups, members and owners hold, so an older copy never shows a list to more people
    than today. A list the copy says is somebody's, and that is the household's today, stays theirs: the copy's records
    are from that time. What is shared of a list is exactly what is shared today (decision 0378). Somebody who owns a list or is in a group, and was added since the copy, is kept."""
    if not today:
        return
    with db.transaction(conn):
        for person in today["people"]:
            if users.get(conn, person["uid"]) is None:
                number = conn.execute(f"INSERT INTO {users.TABLE} (uid, name, role, created_at, disabled_at) "
                                      "VALUES (?, ?, ?, ?, ?)", (person["uid"], person["name"], person["role"],
                                                                 person["created_at"], person["disabled_at"])).lastrowid
                _history(conn, actor, "user_added", users.TABLE, number, None,
                         {"uid": person["uid"], "name": person["name"], "role": person["role"]})
        for row in today[GROUPS]:
            conn.execute(f"INSERT INTO {GROUPS} (uid, name, kind, created_at) VALUES (?, ?, ?, ?) "
                         "ON CONFLICT (uid) DO UPDATE SET name = excluded.name",
                         (row["uid"], row["name"], row["kind"], row["created_at"]))
            conn.execute(f"DELETE FROM {MEMBERS} WHERE group_uid = ?", (row["uid"],))
        conn.executemany(f"INSERT INTO {MEMBERS} (group_uid, user_uid, role, added_at) VALUES (?, ?, ?, ?)",
                         [(r["group_uid"], r["user_uid"], r["role"], r["added_at"]) for r in today[MEMBERS]])
        before = owners(conn)
        conn.executemany(f"INSERT OR REPLACE INTO {OWNERS} (list_name, kind, owner_uid, set_at) VALUES (?, ?, ?, ?)",
                         [(r["list_name"], r["kind"], r["owner_uid"], r["set_at"]) for r in today[OWNERS]])
        after = owners(conn)
        changed = sorted(n for n in after if before.get(n) != after[n])
        if changed:
            _history(conn, actor, "list_owner_kept", OWNERS, 0, None, {"lists": changed})
        before = _shared_rows(conn)
        conn.execute(f"DELETE FROM {SHARES}")
        conn.executemany(f"INSERT INTO {SHARES} (list_name, detail, kind, to_uid, shared_by, approved, shared_at) VALUES "
                         "(:list_name, :detail, :kind, :to_uid, :shared_by, :approved, :shared_at)", today[SHARES])
        # Nobody's yes from another day hands a list over, and what somebody stopped seeing stays away (decision 0383).
        conn.execute(f"DELETE FROM {OFFERS}")
        conn.execute(f"DELETE FROM {AWAY}")
        conn.executemany(f"INSERT INTO {AWAY} (list_name, shared_by, user_uid, put_away_at) VALUES "
                         "(:list_name, :shared_by, :user_uid, :put_away_at)", today[AWAY])
        changed = sorted({row[0] for row in before ^ _shared_rows(conn)})
        if changed:
            _history(conn, actor, "list_share_kept", SHARES, 0, None, {"lists": changed})
        conn.executemany("UPDATE core__connections SET owner_uid = ? WHERE key_id = ?",
                         [(owner, key) for key, owner in today["links"].items()])
