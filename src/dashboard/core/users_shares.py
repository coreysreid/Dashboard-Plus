"""Limited sharing (decision 0378): the owner of a list that is only theirs lets named people or a group read named details of it; what each person may read this way, and those details only."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from dashboard.core import connections, db, sensitive, users, users_offers, users_owners as owning, users_password
from dashboard.core.modules import Column
from dashboard.core.schema import join_table_name

NOT_ONLY_YOURS = "You can share details only of a list that is only yours. Nothing was changed."
NOT_SOMEBODY = "Choose who to share with from the people and groups shown. Nothing was changed."
NOT_A_DETAIL = "Choose the details to share from the ones shown. Nothing was changed."


@dataclass(frozen=True)
class Part:
    """What one viewer may read of one list that is somebody else's: these details and nothing more."""
    name: str  # the list
    owner: str  # whose it is, by uid
    details: tuple[str, ...]  # in the list's own order
    waits: frozenset[str]  # the ones that wait behind Show, never sent with a page
    via: tuple[tuple[str, str], ...]  # (PERSON or GROUP, uid) it was shared with, that let this viewer read it


# ----- what can be shared --------------------------------------------------------------------------------------------

def shareable(info) -> list[Column]:
    """The details of a list its owner can share. A file, and Money's own categories, mean nothing without the rest of
    the list, so they are not offered."""
    own_keys = {"category", "scope"} if any(t.ledger for t in info.module.tables.values()) else set()
    return [c for c in info.table.columns.values() if c.type != "file" and c.name not in own_keys and not c.unseen]


def behind_show(marks, name: str, column: Column) -> bool:
    """A detail that is private in itself: tagged by its module, marked by the household (decision 0351), or one that
    says who to ask or where a code is kept (decision 0305)."""
    return column.sensitive or (name, column.name) in marks or column.guard == "where_kept"


def asks(marks, info, column: Column) -> bool:
    """Whether sharing a detail needs its owner's password (decision 0368): it is private, or its list is."""
    return behind_show(marks, info.name, column) or bool(info.table.private or info.table.health)


def owned(conn: sqlite3.Connection, registry: dict, uid: str) -> set[str]:
    """The lists that belong only to one person, and that they can see, without the ones that only serve the program's own
    screens. None for somebody who is turned off."""
    held = owning.owners(conn)
    if (owning.PERSON, uid) not in held.values():
        return set()
    theirs = {n for names in owning.sets(registry).values() if owning.owner_of(held, names) == (owning.PERSON, uid)
              for n in names}
    return theirs - owning.hidden(conn, registry, owning.Viewer(uid)) - connections.machinery(registry)


# ----- what somebody may read -----------------------------------------------------------------------------------------

def _rows(conn, where: str = "1", values=()) -> list[dict]:
    return [dict(r) for r in conn.execute(f"SELECT * FROM {owning.SHARES} WHERE {where} "
                                          "ORDER BY list_name, kind, to_uid, detail", values)]


def _works(conn, registry: dict, row: dict, marks, mine: dict[str, set[str]]) -> bool:
    """Whether one shared detail holds today. The list must still be only the sharer's, a group must still have the
    sharer in it, and a detail that is sensitive must have been approved with their password. Any doubt means no."""
    owner = row["shared_by"]
    if owner not in mine:
        mine[owner] = owned(conn, registry, owner)
    if row["list_name"] not in mine[owner]:
        return False
    info = registry[row["list_name"]]
    column = info.table.columns.get(row["detail"])
    if column is None or column not in shareable(info) or (asks(marks, info, column) and not row["approved"]):
        return False
    return row["kind"] == owning.PERSON or row["to_uid"] in owning.groups_of(conn, owner) | {owning.HOUSEHOLD}


