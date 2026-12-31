"""Suggested changes (decision 0173): a helper proposes new values for a few fields of one record it read; a person accepts them on Review only while that record is unchanged.

A change names the table, the record's id, the revision the helper read and only the fields to change (`set`). It is
refused before anything is kept if the helper may not suggest into that list, if a field is private, retired, a file,
worked out, a link into a part the helper was not given or not a field at all, or if the record changed since it was
read. It waits on Review as its own kind of row (`entry_kind` "change"), with the values its fields had when it was
sent. Accepting it applies it in one transaction only if the record still has the revision the helper read, after the
same gentle checks the person's own edit form asks. Nothing here deletes a record: deleting is never suggested.

A record's revision is how many history lines it has. Every create, change, delete and restore writes exactly one,
and history is never shortened, so any later write, by anyone, makes the revision go up.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter
from decimal import Decimal

from dashboard.core import confirm, connections_crossed, db, helpers, proposals, proposals_undo
from dashboard.core.records import Records, ValidationError
from dashboard.errors import PlainError, with_label

CHANGE = "change"
CHANGE_KEYS = {"kind", "table", "id", "revision", "set"}
MIXED = ("Send changes to records already there in a request of their own, without new records or receipt lines, "
         "so each request is one kind.")
SHAPE = ('A change must look like {"kind": "change", "table": "stock__items", "id": 6, "revision": 3, "set": '
         '{"minimum": 6}}: the record\'s id and revision as the dashboard_get_record tool (GET /api/v1/tables/<table>/records/<id>) gave them, and '
         'only the fields to change.')
MOVEMENTS = ("A change to an entry that moves an amount in or out, or to a batch, is not suggested: suggest a new "
             "entry instead, or tell the household what to correct.")
RETIRED = "is no longer kept in Dashboard Plus. Leave it out."
WORKED_OUT = "is worked out from its batches, so it cannot be changed here. Suggest a Stock in or out instead."
SAME = "already has this value. Leave it out."
STALE_WORDS = ("This record changed since {who} read it, so this change can no longer be applied. Look at the record "
               "again: reject this, or make the change yourself.")
GONE_WORDS = "This record has been deleted since {who} suggested this. Nothing can be changed; reject it."


class ChangeStale(PlainError):
    """The record changed (or went) since the helper read it, so its suggested change cannot be applied."""


def revision(conn: sqlite3.Connection, table: str, record_id: int) -> int:
    """A record's revision: how many history lines it has. It goes up with every write to it, by anyone."""
    return conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name = ? AND record_id = ?",
                        (table, record_id)).fetchone()[0]


def revisions(conn: sqlite3.Connection, table: str, ids: list[int]) -> dict[int, int]:
    """{record id: revision} for a page of records, in one look at the history."""
    if not ids:
        return {}
    marks = ", ".join("?" * len(ids))
    found = {r[0]: r[1] for r in conn.execute(
        f"SELECT record_id, COUNT(*) FROM core__audit WHERE table_name = ? AND record_id IN ({marks}) "
        f"GROUP BY record_id", [table, *ids])}
    return {i: found.get(i, 0) for i in ids}


def is_change_request(body) -> bool:
    """True if any entry of a request is a change (decision 0173)."""
    entries = body.get("entries") if isinstance(body, dict) else None
    return isinstance(entries, list) and any(isinstance(e, dict) and e.get("kind") == CHANGE for e in entries)


def can_change(store: Records, info) -> bool:
    """True if a helper that may suggest into this list may also suggest changes to its records: never for an entry
    that moves an amount in or out, or a batch (their side effects change other records)."""
    return not info.table.adjusts and not info.table.total


def changeable(store: Records, info, hidden: set[str]) -> set[str]:
    """The fields a helper may suggest changing: ordinary fields it can see, never private, file or worked-out ones."""
    worked_out = store._derived(info)
    return {c.name for c in info.table.columns.values()
            if not c.sensitive and c.type != "file" and c.name not in hidden and c.name not in worked_out}


