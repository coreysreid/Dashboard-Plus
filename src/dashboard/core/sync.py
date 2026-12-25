"""Permanent record IDs, revisions and the filtered change log (sync stage 1): nothing leaves this computer.

Decision 0100. Every record in every module table gets a random permanent ID (`global_id`) that never
changes, and a revision (`row_revision`) that goes up once for each operation that changes it. Every
create, change, delete and restore also writes a line to `core__sync_changes`, in the same transaction:
the record's permanent ID, its table, the revision before and after, the names of the changed fields and
the values that may travel to another computer of the household later. A value whose column says
`travels = "never"` (or whose `travels_when` rule does not allow it for this row) is never written there:
only its field name is listed as withheld. The household's sharing choices (decision 0140,
`sync_sharing.py`) narrow these rules further: a list writes nothing at all until someone in the household has
said yes to sharing it (decision 0306), and can keep more here, or share more once confirmed.
`core__audit` stays the local history and is never this format.

A link from a shared record to a record whose list stays on this computer is written as the kept-here marker
(`KEPT_LINK`, decision 0304), never as that record's ID; many-to-many pairs into such a list are not written at all.

The ID and revision columns are added to module tables by `prepare`, which the core runs after each
module's own migrations, under that module's own confinement rule (decision 0055), so it can only touch
that module's tables. No module migration adds or fills them, and none can touch the core's tables.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Callable

from dashboard.core import db, migrations
from dashboard.core import sync_sharing as sharing
from dashboard.core.modules import Column, Module
from dashboard.core.schema import join_table_name, table_name, target_table
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.sync")
EXCHANGE_SCHEMA = 1  # the version of the change log and snapshot format below
ID, REVISION = "global_id", "row_revision"
RECORD_ACTIONS = ("create", "update", "delete", "restore")
LOG = "core__sync_changes"
KEPT_LINK = sharing.KEPT_LINK  # decision 0304: {"kept_here": true}, a link to a record kept on this computer


def is_kept_link(value) -> bool:
    """True for the kept-here marker a link carries when its record stays on this computer (decision 0304)."""
    return value == KEPT_LINK


class SyncError(PlainError):
    """Permanent record IDs could not be given safely; nothing was changed."""


def new_id() -> str:
    """A new permanent ID: random (UUID version 4), never made from a name, a row number, a time or a path."""
    return str(uuid.uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _columns(conn, name: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}


def has_identity(conn, name: str) -> bool:
    """True once a table has its permanent ID and revision columns."""
    return {ID, REVISION} <= _columns(conn, name)


# ----- the household's identity and epoch ------------------------------------------------------------

def read_state(conn) -> dict | None:
    """{"household_id", "epoch", "exchange_schema"}, or None before permanent IDs started."""
    try:
        found = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM core__sync_state")}
    except sqlite3.OperationalError:
        return None  # a data file from before decision 0100
    if "household_id" not in found:
        return None
    return {"household_id": found["household_id"], "epoch": int(found.get("epoch", "0")),
            "exchange_schema": int(found.get("exchange_schema", str(EXCHANGE_SCHEMA)))}


def _put(conn, key: str, value: str) -> None:
    conn.execute("INSERT INTO core__sync_state (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO "
                 "UPDATE SET value = excluded.value, updated_at = excluded.updated_at", (key, value, _now()))


def put_state(conn, key: str, value: str) -> None:
    """Keep a short word of this computer's own about a sync, beside the household's identity (decision 0390)."""
    _put(conn, key, value)


def _start_epoch(conn, epoch: int, reason: str, new_ids: int = 0) -> None:
    _put(conn, "epoch", str(epoch))
    conn.execute("INSERT INTO core__sync_epochs (epoch, started_at, reason, new_ids) VALUES (?, ?, ?, ?)",
                 (epoch, _now(), reason, new_ids))


def epochs(conn) -> list[dict]:
    """Every epoch, oldest first, with why it started."""
    return [dict(r) for r in conn.execute("SELECT epoch, started_at, reason, new_ids FROM core__sync_epochs "
                                          "ORDER BY epoch")]


# ----- giving permanent IDs (start-up and restore) -------------------------------------------------------

def _index(name: str) -> str:
    return f"{name}__{ID}__idx"


def _needs_work(conn, module: Module) -> bool:
    for table in module.tables.values():
        name = table_name(module.name, table.name)
        columns = _columns(conn, name)
        if not columns:
            continue
        if not {ID, REVISION} <= columns:
            return True
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = ?", (_index(name),)).fetchone():
            return True
        if conn.execute(f"SELECT 1 FROM {name} WHERE {ID} IS NULL LIMIT 1").fetchone():
            return True
    return False


def _has_records(conn, modules: list[Module]) -> bool:
    for module in modules:
        for table in module.tables.values():
            name = table_name(module.name, table.name)
            if _columns(conn, name) and conn.execute(f"SELECT 1 FROM {name} LIMIT 1").fetchone():
                return True
    return False


def _upgrade(conn, module: Module) -> tuple[int, list[str]]:
    """Give one module's tables their ID and revision columns and an ID for every record (deleted ones too),
    in one transaction, under the module's own confinement rule. Returns (IDs given, tables rebuilt)."""
    plan = {}
    for table in module.tables.values():
        name = table_name(module.name, table.name)
        columns = _columns(conn, name)
        if columns:
            plan[name] = columns
    known = {r[0] for r in conn.execute("SELECT table_name FROM core__sync_tables")}
    rebuilt = [name for name, columns in plan.items() if name in known and ID not in columns]
    given = 0
    with db.transaction(conn):
        conn.set_authorizer(migrations._confined_to(module.name))  # only this module's own tables (0055)
        try:
            for name, columns in plan.items():
                if ID not in columns:
                    conn.execute(f"ALTER TABLE {name} ADD COLUMN {ID} TEXT")
                if REVISION not in columns:
                    conn.execute(f"ALTER TABLE {name} ADD COLUMN {REVISION} INTEGER NOT NULL DEFAULT 0")
                missing = [r[0] for r in conn.execute(f"SELECT id FROM {name} WHERE {ID} IS NULL ORDER BY id")]
                conn.executemany(f"UPDATE {name} SET {ID} = ? WHERE id = ?", [(new_id(), i) for i in missing])
                given += len(missing)
                conn.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS {_index(name)} ON {name}({ID})")
                if conn.execute(f"SELECT 1 FROM {name} WHERE {ID} IS NULL LIMIT 1").fetchone():
                    raise SyncError(f"Some records in {name} could not be given a permanent ID.")
        finally:
            conn.set_authorizer(None)
        now = _now()
        conn.executemany("INSERT OR IGNORE INTO core__sync_tables (table_name, since) VALUES (?, ?)",
                         [(name, now) for name in plan])
    return given, rebuilt