def shared_with(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, away: bool = False) -> list[Part]:
    """Everything others share with `viewer`, by themselves or by a group they are in, a list at a time. This is the one
    place that decides it. The lists stay hidden everywhere else (users_owners.hidden): on every page, in search, prints,
    exports and counts, and for a connection. `registry` is every list, also the ones the viewer cannot see. What they chose to stop
    seeing is left out, or with `away` is all there is (decision 0383)."""
    person = users.get(conn, viewer.uid) if viewer.uid else None
    if person is None or person["disabled_at"]:
        return []
    to = {(owning.PERSON, viewer.uid), (owning.GROUP, owning.HOUSEHOLD),
          *((owning.GROUP, uid) for uid in owning.groups_of(conn, viewer.uid))}
    rows = [r for r in _rows(conn, "shared_by != ?", (viewer.uid,)) if (r["kind"], r["to_uid"]) in to]
    if rows:
        gone = users_offers.put_away(conn, viewer.uid)
        rows = [r for r in rows if ((r["list_name"], r["shared_by"]) in gone) == away]
    marks, mine, found = sensitive.marks(conn), {}, {}
    for row in rows:
        if _works(conn, registry, row, marks, mine):
            details, via = found.setdefault((row["list_name"], row["shared_by"]), (set(), set()))
            details.add(row["detail"])
            via.add((row["kind"], row["to_uid"]))
    parts = []
    for name, info in registry.items():
        for (listed, owner), (details, via) in found.items():
            if listed == name:
                columns = [c for c in info.table.columns.values() if c.name in details]
                parts.append(Part(name, owner, tuple(c.name for c in columns),
                                  frozenset(c.name for c in columns if behind_show(marks, name, c)),
                                  tuple(sorted(via, key=lambda v: v[0] == owning.GROUP))))
    return parts


def read(conn: sqlite3.Connection, registry: dict, part: Part) -> list[dict]:
    """The records of one part: {global_id, values, saved}, oldest first. Only the shared details are read from the file.
    One that waits behind Show is only said to be there (`saved`). A record with none of them filled in is left out, so
    that it is not counted either."""
    info = registry[part.name]
    columns = [info.table.columns[d] for d in part.details]
    asked = [f"({c.name} IS NOT NULL AND {c.name} != '') AS {c.name}" if c.name in part.waits else c.name
             for c in columns if c.type != "links"]
    # main.: this request's own connection reads the list itself as empty for this viewer (users_owners.shade).
    links = {c.name: _links(conn, info, c) for c in columns if c.type == "links"}
    found = []
    for row in conn.execute(f"SELECT {', '.join(['id', 'global_id', *asked])} FROM main.{info.name} "
                            "WHERE deleted_at IS NULL ORDER BY id"):
        values = {c.name: links[c.name].get(row["id"], []) if c.type == "links" else row[c.name] for c in columns}
        saved = {d for d in part.waits if values.pop(d)}
        if saved or any(v not in (None, "", []) for v in values.values()):
            found.append({"global_id": row["global_id"], "values": values, "saved": saved})
    return found


def _links(conn, info, column: Column) -> dict[int, list[int]]:
    found: dict[int, list[int]] = {}
    for row in conn.execute(f"SELECT from_id, to_id FROM main.{join_table_name(info.module.name, info.table.name, column.name)} "
                            "ORDER BY from_id, to_id"):
        found.setdefault(row[0], []).append(row[1])
    return found


def show(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, name, owner, global_id, detail):
    """One shared detail that waits behind Show, after a pressed Show: (part, value), or None when it is not shared with
    this viewer or is not there."""
    part = next((p for p in shared_with(conn, registry, viewer) if (p.name, p.owner) == (name, owner)), None)
    if part is None or detail not in part.waits or not isinstance(global_id, str) or not global_id:
        return None
    info = registry[name]
    if info.table.columns[detail].type == "links":
        row = conn.execute(f"SELECT id FROM main.{name} WHERE global_id = ? AND deleted_at IS NULL", (global_id,)).fetchone()
        return (part, _links(conn, info, info.table.columns[detail]).get(row[0], [])) if row else None
    row = conn.execute(f"SELECT {detail} FROM main.{name} WHERE global_id = ? AND deleted_at IS NULL",
                       (global_id,)).fetchone()
    return (part, row[0]) if row else None


