"""Erase for good (decision 0335): scrub one deleted record's values from the record and its history, only while the household allows it.

An ordinary delete keeps everything and can be undone. This is the separate step after it, for one record at a time,
that cannot. It is off until the household's choice on Settings says on (`allowed` is the only gate, so a later
per-person admin role decides who may call `set_allowed`, and no saved data changes). What stays is that the record
was there, who did what and when, and one line saying it was erased. What goes is every value: in the record, its
history, the suggestions it came from, the change log kept for later sharing, and the copies this program made of
them in other places it knows (`_scrub_copies`). Backups are files of their own and are not changed here.
"""
from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import dataclass, field

from dashboard.core import db, naming, settings, sync, sync_consent
from dashboard.core import sync_sharing as sharing
from dashboard.core.records import RecordNotFound, Records, TableInfo
from dashboard.core.schema import SYSTEM_COLUMN_NAMES, join_table_name, target_table
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.erase")
CHOICE = "erase_for_good"  # the household choice (settings.HOUSEHOLD_CHOICES): "off" until someone says "on"
ACTION = naming.ERASED_ACTION  # the audit line that says a record was erased; it holds no value
CHOICE_ACTION = "erase_choice"
MARK = {"_erased": True}  # what each scrubbed side of a history line holds instead of its values
WORD = "ERASE"

OFF = ("Erase for good is switched off for this household, so nothing was erased. Every deleted record is kept and can "
       "be brought back. It can be switched on in Settings, under Erase for good.")
NOT_DELETED = "Only a deleted record can be erased for good. Delete this one first. Nothing was erased."
ALREADY = "This record was already erased for good."
SHARED = ("This list is part of what you agreed to share with another computer, which may hold its own copy. Erasing "
          "it here would not erase it there, so nothing was erased. Erasing on every computer at once comes later.")
TYPE_IT = f"Type {WORD} in capital letters to erase this record. Nothing was erased."


class EraseRefused(PlainError):
    """The record could not be erased, with the plain reason. Nothing was changed."""


@dataclass
class Plan:
    """What erasing one record would do: counts and names of other records only, never a value of this one."""
    entries: int  # this record's history lines, all scrubbed
    with_it: list[tuple[TableInfo, int]] = field(default_factory=list)  # deleted with it; each keeps its own details
    links: int = 0  # records not deleted that still link to it; they will say "Erased record"
    on_the_list: bool = False  # this person is also named in Who uses Dashboard Plus, which is kept apart


# ----- the household's choice ------------------------------------------------------------------------------

def allowed(conn: sqlite3.Connection) -> bool:
    """True only while the household's choice says on. Asked again inside the erase itself."""
    return settings.household_choice(conn, CHOICE) == "on"


def set_allowed(conn: sqlite3.Connection, choice: str, actor: str = "person") -> None:
    """Save the choice and its line in history (who, when, on or off) together or not at all; no change, no line."""
    if choice not in settings.HOUSEHOLD_CHOICES[CHOICE]:
        raise ValueError(f"Unknown choice '{choice}'.")
    with db.transaction(conn):
        before = settings.household_choice(conn, CHOICE)
        if choice == before:
            return
        settings.write(conn, f"household.{CHOICE}", choice)
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, ?, ?, 'core__settings', 0, ?, ?)",
                     (settings.now(), actor, CHOICE_ACTION, json.dumps({CHOICE: before}), json.dumps({CHOICE: choice})))


# ----- looking, before anything changes --------------------------------------------------------------------

def _agreed_to_share(conn, info: TableInfo) -> bool:
    """True if any pairing yes ever kept here covers this list: another computer may then hold a copy."""
    return any(not sharing.kept_here(sharing.agreed_rules(info, consent["rules"]).list)
               for consent in sync_consent.consents(conn))