def _read(body) -> tuple[str, str, list[dict]]:
    """Check the shape of a change request: (request_key, why, [{"table", "id", "revision", "set"}])."""
    if not isinstance(body, dict) or set(body) - {"request_key", "why", "entries"}:
        raise proposals._bad(MIXED if isinstance(body, dict) and "receipt_context" in body else
                             "This request could not be read. Check the fields and try again.")
    key, why = body.get("request_key"), body.get("why")
    if not isinstance(key, str) or not 1 <= len(key) <= proposals.MAX_KEY or not proposals.REQUEST_KEY.match(key):
        raise proposals._bad("Give this request a key so a retry cannot add the same rows twice.")
    if not isinstance(why, str) or not 1 <= len(why.strip()) <= proposals.MAX_WHY:
        raise proposals._bad("Say why, in a sentence, so the household knows where these came from.")
    entries = body["entries"]
    if len(entries) > proposals.MAX_ENTRIES:
        raise proposals._bad(f"Send {proposals.MAX_ENTRIES} suggestions or fewer at a time.")
    changes = []
    for position, entry in enumerate(entries):
        if not isinstance(entry, dict) or entry.get("kind") != CHANGE:
            raise proposals._bad(MIXED)
        number = lambda v: isinstance(v, int) and not isinstance(v, bool)  # noqa: E731
        if set(entry) != CHANGE_KEYS or not isinstance(entry["table"], str) or not number(entry["id"]) \
                or entry["id"] < 1 or not number(entry["revision"]) or entry["revision"] < 0 \
                or not isinstance(entry["set"], dict) or not entry["set"] \
                or not all(isinstance(f, str) for f in entry["set"]):
            raise proposals._bad(f"Entry {position}: {SHAPE}")
        changes.append({"table": entry["table"], "id": entry["id"], "revision": entry["revision"],
                        "set": entry["set"]})
    return key, why.strip(), changes


def _hash(why: str, changes: list[dict]) -> str:
    body = {"why": why, "changes": [[c["table"], c["id"], c["revision"], c["set"]] for c in changes]}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def _refuse_by_name(helper, registry: dict, changes: list[dict]) -> None:
    """Refuse lists and fields this helper may not use, by name alone and before any record is looked at, in the same
    words as a suggested new record (decisions 0074, 0138): an ungranted list answers like one that does not exist."""
    allowed = helpers.allowed_registry(registry, helper)
    for change in changes:
        if change["table"] not in allowed:
            raise proposals.ProposalError(404, "not_found", proposals.NOT_FOUND)
    hidden = sorted({f for c in changes for f in c["set"]
                     if f in {h.name for h in helpers.hidden_links(registry[c["table"]], helper, registry)}})
    if hidden:
        raise proposals.ProposalError(403, "not_allowed", f"This helper may not set {', '.join(hidden)}: it links to "
                                                          f"a part of the records this helper was not given. Leave it out.")
    private = sorted({f for c in changes for f in c["set"]  # access hints too, without this helper's yes (0305)
                      if f in helpers.private_columns(registry[c["table"]], helper)})
    if private:
        raise proposals.ProposalError(403, "private_detail",
                                      f"Private details are never shared with helpers. Leave out: {', '.join(private)}.")


def _list_problem(store: Records, helper, info) -> str | None:
    """Why no change may be suggested into this list at all, or None: the same reasons, in the same words, as /tables
    and the guide give for a list a helper may only look at (decision 0158), and never a movement or a batch."""
    columns = info.table.columns.values()
    if not info.table.suggestions:
        return helpers.NOT_SUGGESTED_MONEY if helpers.in_ledger(store.registry, info) else helpers.NOT_SUGGESTED
    if helpers.needs_private(info, helper):
        return helpers.NEEDS_PRIVATE
    if any(c.type == "file" and c.required for c in columns):
        return helpers.NEEDS_FILE
    if any(c.required for c in helpers.hidden_links(info, helper, store.registry)):
        return helpers.NEEDS_HIDDEN_LINK
    return None if can_change(store, info) else MOVEMENTS