def _upgrade_all(conn, found: list[Module], failures: dict | None) -> tuple[int, list[str]]:
    given, rebuilt = 0, []
    for module in found:
        if not _needs_work(conn, module):
            continue
        try:
            count, again = _upgrade(conn, module)
        except (sqlite3.Error, PlainError) as error:
            if failures is None:
                raise
            failures.setdefault(module.name, []).append(
                f"Its records could not be given permanent IDs, so it was left out and its records were not "
                f"changed. Details: {error}")
            continue
        given += count
        rebuilt += again
    return given, rebuilt


def prepare(conn, found: list[Module], before_change: Callable[[], None] | None = None,
            failures: dict | None = None) -> dict:
    """At start-up, after the migrations: make sure every record of every module in `found` has a
    permanent ID and revision, and that the household has an ID and an epoch.

    Safe to run every time: once done it changes nothing. If records already exist and need IDs,
    `before_change` is called first (start-up makes a backup there). A module whose tables cannot be
    upgraded is added to `failures` and left out, like a module whose migration failed."""
    work = [m for m in found if _needs_work(conn, m)]
    if work and before_change is not None and _has_records(conn, work):
        before_change()
    given, rebuilt = _upgrade_all(conn, work, failures)
    state = read_state(conn)
    with db.transaction(conn):
        if state is None:
            _put(conn, "household_id", new_id())
            _put(conn, "exchange_schema", str(EXCHANGE_SCHEMA))
            _start_epoch(conn, 1, "Permanent record IDs started on this computer.", given)
        elif rebuilt:
            # A module update rebuilt a table without carrying its IDs across: its records have new IDs now,
            # so anything copied before must not be matched to them. A new epoch says so.
            _start_epoch(conn, state["epoch"] + 1, "A module update rebuilt " + ", ".join(rebuilt) +
                         "; its records were given new permanent IDs.", given)
            log.warning("Tables rebuilt without their permanent IDs: %s", ", ".join(rebuilt))
    return {"ids_given": given, "rebuilt": rebuilt}