def _check(store: Records, info: TableInfo, record_id: int) -> dict:
    """The record's stored row, or a refusal in plain words."""
    if not allowed(store.conn):
        raise EraseRefused(OFF)
    row = store.conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
    if row is None:
        raise RecordNotFound("That record does not exist.")
    if not row["deleted_at"]:
        raise EraseRefused(NOT_DELETED)
    if naming.erased_at(store.conn, info.name, record_id):
        raise EraseRefused(ALREADY)
    if _agreed_to_share(store.conn, info):
        raise EraseRefused(SHARED)
    return dict(row)


def offered(store: Records, info: TableInfo, record: dict) -> bool:
    """Whether this record's page shows the button."""
    try:
        _check(store, info, record["id"])
    except PlainError:
        return False
    return True


def plan(store: Records, name: str, record_id: int) -> Plan:
    """What the confirmation page says; changes nothing. Refused exactly as the erase would be."""
    info, conn = store.info(name), store.conn
    row = _check(store, info, record_id)
    found = Plan(conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name = ? AND record_id = ?",
                              (info.name, record_id)).fetchone()[0])
    for line in conn.execute(
            "SELECT table_name, record_id FROM core__audit WHERE action = 'delete' AND id IN (SELECT MAX(id) FROM "
            "core__audit WHERE action = 'delete' GROUP BY table_name, record_id) AND json_extract(after, '$.with') = ? "
            "AND NOT (table_name = ? AND record_id = ?) ORDER BY id",
            (f"{info.name}:{record_id}", info.name, record_id)).fetchall():
        other = store.registry.get(line["table_name"])
        if other is not None and conn.execute(f"SELECT 1 FROM {other.name} WHERE id = ? AND deleted_at IS NOT NULL",
                                              (line["record_id"],)).fetchone():
            found.with_it.append((other, line["record_id"]))
    for other in store.registry.values():
        for column in other.table.columns.values():
            if column.type not in ("link", "links") or target_table(other.module.name, column) != info.name:
                continue
            if column.type == "link":
                sql = f"SELECT COUNT(*) FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL"
            else:
                join = join_table_name(other.module.name, other.table.name, column.name)
                sql = (f"SELECT COUNT(*) FROM {join} AS j JOIN {other.name} AS o ON o.id = j.from_id "
                       f"WHERE j.to_id = ? AND o.deleted_at IS NULL")
            found.links += conn.execute(sql, (record_id,)).fetchone()[0]
    if row.get(sync.ID):
        found.on_the_list = conn.execute("SELECT 1 FROM core__users WHERE people_global_id = ?",
                                         (row[sync.ID],)).fetchone() is not None
    return found


# ----- erasing ---------------------------------------------------------------------------------------------

def erase(store: Records, name: str, record_id: int, typed: str, actor: str = "person") -> bool:
    """Erase one deleted record for good, all of it or nothing. Returns True once the data file was also tidied so
    that no unused part of it still holds the old text; False if only that last tidy could not be done now."""
    store._check_actor(actor)
    if actor != "person" and not actor.startswith("user:"):
        raise EraseRefused("Only a person using this program can erase a record for good. Nothing was erased.")
    info, conn = store.info(name), store.conn
    conn.execute("PRAGMA secure_delete = ON")  # what is replaced is overwritten with zeros, not left in the file
    with db.transaction(conn):
        row = _check(store, info, record_id)
        if (typed or "").strip() != WORD:
            raise EraseRefused(TYPE_IT)
        _scrub_record(conn, info, record_id)
        lines = _scrub_history(conn, info.name, record_id)
        _scrub_copies(store, info, record_id)
        _scrub_change_log(conn, info, row.get(sync.ID))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, ?, ?, ?, ?, NULL, ?)",
                     (store.clock(), actor, ACTION, info.name, record_id, json.dumps(dict(MARK, entries=lines))))
    return _compact(conn)


