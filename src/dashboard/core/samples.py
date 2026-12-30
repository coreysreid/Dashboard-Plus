"""Sample records (decision 0411): invented ones, for trying things out. A sample never answers a safety check, a record about a sample is a sample too, and all of them can be removed in one step, and put back.

The mark is the record's own `review_status`, so the charts, totals and syncs that read only confirmed records already
leave samples out. Only a person marks a record that is already here; a connection may say that what it sends is one.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from dashboard.core import db, settings
from dashboard.core.schema import target_table
from dashboard.errors import PlainError

SAMPLE, CONFIRMED = "sample", "confirmed"
REAL = " AND review_status != 'sample'"  # added to a read that a sample must never answer
MARKED, UNMARKED = "sample", "not_sample"  # the lines in a record's history
REMOVED, PUT_BACK = "samples_removed", "samples_put_back"
WORD = re.compile(r"\b(samples?|demo|dummy)\b", re.IGNORECASE)
MOVES_REAL = ("would change the amount of a real item, so it can't be a sample. Mark the item itself as a sample, or "
              "leave this one real.")


class SampleRefused(PlainError):
    """A record could not be marked, with the plain reason. Nothing was changed for it."""


def is_sample(row) -> bool:
    return row is not None and "review_status" in row.keys() and row["review_status"] == SAMPLE


def _about(info) -> list:
    """The links that make a record one about another: it needs that record, or is deleted with it."""
    return [c for c in info.table.columns.values() if c.type == "link" and (c.required or c.on_delete == "cascade")]


def _status(conn, table: str, record_id) -> str | None:
    row = conn.execute(f"SELECT review_status FROM {table} WHERE id = ?", (record_id,)).fetchone()
    return row[0] if row else None


def sample_it_is_about(store, info, values: dict) -> tuple[str, int] | None:
    """The first sample this record is about, as (list, id), or None."""
    for column in _about(info):
        target, value = target_table(info.module.name, column), values.get(column.name)
        if value is not None and target in store._every and _status(store.conn, target, value) == SAMPLE:
            return target, value
    return None


def _counts_into(info) -> str | None:
    """The link to the record whose amount this one changes: a batch's item, or a Stock in's."""
    if info.table.total:
        return info.table.total["link"]
    return (info.table.adjusts.get("belongs_to") or info.table.adjusts["link"]) if info.table.adjusts else None


def status_for(store, info, values: dict, status: str) -> str:
    """The status of a new or changed record: a sample when it is about one."""
    if status == CONFIRMED and sample_it_is_about(store, info, values):
        return SAMPLE
    if status == SAMPLE:
        _check_amounts(store, info, values)
    return status


def _check_amounts(store, info, values: dict) -> None:
    link = _counts_into(info)
    if link and values.get(link) is not None and \
            _status(store.conn, target_table(info.module.name, info.table.columns[link]), values[link]) != SAMPLE:
        from dashboard.core.records import ValidationError
        raise ValidationError({link: MOVES_REAL})


def _set(store, info, record_id: int, status: str, actor: str) -> None:
    before = _status(store.conn, info.name, record_id)
    store.conn.execute(f"UPDATE {info.name} SET review_status = ? WHERE id = ?", (status, record_id))
    store.conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                       "VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (store.clock(), actor, MARKED if status == SAMPLE else UNMARKED, info.name, record_id,
                        json.dumps({"_status": before}), json.dumps({"_status": status})))


def _things_about(store, info, record_id: int, cascade_only: bool = False):
    """(list, row) of every record about this one, deleted ones too, so one put back later is still a sample."""
    for other, column in store._dependents(info, every=True):
        if column.on_delete == "cascade" or (column.required and not cascade_only):
            for row in store.conn.execute(f"SELECT * FROM {other.name} WHERE {column.name} = ?", (record_id,)).fetchall():
                yield other, dict(row)


def set_mark(store, info, record_id: int, sample: bool, actor: str = "person") -> int:
    """Inside a transaction: mark one record and everything about it, or take the mark off. Returns how many changed."""
    row, status = store._row(info, record_id), SAMPLE if sample else CONFIRMED
    if (row["review_status"] == SAMPLE) == sample:
        return 0
    if sample:
        link = _counts_into(info)
        if link and row.get(link) is not None:
            raise SampleRefused(f"This record {MOVES_REAL}")
    elif sample_it_is_about(store, info, row):
        raise SampleRefused("This record is about a sample, so it is one too. Open that sample and choose Not a sample there.")
    _set(store, info, record_id, status, actor)
    changed, waiting = 1, [(info, record_id)]
    while waiting:
        for other, found in list(_things_about(store, *waiting.pop())):
            if (found["review_status"] == SAMPLE) == sample or (not sample and sample_it_is_about(store, other, found)):
                continue
            _set(store, other, found["id"], status, actor)
            changed += 1
            waiting.append((other, found["id"]))
    return changed


def follow(store, info, record_id: int, changed: dict, actor: str) -> None:
    """After an edit, inside its transaction: a record that is now about a sample becomes one."""
    if any(c.name in changed for c in _about(info)):
        row = store._row(info, record_id)
        if row["review_status"] != SAMPLE and sample_it_is_about(store, info, row):
            _set(store, info, record_id, SAMPLE, actor)
            for other, found in list(_things_about(store, info, record_id)):
                if found["review_status"] != SAMPLE:
                    _set(store, other, found["id"], SAMPLE, actor)


def mark_many(store, picks: list[tuple[str, int]], actor: str = "person") -> tuple[int, int]:
    """Mark these records as samples. Returns (how many are marked now, how many could not be)."""
    done, left = 0, list(picks)
    with db.transaction(store.conn):
        while left:  # a Stock in sent before its item is marked with it, so what is refused is tried again
            refused = []
            for table, record_id in left:
                try:
                    done += set_mark(store, store.info(table), record_id, True, actor)
                except PlainError:
                    refused.append((table, record_id))
            if len(refused) == len(left):
                break
            left = refused
    return done, len(left)


# ----- what is a sample now, and what may be one ------------------------------------------------------------------

def listed(store) -> list[tuple]:
    """[(list, [rows])] of the samples in the lists this person may see."""
    found = [(info, [dict(r) for r in store.conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND review_status = 'sample' ORDER BY id").fetchall()])
        for info in store.registry.values()]
    return [(info, rows) for info, rows in found if rows]


def by_name(store) -> list[tuple]:
    """[(list, row)] of real records that say sample, demo or dummy in an ordinary detail. Only offered, never marked
    by themselves: a real record may say "sample" too."""
    found = []
    for info in store.registry.values():
        texts = [c.name for c in info.table.columns.values() if c.type in ("text", "longtext") and not c.sensitive]
        if info.table.private or not texts or _counts_into(info):
            continue
        near = " OR ".join(f"{t} LIKE '%{w}%'" for t in texts for w in ("sample", "demo", "dummy"))
        for row in store.conn.execute(f"SELECT * FROM {info.name} WHERE deleted_at IS NULL{REAL} AND ({near}) "
                                      "ORDER BY id").fetchall():
            if any(WORD.search(str(row[t])) for t in texts if row[t]):
                found.append((info, dict(row)))
    return found


def sends(store) -> list[dict]:
    """What each connection sent that was accepted and is still here as real, newest first, one line a send."""
    found: dict[int, dict] = {}
    for r in store.conn.execute(
            "SELECT b.id, b.why, b.created_at, h.name, p.table_name, p.record_id FROM core__helper_batches b "
            "JOIN core__proposals p ON p.batch_id = b.id JOIN core__connections h ON h.id = b.helper_id "
            "WHERE p.status = 'accepted' AND p.entry_kind = 'record' AND p.record_id IS NOT NULL "
            "ORDER BY b.id DESC, p.position").fetchall():
        info = store.registry.get(r["table_name"])
        row = store.conn.execute(f"SELECT * FROM {info.name} WHERE id = ? AND deleted_at IS NULL{REAL}",
                                 (r["record_id"],)).fetchone() if info else None
        if row is not None:
            found.setdefault(r["id"], {"id": r["id"], "why": r["why"], "at": r["created_at"], "who": r["name"],
                                       "records": []})["records"].append((info, dict(row)))
    return list(found.values())


# ----- removing them all, and putting them back --------------------------------------------------------------------

@dataclass
class Plan:
    """What removing every sample would do."""
    going: list = field(default_factory=list)  # [(list, row)]
    kept: list = field(default_factory=list)  # [(list, row, why)]
    emptied: list = field(default_factory=list)  # [(list, row, the link's column)]: real records that point at one


def _real_goes_too(store, info, record_id: int, seen: set | None = None) -> bool:
    """True if deleting this sample would delete a real record along with it."""
    seen = seen if seen is not None else set()
    if (info.name, record_id) in seen:
        return False
    seen.add((info.name, record_id))
    return any(not row["deleted_at"] and (row["review_status"] != SAMPLE or _real_goes_too(store, other, row["id"], seen))
               for other, row in _things_about(store, info, record_id, cascade_only=True))


def _delete_all(store, actor: str) -> tuple[list[str], Plan]:
    """Delete every sample that can go, inside a transaction. A sample something real still needs is kept."""
    plan, roots, why = Plan(), [], {}
    waiting = [(info, row) for info, rows in listed(store) for row in rows]
    everything = {(info.name, row["id"]) for info, row in waiting}
    for info, row in waiting:
        for other, column in store._dependents(info, every=False):
            if not column.required and column.on_delete not in ("cascade", "restrict"):
                plan.emptied += [(other, dict(r), column) for r in store.conn.execute(
                    f"SELECT * FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL{REAL}", (row["id"],))]
    waiting.sort(key=lambda pair: sample_it_is_about(store, *pair) is not None)  # first those that take others along
    while waiting:
        left = []
        for info, row in waiting:
            if store.conn.execute(f"SELECT deleted_at FROM {info.name} WHERE id = ?", (row["id"],)).fetchone()[0]:
                continue  # it went with another
            root = f"{info.name}:{row['id']}"
            store.conn.execute("SAVEPOINT one_sample")
            try:
                if _real_goes_too(store, info, row["id"]):
                    raise PlainError("A real record belongs to it, and would be deleted too.")
                store._delete(info, row["id"], actor, set(), root)
                roots.append(root)
            except PlainError as error:
                store.conn.execute("ROLLBACK TO one_sample")
                problems = getattr(error, "problems", None)
                said = " ".join(problems.values()) if problems else str(error)
                why[root] = said[:1].upper() + said[1:]
                left.append((info, row))
            store.conn.execute("RELEASE one_sample")
        if len(left) == len(waiting):
            break
        waiting = left
    gone = everything - {(info.name, row["id"]) for info, row in waiting}
    plan.kept = [(info, row, why[f"{info.name}:{row['id']}"]) for info, row in waiting]
    plan.emptied = [e for e in plan.emptied if store.conn.execute(
        f"SELECT {e[2].name} FROM {e[0].name} WHERE id = ?", (e[1]["id"],)).fetchone()[0] is None]
    plan.going = [(store.registry[name], i) for name, i in sorted(gone)]
    return roots, plan


class _LookOnly(Exception):
    pass


def look(store) -> Plan:
    """What `remove` would do: the real thing, undone before anybody can see it."""
    found = None
    try:
        with db.transaction(store.conn):
            found = _delete_all(store, "person")[1]
            raise _LookOnly
    except _LookOnly:
        return found


def remove(store, actor: str = "person") -> Plan:
    """Delete every sample this person may see, in one step. Like any deleted record, each can be brought back."""
    with db.transaction(store.conn):
        roots, plan = _delete_all(store, actor)
        if roots:
            _line(store, actor, REMOVED, {"roots": roots})
    return plan


def _line(store, actor: str, action: str, after: dict) -> None:
    store.conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                       "VALUES (?, ?, ?, 'core__settings', 0, NULL, ?)", (settings.now(), actor, action, json.dumps(after)))


def last_removed(store) -> list[str]:
    """What the last removal deleted, while it can still be put back; else nothing."""
    row = store.conn.execute("SELECT action, after FROM core__audit WHERE table_name = 'core__settings' AND action IN (?, ?) "
                             "ORDER BY id DESC LIMIT 1", (REMOVED, PUT_BACK)).fetchone()
    return json.loads(row["after"])["roots"] if row and row["action"] == REMOVED else []


def put_back(store, actor: str = "person") -> tuple[int, int]:
    """Undo the last removal. Returns (records asked for that are back, how many could not be)."""
    roots, missed = last_removed(store), 0
    with db.transaction(store.conn):
        for root in reversed(roots):
            table, _, record_id = root.rpartition(":")
            store.conn.execute("SAVEPOINT one_sample")
            try:
                store._restore(store.info(table), int(record_id), actor)
            except PlainError:
                store.conn.execute("ROLLBACK TO one_sample")
                missed += 1
            store.conn.execute("RELEASE one_sample")
        if roots:
            _line(store, actor, PUT_BACK, {"roots": roots})
    return len(roots) - missed, missed