def after_restore(conn, found: list[Module], previous: dict | None, undo: bool = False) -> dict:
    """On a backup being put back (decision 0079): keep its IDs, give IDs to a backup from before they
    existed, and start a new epoch above both the restored copy's and the records-in-use's (`previous`), so
    an epoch never goes back and nothing from before the restore is mistaken for now."""
    had = read_state(conn)
    given, _ = _upgrade_all(conn, found, None)
    floor = max((previous or {}).get("epoch", 0), (had or {}).get("epoch", 0))
    household = (had or previous or {}).get("household_id") or new_id()
    reason = "Undid a restore." if undo else "Restored a backup."
    if had is None:
        reason += " The backup was from before permanent IDs, so its records were given new ones."
    with db.transaction(conn):
        _put(conn, "household_id", household)
        _put(conn, "exchange_schema", str(EXCHANGE_SCHEMA))
        _start_epoch(conn, floor + 1, reason, given)
    return {"epoch": floor + 1, "ids_given": given}


# ----- the travel rule ---------------------------------------------------------------------------------

def travels(column: Column, row: dict, held: bool = False, rules: "sharing.Rules | None" = None) -> bool:
    """May this column's value in this row travel to another computer of the household? (decision 0100)

    With `rules`, the household's sharing choices for its list decide (decision 0140); with none saved they
    are exactly the module's rule below."""
    if rules is not None:
        return rules.allows(column, row, held)
    if column.travels == "never":
        return False
    if column.travels == "when":
        (other, allowed), = column.travels_when.items()
        return not held and row.get(other) in allowed
    return True


def unreviewed(registry) -> list[str]:
    """Private columns that do not say whether they travel: kept local, and a later exchange must refuse them."""
    return [f"{name}.{c.name}" for name, info in registry.items() for c in info.table.columns.values()
            if not c.travels_reviewed]


def _id_of(conn, name: str, local_id, give: bool = True) -> str | None:
    """The permanent ID of one record, by its local number. Inside a change, one that somehow has none is
    given one now; a read-only caller (`give=False`) gets None instead and writes nothing."""
    if local_id is None or not has_identity(conn, name):
        return None
    row = conn.execute(f"SELECT {ID} FROM {name} WHERE id = ?", (local_id,)).fetchone()
    if row is None:
        return None
    if row[0] or not give:
        return row[0] or None
    found = new_id()
    conn.execute(f"UPDATE {name} SET {ID} = ? WHERE id = ?", (found, local_id))
    return found


def kept_targets(conn, registry, info, saved: dict | None = None) -> set[str]:
    """The lists this list's links point at that stay on this computer (decision 0304): kept here, a health list
    not answered yet, or not in `registry` (its module is off here). A link to this same list is never one: a
    list kept here writes nothing at all."""
    found = set()
    for column in info.table.columns.values():
        if column.type in ("link", "links"):
            target = target_table(info.module.name, column)
            if target != info.name and sharing.target_kept(conn, registry, target, saved):
                found.add(target)
    return found


def _project(conn, info, row: dict, names, held: set, give: bool = True,
             rules: "sharing.Rules | None" = None, kept: set | None = None) -> tuple[dict, list[str]]:
    """The values of `names` that may travel ({field: value}, links as permanent IDs) and the names of
    those that stay on this computer. Many-to-many links are logged as pairs instead. A link into a list in
    `kept` travels as the kept-here marker, never as the linked record's ID (decision 0304)."""
    patch, withheld = {}, []
    for name in names:
        column = info.table.columns[name]
        if not travels(column, row, name in held, rules):
            withheld.append(name)
        elif column.type == "link":
            target = target_table(info.module.name, column)
            if row.get(name) is not None and target in (kept or ()):
                patch[name] = dict(KEPT_LINK)
            else:
                patch[name] = _id_of(conn, target, row.get(name), give)
        elif column.type != "links":
            patch[name] = row.get(name)
    return patch, sorted(withheld)