def _compact(conn) -> bool:
    """Rebuild the data file, so text left in its unused parts by earlier changes is gone too. SQLite does this all
    or nothing; if it cannot now (another page is reading, or the drive is full) the erase itself still stands."""
    views = []
    try:
        # While a list is hidden from whoever erases, views stand in front of tables (users_owners.shade), and SQLite
        # refuses to rebuild a file under them: they step aside for the rebuild and are put back (decision 0387).
        views = conn.execute("SELECT name, sql FROM sqlite_temp_master WHERE type = 'view'").fetchall()
        for name, _ in views:
            conn.execute(f'DROP VIEW temp."{name}"')
        conn.execute("VACUUM")
        return True
    except sqlite3.Error as error:
        log.warning("The data file could not be tidied after an erase (%s)", type(error).__name__)
        return False
    finally:
        for name, sql in views:
            conn.execute(f'DROP VIEW IF EXISTS temp."{name}"')
            conn.execute(re.sub(r"^CREATE (?:TEMP )?VIEW", "CREATE TEMP VIEW", sql))


def _scrub_record(conn, info: TableInfo, record_id: int) -> None:
    """Empty every column a module declared, retired ones too, and the lists of links this record held."""
    keep = SYSTEM_COLUMN_NAMES | {sync.ID, sync.REVISION}
    named = naming.name_column(info)
    values = {}
    for column in conn.execute(f"PRAGMA table_info({info.name})").fetchall():
        if column["name"] in keep:
            continue
        if named is not None and column["name"] == named.name:
            values[column["name"]] = naming.ERASED
        else:  # no module column is NOT NULL today; one a later migration makes so gets an empty value instead
            values[column["name"]] = None if not column["notnull"] else 0 if column["type"] != "TEXT" else ""
    if values:
        conn.execute(f"UPDATE {info.name} SET {', '.join(f'{c} = ?' for c in values)} WHERE id = ?",
                     [*values.values(), record_id])
    for column in info.table.columns.values():
        if column.type == "links":
            conn.execute(f"DELETE FROM {join_table_name(info.module.name, info.table.name, column.name)} "
                         f"WHERE from_id = ?", (record_id,))


def _scrub_history(conn, name: str, record_id: int) -> int:
    """Every history line of the record keeps its time, who and what kind of change; both sides lose their values."""
    from dashboard.core import tidy
    mark = json.dumps(MARK)
    lines = conn.execute("SELECT id, action, before, after FROM core__audit WHERE table_name = ? AND record_id = ?",
                         (name, record_id)).fetchall()
    for line in lines:
        before, after = mark if line["before"] else None, mark if line["after"] else None
        if line["action"] == tidy.TIDY and line["after"]:  # its page still lists it, as one whose value was forgotten
            told = json.loads(line["after"])
            before = json.dumps(dict(MARK, **{tidy.FORGOTTEN: True}))
            after = json.dumps(dict(MARK, columns={}, **{k: told.get(k) for k in ("kind", "choice", "field")}))
        elif line["action"] == tidy.UNDO:
            before = line["before"]  # only the number of the line it undid
        conn.execute("UPDATE core__audit SET before = ?, after = ? WHERE id = ?", (before, after, line["id"]))
    return len(lines)


