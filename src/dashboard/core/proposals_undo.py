"""Undo on Review (decision 0164): one press takes off exactly what an acceptance added, or puts rejected rows back.

Each acceptance (one row and the rows it needed, or one group of Accept all or Accept ticked) is one transaction.
Inside it, `note_accepted` writes one history entry naming every record that transaction created, read from the
history lines it wrote itself, so a new batch or first batch made along the way is named too. Undo deletes exactly
those records (each kept in history and restorable, as every delete is) and puts the suggestions back as waiting.

Undo never removes something the person changed afterwards: it is refused, changing nothing, once any created
record was edited, deleted, linked to or used since (a Stock out that took from its batch writes a history line on
that batch, and a record pointing at it is a dependant). A rejection is put back the same way, once.

An accepted change to a record already there (decision 0173) is undone by putting back the values its changed fields
had before, through the normal record checks, and only while that record has no history line since: Undo never
writes an old value over something changed afterwards."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from dashboard.core import db
from dashboard.core.records import Records, ValidationError
from dashboard.core.schema import join_table_name, target_table
from dashboard.errors import PlainError

ACCEPTED = "review_accept"  # one acceptance: the suggestions it decided and the records it created
REJECTED = "review_reject"  # one rejection press: the suggestions it decided
UNDONE = "review_undo"  # one per acceptance or rejection put back, so a second press finds it
MAX_UNDO = 500  # summaries one Undo press may name (Accept all writes one for each group)

ALREADY = "That was already undone. Nothing more changed."
GONE = "That can no longer be undone. Nothing was changed."
CHANGED = ("Nothing was undone: {n} {what} added then {verb} changed, linked or used since, and Undo never removes "
           "something you changed afterwards. Open {it} to change or delete {it_short} on {its} own.")
DECIDED = "Nothing was undone: one of these suggestions was decided again since. Check Review."


class UndoRefused(PlainError):
    """Undo would not put things back exactly, so nothing was changed. `code` names the reason for the page."""

    def __init__(self, code: str, message: str, count: int = 0):
        super().__init__(message)
        self.code, self.count = code, count


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def mark(conn: sqlite3.Connection) -> int:
    """The newest history line now: what an acceptance writes after it is its own (inside BEGIN IMMEDIATE)."""
    return conn.execute("SELECT COALESCE(MAX(id), 0) FROM core__audit").fetchone()[0]


def _write(conn, action: str, after: dict, batch_id: int | None = None) -> int:
    return conn.execute(
        "INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after, batch_id) "
        "VALUES (?, 'person', ?, 'core__proposals', 0, NULL, ?, ?)",
        (_now(), action, json.dumps(after, sort_keys=True), batch_id)).lastrowid


def note_accepted(conn: sqlite3.Connection, since: int, proposal_ids: list[int], batch_id: int,
                  changed: list | None = None) -> int:
    """Inside the acceptance's own transaction: name what it decided and every record it created. Returns its id.

    `changed` names an accepted change instead (decision 0173): [[table, record id, suggestion id]]."""
    created = [[r[0], r[1]] for r in conn.execute(
        "SELECT table_name, record_id FROM core__audit WHERE id > ? AND action = 'create' ORDER BY id", (since,))]
    after = {"proposals": list(proposal_ids), "created": created, "upto": mark(conn)}
    if changed:
        after["changed"] = [list(c) for c in changed]
    return _write(conn, ACCEPTED, after, batch_id)


def note_rejected(conn: sqlite3.Connection, proposal_ids: list[int]) -> int | None:
    """After a rejection press: name the suggestions it rejected, so one Undo can put them back. None if none."""
    if not proposal_ids:
        return None
    with db.transaction(conn):
        return _write(conn, REJECTED, {"proposals": list(proposal_ids), "upto": mark(conn)})


def _summaries(conn, ids) -> list[dict]:
    found = []
    for summary_id in list(dict.fromkeys(ids))[:MAX_UNDO]:
        row = conn.execute("SELECT id, action, after FROM core__audit WHERE id = ? AND action IN (?, ?) "
                           "AND table_name = 'core__proposals'", (summary_id, ACCEPTED, REJECTED)).fetchone()
        if row is None:
            raise UndoRefused("undo_gone", GONE)
        undone = conn.execute("SELECT 1 FROM core__audit WHERE action = ? AND json_extract(after, '$.undoes') = ?",
                              (UNDONE, row["id"])).fetchone() is not None
        found.append({"id": row["id"], "kind": row["action"], "undone": undone, **json.loads(row["after"])})
    if not found or len({f["kind"] for f in found}) != 1:
        raise UndoRefused("undo_gone", GONE)
    return found


def _changed_records(store: Records, found: list[dict]) -> int:
    """How many records these acceptances created were edited, deleted, linked to or used since."""
    conn, created = store.conn, {(t, r) for f in found for t, r in f["created"]}
    changed = set()
    for summary in found:
        for table, record_id in summary["created"]:
            info = store.registry.get(table)
            if info is None:  # its module was switched off: its records are left as they are
                changed.add((table, record_id))
                continue
            row = conn.execute(f"SELECT deleted_at FROM {table} WHERE id = ?", (record_id,)).fetchone()
            later = conn.execute("SELECT 1 FROM core__audit WHERE table_name = ? AND record_id = ? AND id > ? "
                                 "LIMIT 1", (table, record_id, summary["upto"])).fetchone()
            if row is None or row["deleted_at"] or later is not None or _used_by(store, info, record_id, created):
                changed.add((table, record_id))
        for table, record_id, _proposal in summary.get("changed", []):  # a change: nothing written to it since
            row = conn.execute(f"SELECT deleted_at FROM {table} WHERE id = ?", (record_id,)).fetchone() \
                if table in store.registry else None
            later = conn.execute("SELECT 1 FROM core__audit WHERE table_name = ? AND record_id = ? AND id > ? "
                                 "LIMIT 1", (table, record_id, summary["upto"])).fetchone()
            if row is None or row["deleted_at"] or later is not None:
                changed.add((table, record_id))
    return len(changed)


def _used_by(store: Records, info, record_id: int, created: set) -> bool:
    """True if a record this acceptance did not create points at this one, by a link or a many-to-many link."""
    for other in store.registry.values():
        for column in other.table.columns.values():
            if column.type not in ("link", "links") or target_table(other.module.name, column) != info.name:
                continue
            if column.type == "link":
                rows = store.conn.execute(f"SELECT id FROM {other.name} WHERE {column.name} = ? "
                                          f"AND deleted_at IS NULL", (record_id,))
            else:
                join = join_table_name(other.module.name, other.table.name, column.name)
                rows = store.conn.execute(f"SELECT from_id FROM {join} WHERE to_id = ?", (record_id,))
            if any((other.name, r[0]) not in created for r in rows):
                return True
    return False


def problem(store: Records, ids) -> UndoRefused | None:
    """Why Undo of these would not put things back exactly, or None when it can. Read only."""
    try:
        found = _summaries(store.conn, ids)
    except UndoRefused as refused:
        return refused
    if any(f["undone"] for f in found):
        return UndoRefused("undo_already", ALREADY)
    wanted = "accepted" if found[0]["kind"] == ACCEPTED else "rejected"
    for summary in found:
        for proposal_id in summary["proposals"]:
            row = store.conn.execute("SELECT status FROM core__proposals WHERE id = ?", (proposal_id,)).fetchone()
            if row is None or row["status"] != wanted:
                return UndoRefused("undo_decided", DECIDED)
    if wanted == "accepted":
        n = _changed_records(store, found)
        if n:
            return UndoRefused("undo_changed", changed_words(n), n)
    return None


def changed_words(n: int) -> str:
    one = n == 1
    return CHANGED.format(n=n, what="record was" if one else "records were", verb="has been" if one else "have been",
                          it="it" if one else "each", it_short="it" if one else "them", its="its" if one else "their")


def undo(store: Records, ids) -> tuple[str, int]:
    """Undo one or more acceptances, or one or more rejections, all in one transaction or not at all.

    An acceptance: every record it created is deleted (newest first, so a Stock in goes before the batch it
    started), every record it changed gets its earlier values back (decision 0173), then its suggestions wait on
    Review again. A rejection: its suggestions wait again. Returns ("accepted", "changed", "accepted_changed" or
    "rejected", how many suggestions wait again): "changed" when every one was a change, "accepted_changed" when
    both kinds were undone together. Refused with UndoRefused, changing nothing."""
    conn = store.conn
    with db.transaction(conn):
        refused = problem(store, ids)
        if refused is not None:
            raise refused
        found = _summaries(conn, ids)
        accepted = found[0]["kind"] == ACCEPTED
        try:
            for summary in sorted(found, key=lambda f: f["id"], reverse=True):
                for table, record_id in reversed(summary.get("created", [])):
                    info = store.registry[table]
                    store._delete(info, record_id, "person", set(), f"{table}:{record_id}")
                for table, record_id, proposal_id in summary.get("changed", []):
                    _put_back(store, table, record_id, proposal_id)
        except ValidationError:  # something else still holds on to it: nothing is lost, nothing changed
            raise UndoRefused("undo_changed", changed_words(1), 1) from None
        count = 0
        for summary in found:
            for proposal_id in summary["proposals"]:
                count += conn.execute(
                    "UPDATE main.core__proposals SET status = 'pending', decided_at = NULL, reason = NULL, "
                    "record_id = CASE WHEN entry_kind = 'change' THEN record_id END "  # a change keeps its record
                    "WHERE id = ? AND status = ?", (proposal_id, "accepted" if accepted else "rejected")).rowcount
                conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                             "VALUES (?, 'person', ?, 'core__proposals', ?, NULL, ?)",
                             (_now(), "unaccept" if accepted else "unreject", proposal_id,
                              json.dumps({"undoes": summary["id"]})))
            _write(conn, UNDONE, {"undoes": summary["id"]})
    if not accepted:
        return "rejected", count
    made = any(f["created"] for f in found)
    changes = any(f.get("changed") for f in found)
    return ("accepted_changed" if made and changes else "changed" if changes else "accepted"), count


def _put_back(store: Records, table: str, record_id: int, proposal_id: int) -> None:
    """Inside Undo's transaction: give a changed record the values its changed fields had before (decision 0173).

    The record now matches what the helper read again, so the suggestion waits against its new revision: accepting
    it again is checked exactly as before."""
    from dashboard.core import proposals_change  # it imports this file
    row = store.conn.execute("SELECT before_json FROM core__proposals WHERE id = ?", (proposal_id,)).fetchone()
    info = store.registry[table]
    store._update(info, record_id, proposals_change.as_typed(info, json.loads(row["before_json"])), "person")
    store.conn.execute("UPDATE main.core__proposals SET target_revision = ? WHERE id = ?",
                       (proposals_change.revision(store.conn, table, record_id), proposal_id))