def _held(conn, name: str, global_id: str) -> set[str]:
    return {r[0] for r in conn.execute("SELECT column_name FROM core__sync_held WHERE table_name = ? AND "
                                       "global_id = ?", (name, global_id))}


def _note_kind_changes(conn, info, global_id: str, row: dict, before: dict, changed: set) -> None:
    """A row whose kind moved from a kind that stays local (such as access instructions) to one that travels
    (such as a medication) keeps its old value on this computer until that value is typed again, so a value
    typed as private never travels just because its label changed (STAGE1.md, decision 0100). The other way
    round needs nothing here: the value simply stops travelling."""
    for column in info.table.columns.values():
        if column.travels != "when":
            continue
        if column.name in changed:
            conn.execute("DELETE FROM core__sync_held WHERE table_name = ? AND global_id = ? AND column_name = ?",
                         (info.name, global_id, column.name))
            continue
        (other, allowed), = column.travels_when.items()
        if other not in changed or other not in before:
            continue
        if before[other] not in allowed and row.get(other) in allowed and row.get(column.name) not in (None, ""):
            conn.execute("INSERT OR IGNORE INTO core__sync_held (table_name, global_id, column_name, since) "
                         "VALUES (?, ?, ?, ?)", (info.name, global_id, column.name, _now()))


def held_details(conn, registry, table: str | None = None, record_id: int | None = None) -> list[dict]:
    """The details held on this computer that would travel now if they were not held (decision 0303): a record
    still there whose kind is now one that is shared. Each is {table, id, column, choice, kind, since}: names and
    numbers only. The held value itself is never read here, so no page built from this can show it."""
    try:
        rows = conn.execute("SELECT table_name, global_id, column_name, since FROM core__sync_held "
                            "ORDER BY since, table_name, global_id, column_name").fetchall()
    except sqlite3.OperationalError:  # a data file from before stage 1
        return []
    found = []
    for name, global_id, column_name, since in rows:
        info = registry.get(name)
        if table is not None and name != table:
            continue
        column = info.table.columns.get(column_name) if info is not None else None
        if column is None or column.travels != "when" or not has_identity(conn, name):
            continue
        (other, allowed), = column.travels_when.items()
        row = conn.execute(f"SELECT id, {other} AS kind FROM {name} WHERE {ID} = ? AND deleted_at IS NULL",
                           (global_id,)).fetchone()
        if row is None or row["kind"] not in allowed or (record_id is not None and row["id"] != record_id):
            continue
        found.append({"table": name, "id": row["id"], "column": column_name, "choice": other, "kind": row["kind"],
                      "since": since})
    return found


# ----- writing the change log ----------------------------------------------------------------------------

def record(conn, info, record_id: int, action: str, before, after, effect: bool = False,
           at: str | None = None, registry=None) -> None:
    """Write (or extend) this operation's change-log line for one record, inside the caller's transaction.

    Called by Records for every create, change, delete and restore, right after the row is written. A record
    touched twice by one operation (an item and its first batch) keeps one line and one revision step.
    `effect` marks changes worked out from another record (an item's amount from its batches): a later
    exchange recomputes these rather than applying them as separate edits. `registry` says which lists are in
    use, so a link into a list kept here is written as the kept-here marker; without it every link into another
    list is (decision 0304, fails closed)."""
    if action not in RECORD_ACTIONS or not has_identity(conn, info.name):
        return
    state = read_state(conn)
    if state is None:
        return
    found = conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
    if found is None:
        return
    row = dict(found)
    global_id = row[ID] or _id_of(conn, info.name, record_id)
    declared = info.table.columns
    now_changed = {k for k in (after or {}) if k in declared} if action in ("create", "update") else set()
    shared = sharing.rules(conn, info)  # the household's choices, or the module's rule (decision 0140)
    if sharing.kept_here(shared.list):  # also a health list not answered yet (decision 0145)
        # Only on this computer: no line at all, so another computer does not even learn the record exists.
        # A value typed under a kind that stays here is still held, in case the list is shared later.
        if action == "update":
            _note_kind_changes(conn, info, global_id, row, before or {}, now_changed)
        return
    operation = db.current_operation(conn) or new_id().replace("-", "")
    prior = conn.execute(f"SELECT * FROM {LOG} WHERE operation_id = ? AND table_name = ? AND global_id = ? "
                         f"AND target_id = ''", (operation, info.name, global_id)).fetchone()
    if prior is not None:
        base, revision = prior["base_revision"], prior["revision"]
        changed = set(json.loads(prior["columns"])) | now_changed
        if prior["action"] == "create" and action == "update":
            action = "create"  # a record made and then worked on by one operation is still one new record
        effect = bool(prior["effect"]) and effect
    else:
        base = row[REVISION] or 0
        revision = base + 1
        conn.execute(f"UPDATE {info.name} SET {REVISION} = ? WHERE id = ?", (revision, record_id))
        changed = now_changed
    if action == "update":
        _note_kind_changes(conn, info, global_id, row, before or {}, now_changed)
    held = _held(conn, info.name, global_id)
    if action == "create":
        names = list(declared)
    elif action == "update":
        names = sorted(changed)
    else:
        names = []
    kept = kept_targets(conn, registry, info)
    patch, withheld = _project(conn, info, row, names, held, rules=shared, kept=kept)
    when = at or _now()
    values = (action, json.dumps(sorted(changed)), json.dumps(patch, sort_keys=True), json.dumps(withheld),
              int(effect))
    if prior is not None:
        conn.execute(f"UPDATE {LOG} SET action = ?, columns = ?, patch = ?, withheld = ?, effect = ? WHERE seq = ?",
                     values + (prior["seq"],))
    else:
        conn.execute(f"INSERT INTO {LOG} (epoch, operation_id, table_name, global_id, base_revision, revision, "
                     f"action, columns, patch, withheld, effect, exchange_schema, at) "
                     f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (state["epoch"], operation, info.name, global_id, base, revision) + values +
                     (EXCHANGE_SCHEMA, when))
    _record_pairs(conn, info, row, global_id, operation, state, base, revision, before, after, now_changed, when,
                  shared, kept)