def _field_problems(store: Records, helper, position: int, change: dict, seen: dict) -> list[dict]:
    """Problems found from the change's names and kinds of value alone."""
    info, name = store.registry[change["table"]], change["table"]
    found = []

    def say(field: str, message: str) -> None:
        found.append({"entry": position, "table": name, "field": field[:60], "message": message})

    reason = _list_problem(store, helper, info)
    if reason:
        say("", reason)
        return found
    earlier = seen.setdefault((name, change["id"]), position)
    if earlier != position:
        say("", f"changes the same record as entry {earlier}. Send one change for each record.")
    hidden = {c.name for c in helpers.hidden_links(info, helper, store.registry)} | helpers.private_columns(info, helper)
    allowed, worked_out = changeable(store, info, hidden), store._derived(info)
    for field, value in change["set"].items():
        column = info.table.columns.get(field)
        if field in info.table.retired:
            say(field, RETIRED)
        elif column is None:
            say(field, "is not a field of this table.")
        elif column.used_when and column.unseen:
            say(field, proposals.NOT_USED)
        elif field in worked_out:
            say(field, WORKED_OUT)
        elif column.type == "file":
            say(field, "is a file, and helpers cannot suggest files.")
        elif field not in allowed:
            say(field, "cannot be changed by a helper. Leave it out.")
        elif not (isinstance(value, proposals.SCALARS) or (column.type == "links" and isinstance(value, list)
                                                         and all(isinstance(v, proposals.SCALARS) for v in value))):
            say(field, "must be a single value.")
    return found


def _dry_run(store: Records, helper, changes: list[dict]) -> list[dict]:
    """Try every change through the real edit path, each on its own, keeping nothing (as check_create does)."""
    conn, found = store.conn, []
    conn.execute("BEGIN IMMEDIATE")
    try:
        with db.operation(conn):
            for position, change in enumerate(changes):
                info = store.registry[change["table"]]
                conn.execute("SAVEPOINT check_change")
                try:
                    done = store._update(info, change["id"], change["set"], helper.actor)
                    problems = {f: SAME for f in change["set"] if f not in done}
                except ValidationError as error:
                    problems = dict(error.problems)
                except PlainError as error:
                    problems = {"": str(error)}
                conn.execute("ROLLBACK TO check_change")
                conn.execute("RELEASE check_change")
                found += [{"entry": position, "table": info.name, "field": field[:60],
                           "message": proposals.told(store.registry, helper, info.name, proposals._with_link_hint(
                               store.registry, info.name, field, message, conn, change["set"].get(field)))}
                          for field, message in problems.items()]
    finally:
        conn.execute("ROLLBACK")
    return found


def submit_changes(conn: sqlite3.Connection, registry: dict, helper: helpers.Helper, body,
                   queue_limit: int) -> tuple[dict, bool]:
    """Check a helper's suggested changes and keep them waiting for the household. Returns (result, newly_created).

    All or nothing, like proposals.submit: one wrong entry keeps nothing. The same request_key and body returns the
    first answer again. A record that changed since the helper read it is refused (409 record_changed)."""
    proposals._screen(body)
    key, why, changes = _read(body)
    digest = _hash(why, changes)
    stored = conn.execute("SELECT id, body_hash FROM core__helper_batches WHERE helper_id = ? AND request_key = ?",
                          (helper.id, key)).fetchone()
    if stored:
        return proposals._same_or_refuse(conn, stored, digest, registry), False
    proposals._check_limits(conn, helper, len(changes), queue_limit)
    _refuse_by_name(helper, registry, changes)
    store = Records(conn, registry)
    for change in changes:  # only lists this helper may read are looked at, so nothing hidden is learned here
        info = registry[change["table"]]
        row = conn.execute(f"SELECT deleted_at FROM {info.name} WHERE id = ?", (change["id"],)).fetchone()
        if row is None or row["deleted_at"]:
            raise proposals.ProposalError(404, "not_found", proposals.NOT_FOUND)
    seen: dict = {}
    problems = [p for position, change in enumerate(changes)
                for p in _field_problems(store, helper, position, change, seen)]
    if problems:
        raise proposals._invalid(registry, problems)
    for position, change in enumerate(changes):
        now = revision(conn, change["table"], change["id"])
        if now != change["revision"]:
            raise proposals.ProposalError(
                409, "record_changed",
                f"Entry {position}: this record changed since you read it (its revision is now {now}). Read it again "
                f"with the dashboard_get_record tool (GET /api/v1/tables/{change['table']}/records/{change['id']}), check the change still fits, "
                f"and send it with the new revision. Nothing was saved.")
    problems = _dry_run(store, helper, changes)
    if problems:
        raise proposals._invalid(registry, problems)
    at = proposals._now()
    try:
        with db.transaction(conn):
            if not helpers.still_current(conn, helper):  # a key turned off or replaced meanwhile cannot write (0093)
                raise proposals.ProposalError(401, "no_key", "This helper's access key is missing or no longer works. "
                                                             "Ask the household to check Helpers in Settings.")
            proposals._check_limits(conn, helper, len(changes), queue_limit)  # again under the write lock (0088)
            for position, change in enumerate(changes):  # and the revisions: nothing is kept against a stale read
                if revision(conn, change["table"], change["id"]) != change["revision"]:
                    raise proposals.ProposalError(
                        409, "record_changed", f"Entry {position}: this record changed while this request was being "
                                               f"checked. Read it again and send the change with its new revision. "
                                               f"Nothing was saved.")
            batch_id = conn.execute(
                "INSERT INTO main.core__helper_batches (helper_id, request_key, body_hash, why, created_at) "
                "VALUES (?, ?, ?, ?, ?)", (helper.id, key, digest, why, at)).lastrowid
            for position, change in enumerate(changes):
                current = store.get(change["table"], change["id"])
                before = {f: current.get(f) for f in change["set"]}
                proposal_id = conn.execute(
                    "INSERT INTO main.core__proposals (batch_id, position, table_name, values_json, created_at, entry_kind, "
                    "record_id, target_revision, before_json) VALUES (?, ?, ?, ?, ?, 'change', ?, ?, ?)",
                    (batch_id, position, change["table"], json.dumps(change["set"], sort_keys=True), at, change["id"],
                     change["revision"], json.dumps(before, sort_keys=True))).lastrowid
                conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after, batch_id) "
                             "VALUES (?, ?, 'propose', 'core__proposals', ?, NULL, ?, ?)",
                             (at, helper.actor, proposal_id, json.dumps({"table": change["table"], "batch": batch_id,
                                                                         "change": change["id"]}), batch_id))
            connections_crossed.note(conn, helper, connections_crossed.SUGGESTED,
                                     Counter(change["table"] for change in changes))  # decision 0353
    except sqlite3.IntegrityError:  # two identical requests at once: the second gets the first's answer
        stored = conn.execute("SELECT id, body_hash FROM core__helper_batches WHERE helper_id = ? AND request_key = ?",
                              (helper.id, key)).fetchone()
        if stored is None:
            raise
        return proposals._same_or_refuse(conn, stored, digest, registry), False
    return proposals.batch_result(conn, batch_id, registry=registry), True


