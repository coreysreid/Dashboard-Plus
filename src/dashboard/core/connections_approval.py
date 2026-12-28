"""The second approval (decision 0368): what a change to a connection gives that is sensitive, held back until an owner says yes with their password, then given exactly as it was shown or not at all; taking back never waits."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

from dashboard.core import connections, db, helpers, users, users_owners, users_password
from dashboard.errors import PlainError

TABLE = connections.SENSITIVE
HISTORY = "core__helpers"  # the name history has always used for a connection (decision 0354)
ACTION = "helper_sensitive"
CHANGED = ("Something about this connection or its lists changed since this page was made, so nothing was given. "
           "Tick what it may read and save again.")
NO_LONGER_ON = "This connection's access is off, so nothing was given."


class ApprovalError(PlainError):
    """An approval was refused; nothing was given."""


@dataclass(frozen=True)
class Yes:
    """What waits for an owner's password: names of lists and details only."""
    lists: frozenset = frozenset()    # lists to give: a health list, or any list when giving everything
    health: bool = False
    hints: bool = False
    details: frozenset = frozenset()  # the (list, detail) pairs to include
    everything: bool = False          # ticked "Give it everything in its parts"

    def __bool__(self) -> bool:
        return bool(self.lists or self.health or self.hints or self.details)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ----- what could be given --------------------------------------------------------------------------------------

def details(registry: dict, marked: frozenset, name: str) -> tuple[str, ...]:
    """The sensitive details of a list a household may choose to include for a connection: those the program tags and
    those the household marked, in the list's order. One the program says never leaves (decision 0140) is not here."""
    info = registry.get(name)
    if info is None:
        return ()
    return tuple(c.name for c in info.table.columns.values() if (c.sensitive or (name, c.name) in marked)
                 and not connections.never_leaves(c))


def private_lists(registry: dict) -> list[str]:
    """The private medical lists an owner may give a connection by name (decision 0408), whatever its parts are."""
    return [name for name, info in registry.items() if connections.by_name_only(info)]


def wanted_of(registry: dict, marked: frozenset, name: str) -> tuple[str, ...]:
    """What a tick for a list's sensitive details asks for: its details, and for a private list the list itself."""
    whole = (connections.WHOLE,) if name in registry and connections.by_name_only(registry[name]) else ()
    return whole + details(registry, marked, name)


def state(conn: sqlite3.Connection, registry: dict, link_id: int) -> str:
    """Everything a yes was shown against, as one text: if any of it is different when the password is typed, the
    household is asked again."""
    link = helpers.get(conn, link_id)
    if link is None or not link.active:
        return ""
    given = sorted(helpers.given_lists(registry, link))
    return json.dumps([link.id, link.name, link.access, link.modules, given, link.reads_health, link.reads_access_hints,
                       sorted(link.sensitive_yes), {n: [registry[n].table.health, wanted_of(registry, link.marked, n)]
                                                    for n in possible_lists(registry, link) + private_lists(registry)}], sort_keys=True)


def possible_lists(registry: dict, link) -> list[str]:
    """Every list in a connection's parts that it could be given."""
    lists = helpers.part_lists(registry)
    return [n for part in link.modules for n in lists.get(part, [])]


# ----- saving a form --------------------------------------------------------------------------------------------

def save(conn: sqlite3.Connection, registry: dict, link, offered: set, ticked: set, health: bool, hints: bool,
         details_offered: set, details_ticked: set) -> Yes:
    """Save a connection's ticks. What is taken back, and what is not sensitive, holds at once. What waits for a
    password is returned and nothing of it is given: sensitive details always; health lists and access hints once
    anyone in the household has a password (until then they are ticked as before, decision 0305).

    `offered` and `details_offered` are the lists a box was shown for; a list that was not shown stays as it is."""
    asks = users_password.any_set(conn)
    before = helpers.given_lists(registry, link)
    offered = offered & set(possible_lists(registry, link))
    after = (before - offered) | (ticked & offered)
    later = {n for n in after - before if asks and link.reads_health and health and registry[n].table.health}
    helpers.set_lists(conn, link.id, registry, offered, ticked - later)
    for what, yes, had in (("health", health, link.reads_health), ("access_hints", hints, link.reads_access_hints)):
        if had or not yes or not asks:
            helpers.set_yes(conn, link.id, what, yes)
    named = set(private_lists(registry))  # these have no list tick, only the yes itself (decision 0408)
    gone = {(n, d) for n, d in link.sensitive_yes if n in details_offered - details_ticked
            or n not in after | named or (not health and n in registry and registry[n].table.health)}
    if gone:
        take_back(conn, link.id, gone)
    wanted = {(n, d) for n in details_ticked & details_offered & (after | named) for d in wanted_of(registry, link.marked, n)
              if health or not registry[n].table.health}
    waiting = Yes(frozenset(later), asks and health and not link.reads_health,
                  asks and hints and not link.reads_access_hints, frozenset(wanted - link.sensitive_yes))
    if waiting and not link.active:
        raise helpers.HelperOff(NO_LONGER_ON)
    return waiting


def touched(registry: dict, link, yes: Yes) -> set[str]:
    """The lists a yes is about: those it gives, those it includes details of, and with health lists or access hints
    every such list the connection has or is about to have."""
    names = {n for n, _detail in yes.details} | set(yes.lists)
    have = helpers.given_lists(registry, link) | yes.lists
    return names | {n for n in have if n in registry and (yes.health and registry[n].table.health
                                                          or yes.hints and connections.access_hints(registry[n].table))}