def _record_pairs(conn, info, row, global_id, operation, state, base, revision, before, after, changed, when,
                  rules=None, kept=()):
    """A many-to-many link (such as a document's copy places) is logged pair by pair, as the two records'
    permanent IDs; adding a pair that is already there adds nothing. A pair into a list kept here is not
    written at all (decision 0304): its full copy brings it when that list is shared."""
    for name in sorted(changed):
        column = info.table.columns[name]
        if column.type != "links" or not travels(column, row, rules=rules) or \
                target_table(info.module.name, column) in kept:
            continue
        old, new = set((before or {}).get(name) or []), set((after or {}).get(name) or [])
        join, target = join_table_name(info.module.name, info.table.name, name), target_table(info.module.name, column)
        for action, ids in (("link", new - old), ("unlink", old - new)):
            for local_id in sorted(ids):
                other = _id_of(conn, target, local_id)
                if other is None:
                    continue
                conn.execute(
                    f"INSERT INTO {LOG} (epoch, operation_id, table_name, global_id, target_id, base_revision, "
                    f"revision, action, columns, patch, withheld, effect, exchange_schema, at) "
                    f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '{{}}', '[]', 0, ?, ?) "
                    f"ON CONFLICT(operation_id, table_name, global_id, target_id) DO UPDATE SET action = excluded.action",
                    (state["epoch"], operation, join, global_id, other, base, revision, action,
                     json.dumps([name]), EXCHANGE_SCHEMA, when))


# ----- reading it back (offline only in stage 1) -----------------------------------------------------------

def changes(conn, after_seq: int = 0, limit: int = 500) -> list[dict]:
    """The change log after `after_seq`, oldest first: what a later stage would send, in its order."""
    rows = conn.execute(f"SELECT * FROM {LOG} WHERE seq > ? ORDER BY seq LIMIT ?", (after_seq, max(1, limit)))
    found = []
    for r in rows:
        entry = dict(r)
        for key in ("columns", "patch", "withheld"):
            entry[key] = json.loads(entry[key])
        found.append(entry)
    return found