# ----- the household's side: Review ---------------------------------------------------------------------

def state(conn: sqlite3.Connection, registry: dict, row) -> str:
    """"ready", "changed" (the record changed since the helper read it), "gone" (deleted) or "off" (its part is off)."""
    info = registry.get(row["table_name"])
    if info is None:
        return "off"
    found = conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (row["record_id"],)).fetchone()
    if found is None or found["deleted_at"]:
        return "gone"
    if revision(conn, info.name, row["record_id"]) != row["target_revision"]:
        return "changed"
    current = Records(conn, registry).get(info.name, row["record_id"])
    before = json.loads(row["before_json"] or "{}")
    return "ready" if all(current.get(f) == v for f, v in before.items()) else "changed"


def stale_words(kind: str, who: str) -> str | None:
    """The plain sentence Review shows on a change that can no longer be applied, or None."""
    if kind == "changed":
        return STALE_WORDS.format(who=who)
    if kind == "gone":
        return GONE_WORDS.format(who=who)
    return None


def checks(store: Records, info, row, words=lambda column, value: str(value)) -> list:
    """The person's own edit form's gentle checks for this change (decisions 0111, 0162), such as a lower odometer
    reading, compared with the record's neighbours as it would be saved."""
    if info is None or not info.table.confirm:
        return []
    return confirm.for_change(store, info, row["record_id"], json.loads(row["values_json"]), words)


