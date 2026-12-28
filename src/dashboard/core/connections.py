"""Connections (decision 0352): who or what the household shares with outside its own screens, the lists each was given, and the one function that decides what may cross. Today's helper keys are its only kind."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Mapping

from dashboard.core import schema, sensitive, sync_sharing

TABLE = "core__connections"
LISTS = "core__connection_lists"
SENSITIVE = "core__connection_sensitive"  # each sensitive detail an owner gave it with a password (decision 0368)
WHOLE = "*"  # in SENSITIVE, in place of a detail: the yes for a whole private medical list (decision 0408)
PROGRAM = "program"
KINDS = (PROGRAM, "device", "person")  # only programs can be made today; the others are given nothing


@dataclass
class Connection:
    """One connection, as stored in core__connections (never including its key). A helper is one of kind 'program'."""
    id: int
    key_id: str
    slug: str
    name: str
    access: str
    modules: list[str]
    created_at: str
    last_used_at: str | None
    revoked_at: str | None
    rotated_at: str | None = None      # when its key was last replaced (decision 0093)
    key_pending_at: str | None = None  # a key change started and not finished: no key of this helper works
    key_generation: int = 0            # goes up with each new key; a write checked with an older one is refused
    health_yes_at: str | None = None   # when the household said it may read health lists (decision 0305); None = no
    access_hints_yes_at: str | None = None  # when it said it may read access hints (decision 0305); None = no
    lists: list[str] | None = None     # the lists it was given in its parts (decision 0308); None = all of them (older)
    marked: frozenset = frozenset()    # the (list, detail) pairs the household marked sensitive (0351): never sent
    kind: str = PROGRAM
    sensitive_yes: frozenset = frozenset()  # the (list, detail) pairs an owner said yes to with a password (0368)
    owner: str | None = None  # whose it is, by uid (decision 0375); None is the household's own

    @property
    def actor(self) -> str:
        """Who a record made on this helper's suggestion is credited to in the history."""
        return f"agent:{self.slug}"

    @property
    def may_suggest(self) -> bool:
        return self.access == "suggest"

    @property
    def active(self) -> bool:
        return self.revoked_at is None

    @property
    def key_unfinished(self) -> bool:
        return self.key_pending_at is not None

    @property
    def reads_health(self) -> bool:
        """Whether the household said yes to this helper using the health lists in its parts (decision 0305)."""
        return self.health_yes_at is not None

    @property
    def reads_access_hints(self) -> bool:
        """Whether the household said yes to this helper reading access hints (decision 0305)."""
        return self.access_hints_yes_at is not None


# ----- reading and writing the tables --------------------------------------------------------------------------

def load(conn: sqlite3.Connection, where: str = "", params: tuple = (), order: str = "") -> list[Connection]:
    """The program connections that match `where` (this program's own words, never a person's)."""
    rows = conn.execute(f"SELECT * FROM {TABLE} WHERE kind = '{PROGRAM}'{' AND ' + where if where else ''}"
                        f"{' ORDER BY ' + order if order else ''}", params).fetchall()
    if not rows:
        return []
    marked, given = sensitive.marks(conn), {}
    for link, name in conn.execute(f"SELECT connection_id, list_name FROM {LISTS} ORDER BY list_name"):
        given.setdefault(link, []).append(name)
    said_yes: dict[int, set] = {}
    for link, name, detail in conn.execute(f"SELECT connection_id, list_name, detail FROM {SENSITIVE}"):
        said_yes.setdefault(link, set()).add((name, detail))
    return [Connection(r["id"], r["key_id"], r["slug"], r["name"], r["access"], list(json.loads(r["modules"])),
                       r["created_at"], r["last_used_at"], r["revoked_at"], r["rotated_at"], r["key_pending_at"],
                       int(r["key_generation"]), r["health_yes_at"], r["access_hints_yes_at"],
                       None if r["every_list"] else given.get(r["id"], []), marked, r["kind"],
                       frozenset(said_yes.get(r["id"], ())), r["owner_uid"]) for r in rows]


def write_lists(conn: sqlite3.Connection, connection_id: int, lists: list[str] | None) -> None:
    """Inside a transaction: hold exactly these lists for a connection. None means every list of its parts, which only
    a helper from before decision 0308 has until its lists are written in by name."""
    conn.execute(f"DELETE FROM {LISTS} WHERE connection_id = ?", (connection_id,))
    conn.executemany(f"INSERT INTO {LISTS} (connection_id, list_name) VALUES (?, ?)",
                     [(connection_id, name) for name in sorted(set(lists or []))])
    conn.execute(f"UPDATE {TABLE} SET every_list = ? WHERE id = ?", (1 if lists is None else 0, connection_id))
    if lists is not None:  # a list taken back takes its sensitive details with it, so ticking it again gives none (0368)
        conn.execute(f"DELETE FROM {SENSITIVE} WHERE connection_id = ? AND list_name NOT IN "
                     f"(SELECT list_name FROM {LISTS} WHERE connection_id = ?) AND list_name NOT IN "
                     f"(SELECT list_name FROM {SENSITIVE} WHERE connection_id = ? AND detail = '{WHOLE}')",
                     (connection_id, connection_id, connection_id))  # a private list has no tick of its own but this yes