def snapshot(conn, registry, agreed: dict | None = None) -> dict:
    """Every record (deleted ones as tombstones) and many-to-many pair, filtered by the travel rule exactly
    as the change log is: the full copy a later stage would send first. Built offline; nothing is sent.
    A link into a list kept here is the kept-here marker, a pair into one is left out, and a reminder move is
    in only when both its lists are shared (decision 0304).

    With `agreed` (a pairing's consent rules, decision 0302) the copy follows those rules instead of today's
    choices, so it is exactly what was agreed; anything the household has kept here since stays out too. A
    list kept here by either counts as kept for the links into it as well."""
    state = read_state(conn) or {}
    records, pairs = [], []
    frozen = {}
    if agreed is not None:
        frozen = {name: sharing.stricter(sharing.rules(conn, info), sharing.agreed_rules(info, agreed))
                  for name, info in registry.items()}
    kept_by_agreement = {name for name, rules in frozen.items() if sharing.kept_here(rules.list)}
    for name, info in registry.items():
        # decision 0140: a list kept on this computer is not in the copy
        shared = frozen[name] if agreed is not None else sharing.rules(conn, info)
        if not has_identity(conn, name) or sharing.kept_here(shared.list):
            continue
        kept = kept_targets(conn, registry, info) | (kept_by_agreement - {name})
        held: dict[str, set] = {}
        for r in conn.execute("SELECT global_id, column_name FROM core__sync_held WHERE table_name = ?", (name,)):
            held.setdefault(r[0], set()).add(r[1])
        names = [c for c, col in info.table.columns.items() if col.type != "links"]
        ids = {}
        for found in conn.execute(f"SELECT * FROM {name} ORDER BY id").fetchall():
            row = dict(found)
            ids[row["id"]] = row[ID]
            values, withheld = _project(conn, info, row, names, held.get(row[ID], set()), give=False,
                                        rules=shared, kept=kept)
            records.append({"table": name, "id": row[ID], "revision": row[REVISION],
                            "deleted": bool(row["deleted_at"]), "values": values, "withheld": withheld})
        for column in info.table.columns.values():
            target = target_table(info.module.name, column) if column.type == "links" else None
            if column.type != "links" or not travels(column, {}, rules=shared) or target in kept:
                continue
            join = join_table_name(info.module.name, info.table.name, column.name)
            for pair in conn.execute(f"SELECT from_id, to_id FROM {join} ORDER BY from_id, to_id").fetchall():
                pairs.append({"table": join, "from": ids.get(pair[0]), "to": _id_of(conn, target, pair[1], False)})
    moves = _reminder_moves(conn, registry)
    if agreed is not None:  # decision 0302: no move that names a record of a list kept here by the agreement
        moves = [m for m in moves if all(t in frozen and t not in kept_by_agreement
                                         for t in (m["from_table"], m["to_table"]))]
    found = {"exchange_schema": EXCHANGE_SCHEMA, "household_id": state.get("household_id"),
             "epoch": state.get("epoch"), "records": records, "pairs": pairs,
             # which records were moved to remind from another list, by permanent IDs only (decision 0117)
             "reminder_moves": moves}
    if agreed is not None:
        found["rules"] = "agreed"
    return found


def _reminder_moves(conn, registry) -> list[dict]:
    """The reminder moves whose two lists are both in use and shared (decision 0304): a move that names a list
    kept here, a health list not answered yet or a module that is off here is left out, IDs and list name alike."""
    from dashboard.core import reminder_moves  # imported here: it builds on the record service
    return [m for m in reminder_moves.snapshot(conn)
            if not sharing.target_kept(conn, registry, m["from_table"])
            and not sharing.target_kept(conn, registry, m["to_table"])]


def relink(conn, registry, tables) -> dict:
    """Decision 0304: when lists that were kept here are shared again, the links into them that travelled as the
    kept-here marker, now as permanent IDs: {"records": [{"table", "id", "values": {link: ID}}], "pairs": [...]}.
    A later stage sends this with those lists' full copy, so each link is reconnected. Empty for a list still
    kept here. Built offline; nothing is sent."""
    wanted = {t for t in tables if not sharing.target_kept(conn, registry, t)}
    found, pairs = [], []
    for name, info in registry.items():
        shared = sharing.rules(conn, info)
        if not wanted or not has_identity(conn, name) or sharing.kept_here(shared.list):
            continue
        links = [c for c in info.table.columns.values() if c.type in ("link", "links")
                 and target_table(info.module.name, c) in wanted and target_table(info.module.name, c) != name]
        held: dict[str, set] = {}
        for r in conn.execute("SELECT global_id, column_name FROM core__sync_held WHERE table_name = ?", (name,)):
            held.setdefault(r[0], set()).add(r[1])
        singles = [c.name for c in links if c.type == "link"]
        for found_row in conn.execute(f"SELECT * FROM {name} ORDER BY id").fetchall() if singles else []:
            row = dict(found_row)
            values, _ = _project(conn, info, row, singles, held.get(row[ID], set()), give=False, rules=shared)
            values = {k: v for k, v in values.items() if v is not None}
            if values:
                found.append({"table": name, "id": row[ID], "values": values})
        for column in links:
            if column.type != "links" or not travels(column, {}, rules=shared):
                continue
            join = join_table_name(info.module.name, info.table.name, column.name)
            target = target_table(info.module.name, column)
            for pair in conn.execute(f"SELECT from_id, to_id FROM {join} ORDER BY from_id, to_id").fetchall():
                pairs.append({"table": join, "from": _id_of(conn, name, pair[0], False),
                              "to": _id_of(conn, target, pair[1], False)})
    return {"records": found, "pairs": pairs}