def approvers(conn: sqlite3.Connection, registry: dict, link, yes: Yes) -> list[dict]:
    """Who can say yes: people who are on, with a password of their own, who look after every list it is about (decision
    0375). For the household's lists that is an owner, for a person's own list only that person, for a group's a leader."""
    held = users_owners.owners(conn)
    whose = {users_owners.owner_of(held, [n]) for n in touched(registry, link, yes)} or {
        (users_owners.GROUP, users_owners.HOUSEHOLD)}
    return [p for p in users_password.people(conn) if p["has_password"] and not p["first"]
            and all(users_owners.decides(conn, owner, p["uid"]) for owner in whose)]


def everything(registry: dict, link) -> Yes:
    """All a connection could be given in its parts that are switched on. Never a private medical list
    (medicine doses, medicine plans, doctor visits), which is given only by its own name (0408), nor a detail that never leaves this computer."""
    lists = possible_lists(registry, link)
    given = helpers.given_lists(registry, link)
    return Yes(frozenset(set(lists) - given), not link.reads_health and any(registry[n].table.health for n in lists),
               not link.reads_access_hints and any(connections.access_hints(registry[n].table) for n in lists),
               frozenset({(n, d) for n in lists for d in details(registry, link.marked, n)} - link.sensitive_yes), True)


# ----- giving and taking back -----------------------------------------------------------------------------------

def _note(conn, link_id: int, actor: str, action: str, before: dict | None, after: dict) -> None:
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (_now(), actor, action, HISTORY, link_id,
                  None if before is None else json.dumps(before, sort_keys=True), json.dumps(after, sort_keys=True)))


def _names(pairs) -> list[str]:
    return sorted(f"{name}.{detail}" for name, detail in pairs)


def approve(conn: sqlite3.Connection, registry: dict, link_id: int, yes: Yes, shown: str, by, password) -> None:
    """An owner says yes with their password: exactly what was shown is given, together or not at all, and each part is
    a line in history naming them. Refused when the password is wrong, when they are not an owner with a password of
    their own, or when anything about the connection differs from `shown` (`state`)."""
    link = helpers.get(conn, link_id)
    if link is None:
        raise ApprovalError(CHANGED)
    if by not in [p["uid"] for p in approvers(conn, registry, link, yes)]:
        raise ApprovalError(users_password.OWNERS_ONLY)
    users_password.check(conn, by, password)
    actor = users.ACTOR_PREFIX + by
    with db.transaction(conn):
        if not shown or state(conn, registry, link_id) != shown:
            raise ApprovalError(CHANGED)
        link, now = helpers.get(conn, link_id), _now()
        if yes.lists:
            before = helpers.given_lists(registry, link) if link.lists is None else set(link.lists)
            after = before | yes.lists
            connections.write_lists(conn, link_id, sorted(after))
            _note(conn, link_id, actor, "helper_lists", {"lists": sorted(before)},
                  {"lists": sorted(after), "given": sorted(yes.lists), "taken_back": [], "password": True})
        for what, wanted in (("health", yes.health), ("access_hints", yes.hints)):
            if wanted:
                column, action = helpers.CONSENTS[what]
                conn.execute(f"UPDATE {connections.TABLE} SET {column} = ? WHERE id = ?", (now, link_id))
                _note(conn, link_id, actor, f"{action}_yes", {what: False}, {what: True, "password": True})
        if yes.details:
            conn.executemany(f"INSERT OR IGNORE INTO {TABLE} (connection_id, list_name, detail, given_at, given_by) "
                             "VALUES (?, ?, ?, ?, ?)", [(link_id, n, d, now, by) for n, d in sorted(yes.details)])
            _note(conn, link_id, actor, ACTION, None, {"given": _names(yes.details), "taken_back": [], "password": True,
                                                       "everything": yes.everything})


def take_back(conn: sqlite3.Connection, link_id: int, pairs, actor: str = "person") -> None:
    """Take back sensitive details from a connection. It holds from its next request and needs nobody's password."""
    with db.transaction(conn):
        conn.executemany(f"DELETE FROM {TABLE} WHERE connection_id = ? AND list_name = ? AND detail = ?",
                         [(link_id, n, d) for n, d in sorted(pairs)])
        _note(conn, link_id, actor, ACTION, None, {"given": [], "taken_back": _names(pairs)})


def clear(conn: sqlite3.Connection, actor: str = "system") -> list[int]:
    """Take back every connection's sensitive details, as a restore does (after decision 0305): an old copy can never
    give them again, and an owner says yes again if it is still wanted."""
    found: dict[int, set] = {}
    for link_id, name, detail in conn.execute(f"SELECT connection_id, list_name, detail FROM {TABLE}"):
        found.setdefault(link_id, set()).add((name, detail))
    for link_id, pairs in found.items():
        take_back(conn, link_id, pairs, actor)
    return list(found)


def history(conn: sqlite3.Connection, link_id: int, limit: int = 200) -> list[dict]:
    """Who gave this connection what, and what was taken back, newest first: {at, actor, action, after}. Names of lists
    and details only, as they are kept."""
    rows = conn.execute("SELECT at, actor, action, after FROM core__audit WHERE table_name = ? AND record_id = ? "
                        "ORDER BY id DESC LIMIT ?", (HISTORY, link_id, limit)).fetchall()
    return [dict(r, after=json.loads(r["after"]) if r["after"] else {}) for r in rows]