def accept_change(conn: sqlite3.Connection, registry: dict, proposal_id: int, confirmed=None,
                  undo: list | None = None, clears=None) -> tuple[str, int]:
    """Apply one waiting change, in one transaction, only while its record is as the helper read it. Returns (table,
    record id). History names the helper as the writer and the person as the one who accepted (as for a new record).
    `clears` is the person's press of a "reverted" check's Clear button (decision 0174, on Review since 0210): its
    columns are blanked in the same save, and Undo puts them back with the changed fields.

    ChangeStale if the record changed or went since; ConfirmHeld if a gentle check is not answered yet; a PlainError
    with the reason kept on the row if the change cannot be saved as it is. Nothing is changed in any of these."""
    row = proposals._load(conn, proposal_id)
    info = registry.get(row["table_name"])
    if info is None:
        module = row["table_name"].split("__", 1)[0]
        proposals._keep_reason(conn, proposal_id, f"This is for {module}, which is switched off. Reject it, or switch "
                                                  f"it on in Settings first.")
    values = json.loads(row["values_json"])
    proposals._check_helper_links(conn, registry, info, row, values, proposal_id)
    store = Records(conn, registry)
    try:
        with db.transaction(conn):
            kind = state(conn, registry, row)  # read under the write lock: compare and set in one step
            if kind != "ready":
                raise ChangeStale(stale_words(kind, "the program") or "This change can no longer be applied.")
            if confirm.unconfirmed(checks(store, info, row), confirmed):
                raise proposals.ConfirmHeld(proposals.CHECK_FIRST)
            since = proposals_undo.mark(conn)
            proposals._claim(conn, proposal_id, "accepted")  # first, so a second click or window cannot apply it again
            if clears:
                current = store.get(info.name, row["record_id"])
                asked = dict(values)
                confirm.apply_clears(conn, info, current, values, clears)
                cleared = {c: current.get(c) for c in values if c not in asked}
                if cleared:  # Undo gives these back too, as they were saved
                    before = dict(json.loads(row["before_json"] or "{}"), **cleared)
                    conn.execute("UPDATE main.core__proposals SET before_json = ? WHERE id = ?",
                                 (json.dumps(before, sort_keys=True), proposal_id))
            store._update(info, row["record_id"], values, f"agent:{row['slug']}")
            conn.execute(f"UPDATE {info.name} SET edited_by_person = 1 WHERE id = ?", (row["record_id"],))
            conn.execute("UPDATE main.core__proposals SET reason = NULL WHERE id = ?", (proposal_id,))
            proposals._audit(conn, "accept", proposal_id, {"table": info.name, "record_id": row["record_id"],
                                                           "change": True}, row["batch_id"])
            summary = proposals_undo.note_accepted(conn, since, [proposal_id], row["batch_id"],
                                                   [[info.name, row["record_id"], proposal_id]])
    except ValidationError as error:
        proposals._keep_reason(conn, proposal_id, _why_not(store, info, error))
    if undo is not None:
        undo.append(summary)
    return info.name, row["record_id"]


def _why_not(store: Records, info, error: ValidationError) -> str:
    parts = []
    for field, message in error.problems.items():
        label = store._label(info, field) if field in info.table.columns else field
        parts.append(with_label(label, message))
    return "This can't be changed as it is: " + " ".join(parts) + " Reject it, or change the record yourself."


def accept_many(conn: sqlite3.Connection, registry: dict, proposal_ids, undo: list | None = None) -> dict:
    """Accept several waiting changes, each on its own (Accept all, Accept ticked). A change whose record changed
    since is skipped and stays waiting; so is one whose gentle check needs Save as entered on its own.

    Returns {"changed": n, "stale": n, "left": [reasons]}."""
    result = {"changed": 0, "stale": 0, "left": []}
    for proposal_id in proposal_ids:
        try:
            accept_change(conn, registry, proposal_id, None, undo)
        except ChangeStale:
            result["stale"] += 1
        except proposals.ConfirmHeld:
            proposals._hold(conn, [(proposal_id, proposals.CHECK_FIRST)])
            result["left"].append(proposals.CHECK_FIRST)
        except PlainError as error:
            if "already been decided" not in str(error):  # decided meanwhile in another window: nothing changed
                result["left"].append(str(error))
        else:
            result["changed"] += 1
    return result


def waiting_ids(conn: sqlite3.Connection, batch_id: int | None = None, among=None) -> list[int]:
    """The waiting changes of one batch, or those among `among` (ticked ids), in Review's order."""
    if among is not None:
        wanted = [int(i) for i in among]
        rows = conn.execute(f"SELECT id FROM core__proposals WHERE status = 'pending' AND entry_kind = 'change' AND id IN "
                            f"({', '.join('?' * len(wanted)) or 'NULL'}) ORDER BY batch_id DESC, position", wanted)
    else:
        rows = conn.execute("SELECT id FROM core__proposals WHERE batch_id = ? AND status = 'pending' "
                            "AND entry_kind = 'change' ORDER BY position", (batch_id,))
    return [r[0] for r in rows]


def as_typed(info, values: dict) -> dict:
    """Stored values in the form the edit path reads them: money from whole cents back to units (12.50)."""
    return {f: (str(Decimal(int(v)) / 100) if f in info.table.columns and info.table.columns[f].type == "money"
                and v is not None else v) for f, v in values.items()}