def check(conn, registry, every_list: bool = True) -> list[str]:
    """Everything that would stop a later exchange, in plain words; empty when all is well. Fails closed:
    a table without IDs, a missing or repeated ID, a link to nothing, a table no module declares, or a
    private column that does not say whether it travels. `every_list` False is for a registry that leaves lists out on
    purpose (those another person cannot see, or that are switched off), which are then not a problem."""
    problems = []
    joins = set()
    for name, info in registry.items():
        joins |= {join_table_name(info.module.name, info.table.name, c.name)
                  for c in info.table.columns.values() if c.type == "links"}
        for column in info.table.columns.values():  # a pair that names a record that is not there
            if column.type == "links":
                join = join_table_name(info.module.name, info.table.name, column.name)
                target = target_table(info.module.name, column)
                if column.optional and not _columns(conn, target):
                    continue  # an optional module that is not installed (decision 0115): nothing to point at
                if conn.execute(f"SELECT 1 FROM {join} AS p LEFT JOIN {name} AS a ON a.id = p.from_id "
                                f"LEFT JOIN {target} AS b ON b.id = p.to_id "
                                f"WHERE a.id IS NULL OR b.id IS NULL LIMIT 1").fetchone():
                    problems.append(f"{join} has a pair that points at a record that is not there.")
        if not has_identity(conn, name):
            problems.append(f"{name} has no permanent IDs.")
            continue
        if conn.execute(f"SELECT 1 FROM {name} WHERE {ID} IS NULL OR {ID} = '' LIMIT 1").fetchone():
            problems.append(f"{name} has records without a permanent ID.")
        if conn.execute(f"SELECT 1 FROM {name} GROUP BY {ID} HAVING COUNT(*) > 1 LIMIT 1").fetchone():
            problems.append(f"{name} has two records with the same permanent ID.")
        for column in info.table.columns.values():
            if column.type == "link":
                target = target_table(info.module.name, column)
                if column.optional and not _columns(conn, target):
                    continue  # an optional module that is not installed (decision 0115): nothing to point at
                if conn.execute(f"SELECT 1 FROM {name} AS a LEFT JOIN {target} AS b ON b.id = a.{column.name} "
                                f"WHERE a.{column.name} IS NOT NULL AND b.id IS NULL LIMIT 1").fetchone():
                    problems.append(f"{name}.{column.name} points at a record that is not there.")
    for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE '%\\_\\_%' "
                                "ESCAPE '\\' AND name NOT LIKE 'core\\_\\_%' ESCAPE '\\'").fetchall():
        if every_list and name not in registry and name not in joins:
            problems.append(f"{name} is not declared by any module in use, so it cannot be shared.")
    problems += [f"{c} is private and does not say whether it travels." for c in unreviewed(registry)]
    return problems


def before_pairing(conn, registry, every_list: bool = True) -> list[str]:
    """Everything that would stop a pairing's first exchange, in plain words: what `check` finds, and each list
    nobody in the household has answered "Share them or keep them here?" for yet (decision 0145 point 5, decisions
    0302 and 0306). `check` itself is unchanged, so the screens and tests that read it see what they always did."""
    return check(conn, registry, every_list) + [
        f"{name} holds health details and nobody has answered \"Share them or keep them here?\" for it yet."
        if registry[name].table.health else
        f"{name}: nobody in the household has said yet whether it may go to another computer."
        for name in sharing.unanswered(conn, registry)]