# ----- what may cross ------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Crossing:
    """What may cross for one connection, one list and (if asked) one record."""
    yes: bool = False
    details: tuple[str, ...] = ()      # the details that may cross, in the list's own order
    kept: frozenset = frozenset()      # left out as private: the connection is told only how many
    hidden: frozenset = frozenset()    # links into a list it was not given: left out without a word
    sensitive: frozenset = frozenset()  # of `details`, the sensitive ones an owner said yes to (decision 0368)


NOTHING = Crossing()


def may_cross(link: Connection, registry: dict, name: str, record: Mapping | None = None,
              include_sensitive: bool = False) -> Crossing:
    """What may cross to `link` from the list `name`, and from `record` in it. This is the one place that decides, for
    reading and for suggesting alike; helpers.allowed_registry, private_columns and hidden_links only repeat it.

    Nothing crosses unless every answer is yes: the connection is a program (no other kind can be given anything
    yet); the list is in a part that is switched on and ticked for it, and is itself ticked (0308); it is not private
    history (0120), unless it is medical, asked for, and an owner said yes to that list by name (0408), nor a bank file
    layout (0158); if it is a health list, the connection has that yes (0301, 0305);
    and the record is not deleted. Of a list that may cross, the private details never do, nor access hints without
    their yes (0305), nor a detail the household marked sensitive (0351), nor a link into a list it was not given.
    With `include_sensitive`, which a program has to ask for, the details an owner said yes to with their password for
    this connection and list do cross as well (decision 0368). Suggesting never asks for it.
    Whether the connection is still on is asked where its key is checked, and again as a suggestion is saved. Whose
    records these are (decision 0375) is decided before this: `registry` holds only the lists its person may see, or
    for the household's own connection the household's lists (users_owners.hidden)."""
    info = registry.get(name)
    if info is None or not _list_crosses(link, info, machinery(registry), include_sensitive):
        return NOTHING
    if record is not None and record["deleted_at"] is not None:
        return NOTHING
    ordinary, hidden = kept_back(info, link), frozenset(
        c.name for c in links_hidden(info, link, registry, include_sensitive))
    kept = ordinary - sensitive_given(info, link) if include_sensitive else ordinary
    return Crossing(True, tuple(c for c in info.table.columns if c not in kept and c not in hidden),
                    frozenset(kept), hidden, frozenset(ordinary - kept - hidden))


def sensitive_given(info, link: Connection) -> set[str]:
    """The sensitive details of a list an owner said yes to for `link` (decision 0368), and that are still ones it may be
    given: never one the program says stays on this computer, nor an access hint without that yes."""
    hints = set() if link.reads_access_hints else {c.name for c in access_hints(info.table)}
    return {c.name for c in info.table.columns.values() if (info.name, c.name) in link.sensitive_yes
            and not never_leaves(c) and c.name not in hints}


def never_leaves(column) -> bool:
    """Whether the program itself says a detail may never leave this computer (decision 0140), such as an old code."""
    return sync_sharing.fixed_reason(column) is not None


def lists_crossing(link: Connection, registry: dict, include_sensitive: bool = False) -> dict:
    """The lists of `registry` that may cross to `link`: may_cross asked of each, together."""
    never = machinery(registry)
    return {name: info for name, info in registry.items() if _list_crosses(link, info, never, include_sensitive)}


def by_name_only(info) -> bool:
    """Whether a list is private and medical, such as medicine doses: given only by an owner's yes to that list by name,
    with their password, and only to a request that asks for what is sensitive (decision 0408)."""
    return bool(info.table.private and info.table.health)


def _list_crosses(link: Connection, info, never: set[str], include_sensitive: bool = False) -> bool:
    if info.table.private:  # never with a part, never to suggest into, and gone when health lists are taken back
        return (include_sensitive and by_name_only(info) and link.kind == PROGRAM and link.reads_health
                and info.name not in never and (info.name, WHOLE) in link.sensitive_yes)
    return (link.kind == PROGRAM and info.module.name in link.modules
            and (link.reads_health or not info.table.health) and info.name not in never
            and (link.lists is None or info.name in link.lists))


def kept_back(info, link: Connection | None) -> set[str]:
    """The details of a list left out as private for `link`; with no connection, as for one with no yes at all."""
    kept = {c.name for c in info.table.columns.values() if c.sensitive}
    if link is None or not link.reads_access_hints:
        kept |= {c.name for c in access_hints(info.table)}
    if link is not None:
        kept |= {detail for name, detail in link.marked if name == info.name and detail in info.table.columns}
    return kept


def links_hidden(info, link: Connection, registry: dict, include_sensitive: bool = False) -> list:
    """The link columns of a list that point into a list `link` was not given, or one switched off."""
    never, found = machinery(registry), []
    for column in info.table.columns.values():
        if column.type in ("link", "links"):
            target = registry.get(schema.target_table(info.module.name, column))
            if target is None or not _list_crosses(link, target, never, include_sensitive):
                found.append(column)
    return found


def access_hints(table) -> list:
    """A table's access hints (decision 0305): the fields that say who to ask or where a code is kept, such as Home
    layout's "Who to ask, or where the code is kept" (`guard = "where_kept"`, decision 0141), that are not already
    private. A helper reads them only if the household said yes to that helper."""
    return [c for c in table.columns.values() if c.guard == "where_kept" and not c.sensitive]


def machinery(registry: dict) -> set[str]:
    """Tables that serve a person's own screens only and are never shown to a helper: a ledger's bank file layouts."""
    return {schema.table_name(info.module.name, info.table.ledger["layouts"])
            for info in registry.values() if info.table.ledger and info.table.ledger.get("layouts")}