def linked_name(conn: sqlite3.Connection, target, record_id, column: str) -> str:
    """The name of a record in a list the viewer cannot see, when its owner shares the detail that names it."""
    row = conn.execute(f"SELECT {column} FROM main.{target.name} WHERE id = ? AND deleted_at IS NULL",
                       (record_id,)).fetchone()
    return str(row[0]) if row and row[0] not in (None, "") else ""


# ----- the owner's side ----------------------------------------------------------------------------------------------

def given(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer) -> dict[str, dict[tuple[str, str], dict[str, bool]]]:
    """What the viewer shares: {list: {(kind, uid): {detail: whether it is read now}}}. A detail that waits for their
    password, because it was marked sensitive after it was shared, is there with False."""
    marks, mine, found = sensitive.marks(conn), {}, {}
    for row in _rows(conn, "shared_by = ?", (viewer.uid or "",)):
        info = registry.get(row["list_name"])
        if info is not None and row["detail"] in info.table.columns:
            found.setdefault(row["list_name"], {}).setdefault((row["kind"], row["to_uid"]), {})[row["detail"]] = _works(
                conn, registry, row, marks, mine)
    return found


def set_share(conn: sqlite3.Connection, registry: dict, viewer: owning.Viewer, name, to: tuple[str, str], details,
              password=None, actor: str = "person") -> bool:
    """Let `to`, a person or a group, read exactly these details of a list that is only the viewer's; none stops it.
    A sensitive detail they could not read before needs the viewer's password. Stopping never does. One line in
    history. Returns whether anything changed."""
    if viewer.uid is None:
        raise owning.OwnerError(owning.NEEDS_SIGN_IN)
    wanted = set(details)

    def check() -> tuple[dict[str, bool], set[str]]:
        """What was shared before, with whether each was approved, and which of the wanted details need a password."""
        if name not in owned(conn, registry, viewer.uid):
            raise owning.OwnerError(NOT_ONLY_YOURS)
        before = {r["detail"]: bool(r["approved"]) for r in _rows(
            conn, "list_name = ? AND kind = ? AND to_uid = ?", (name, *to))}
        if to == (owning.PERSON, viewer.uid) or (wanted and to not in owning.choices(conn, viewer)):
            raise owning.OwnerError(NOT_SOMEBODY)
        info, marks = registry[name], sensitive.marks(conn)
        offered = {c.name: c for c in shareable(info)}
        if not wanted <= set(offered):
            raise owning.OwnerError(NOT_A_DETAIL)
        return before, {d for d in wanted if asks(marks, info, offered[d])}

    before, private = check()
    checked = set()
    if any(not before.get(d) for d in private):
        users_password.check(conn, viewer.uid, password)
        checked = private
    with db.transaction(conn):
        before, private = check()
        # Marked sensitive between the password and now: kept as not approved, so it is not shown.
        after = {d: d in checked or before.get(d, False) for d in wanted}
        if after == before:
            return False
        conn.execute(f"DELETE FROM {owning.SHARES} WHERE list_name = ? AND kind = ? AND to_uid = ?", (name, *to))
        conn.executemany(f"INSERT INTO {owning.SHARES} (list_name, detail, kind, to_uid, shared_by, approved, shared_at) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?)",
                         [(name, d, *to, viewer.uid, int(ok), owning._now()) for d, ok in sorted(after.items())])
        owning.share_history(conn, actor, name, viewer.uid, to, before, after)
    return True


def history(conn: sqlite3.Connection, viewer: owning.Viewer, limit: int = 30) -> list[dict]:
    """The latest changes to what the viewer shares, newest first. Nobody else's are ever given."""
    found = []
    for r in conn.execute("SELECT at, actor, before, after FROM core__audit WHERE table_name = ? AND action = 'list_share' "
                          "ORDER BY id DESC", (owning.SHARES,)):
        after = json.loads(r["after"])
        if after["owner"] == viewer.uid:
            found.append({"at": r["at"], "actor": r["actor"], "list": after["list"], "to": tuple(after["to"]),
                          "before": json.loads(r["before"])["details"], "after": after["details"]})
            if len(found) == limit:
                break
    return found