def _scrub_copies(store: Records, info: TableInfo, record_id: int) -> None:
    """The other places this program copied the record's values to when it was made or changed."""
    conn = store.conn
    # The suggestion, imported row or receipt line it came from, and suggested changes to it, waiting ones too.
    conn.execute("UPDATE main.core__proposals SET values_json = '{}', source_json = NULL, reason = NULL, "
                 "before_json = CASE WHEN before_json IS NULL THEN NULL ELSE '{}' END, "
                 "decided_at = CASE WHEN status = 'pending' THEN ? ELSE decided_at END, "
                 "status = CASE WHEN status = 'pending' THEN 'rejected' ELSE status END "
                 "WHERE table_name = ? AND record_id = ?", (store.clock(), info.name, record_id))
    # A button on another record that made this one, such as Mark done or Received, kept the answers typed for it.
    for line in conn.execute("SELECT id, after FROM core__audit WHERE json_valid(after) AND "
                             "json_extract(after, '$.added_table') = ? AND json_extract(after, '$.added') = ?",
                             (info.name, record_id)).fetchall():
        after = json.loads(line["after"])
        for key in ("answers", "copied"):
            if key in after:
                after[key] = {}
        for key in ("amount", "unit", "day"):
            if key in after:
                after[key] = None
        if after.get("words"):
            after["words"] = "used a button that added a record, erased for good since"
        conn.execute("UPDATE core__audit SET after = ? WHERE id = ?", (json.dumps(after, sort_keys=True), line["id"]))
    from dashboard.core import shopping, unit_change
    if (item := shopping.tables(store.registry)[1]) is not None and item.name == info.name:  # an item's name (0177)
        conn.execute("UPDATE main.core__shopping_lines SET words = ? WHERE item_id = ?", (naming.ERASED, record_id))
    for owner in store.registry.values():  # Change unit listed each batch's amount, for Undo (decision 0163)
        batches = unit_change._batches_info(store, owner) if owner.table.unit_change else None
        if batches is None or batches.name != info.name:
            continue
        for line in conn.execute("SELECT id, after FROM core__audit WHERE table_name = ? AND action = ?",
                                 (owner.name, unit_change.KIND)).fetchall():
            after = json.loads(line["after"] or "{}")
            kept = [b for b in after.get("batches", []) if b.get("id") != record_id]
            if len(kept) != len(after.get("batches", [])):
                conn.execute("UPDATE core__audit SET after = ? WHERE id = ?",
                             (json.dumps(dict(after, batches=kept), sort_keys=True), line["id"]))


def _scrub_change_log(conn, info: TableInfo, global_id: str | None) -> None:
    """The change log kept for later sharing (decision 0100): nothing has been sent, so its values go here too."""
    if not global_id:
        return
    for line in conn.execute(f"SELECT seq, patch, withheld FROM {sync.LOG} WHERE table_name = ? AND global_id = ?",
                             (info.name, global_id)).fetchall():
        names = sorted(set(json.loads(line["withheld"])) | set(json.loads(line["patch"])))
        conn.execute(f"UPDATE {sync.LOG} SET patch = '{{}}', withheld = ? WHERE seq = ?",
                     (json.dumps(names), line["seq"]))
    for column in info.table.columns.values():
        if column.type == "links":
            conn.execute(f"DELETE FROM {sync.LOG} WHERE table_name = ? AND global_id = ?",
                         (join_table_name(info.module.name, info.table.name, column.name), global_id))
    conn.execute("DELETE FROM core__sync_held WHERE table_name = ? AND global_id = ?", (info.name, global_id))
    for table in ("core__sync_base", "core__sync_unconfirmed", "core__sync_choices"):  # marks and values from a sync (0381)
        conn.execute(f"DELETE FROM {table} WHERE list_name = ? AND global_id = ?", (info.name, global_id))


# ----- what an erased record can no longer do ----------------------------------------------------------------

def restore_problem(store: Records, info: TableInfo, row: dict) -> str | None:
    """Why this deleted record can't be brought back: it, a record it links to or the one it was deleted with was
    erased for good."""
    if naming.erased_at(store.conn, info.name, row["id"]):
        return "This record was erased for good, so there is nothing to bring back."
    for column in info.table.columns.values():
        if column.type == "link" and row.get(column.name) is not None and \
                naming.erased_at(store.conn, target_table(info.module.name, column), row[column.name]):
            return (f"Its “{store._label(info, column.name)}” was erased for good, so this record can't come back "
                    f"with it.")
    line = store.conn.execute("SELECT json_extract(after, '$.with') FROM core__audit WHERE action = 'delete' AND "
                              "table_name = ? AND record_id = ? ORDER BY id DESC LIMIT 1",
                              (info.name, row["id"])).fetchone()
    table, _, number = str(line[0] or "").rpartition(":") if line else ("", "", "")
    if table and number.isdigit() and naming.erased_at(store.conn, table, int(number)):  # a feeding's own Stock out
        return "The record it was deleted with was erased for good, so this one can't come back without it."
    return None
