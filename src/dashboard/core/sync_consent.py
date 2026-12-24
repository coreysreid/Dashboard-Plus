"""Pairing consent (decision 0302): the sharing rules a household agreed to for one other computer, kept here, and held to by every sync (0381).

When pairing is built (sync stage 2, workbench/drafts/sync/PAIRING.md), its step "What it will get" ends with a yes.
This keeps that yes: for a pairing (a random local ID and the household's own name for the other computer, such as
"User 2's laptop"), the full effective sharing choices at that moment as `sync_sharing.current` gives them (list and
detail names with choice words, never a value), the modules and their versions, the epoch, a household label for
who agreed and when. A yes is refused while any list is not answered (decisions 0145, 0306) or while `sync.check`
finds a problem. Later, `needs_fresh_yes` says what would now share more than was agreed (by the same test as the
"Start sharing these private things?" confirmation) and what is now kept here; `first_copy` builds the first full
copy from the agreed rules, never looser than today's; `shared_again_since` names lists shared again since the yes.
Nothing here names a module. Sync between computers (decision 0381) sends nothing beyond them.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from dashboard.core import db, fraud_guard, sync
from dashboard.core import sync_sharing as sharing
from dashboard.errors import PlainError

TABLE = "core__sync_consents"
LABEL_MAX = 60


class ConsentError(PlainError):
    """A pairing's consent could not be recorded; nothing was changed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _label(text, what: str) -> str:
    """A household's own short words (a computer's name, who agreed), checked: one line, no codes or numbers."""
    found = text.strip() if isinstance(text, str) else ""
    if not found:
        raise ConsentError(f"Please write {what}, so nothing was agreed.")
    if len(found) > LABEL_MAX:
        raise ConsentError(f"{what[0].upper()}{what[1:]} can be up to {LABEL_MAX} characters, so nothing was agreed.")
    if not found.isprintable():
        raise ConsentError(f"{what[0].upper()}{what[1:]} must be one line, so nothing was agreed.")
    refusal = fraud_guard.in_any_text(found)
    if refusal:
        raise ConsentError(f"That {refusal} Nothing was agreed.")
    return found


def module_versions(registry) -> dict:
    """{module name: version} for every module with a list in `registry`."""
    return {info.module.name: info.module.version for info in sorted(registry.values(), key=lambda i: i.module.name)}


def _row(r) -> dict:
    found = dict(r)
    found["rules"] = json.loads(found["rules"])
    found["modules"] = json.loads(found["modules"])
    return found


def consents(conn) -> list[dict]:
    """Every consent kept, oldest first; empty for a data file from before decision 0302."""
    try:
        rows = conn.execute(f"SELECT * FROM {TABLE} ORDER BY id").fetchall()
    except sqlite3.OperationalError:
        return []
    return [_row(r) for r in rows]


def latest(conn, pairing_id: str) -> dict | None:
    """The newest consent for one pairing (a fresh yes replaces an older one), or None."""
    try:
        r = conn.execute(f"SELECT * FROM {TABLE} WHERE pairing_id = ? ORDER BY id DESC LIMIT 1",
                         (pairing_id,)).fetchone()
    except sqlite3.OperationalError:
        return None
    return _row(r) if r is not None else None


def record(conn, registry, name: str, agreed_by: str, shown: dict | None = None,
           pairing_id: str | None = None, actor: str = "person", joining: bool = False,
           every_list: bool = True) -> dict:
    """Keep the household's yes to sharing with one other computer: today's effective rules, in one transaction
    with a line in history. `shown` is the rules the screen showed: if they differ from today's, nothing is kept.
    With `pairing_id`, a fresh yes for a pairing already agreed; without, a new pairing with a new random ID. `joining`
    is this computer's own first yes for an ID the other computer made (decision 0381). `every_list` False is for a
    `registry` of only the lists the other computer's person can see: a list that is not in it is not agreed to."""
    name, agreed_by = _label(name, "a name for the other computer"), _label(agreed_by, "who agreed")
    blocks = sync.before_pairing(conn, registry, every_list)
    if blocks:
        raise ConsentError("Pairing cannot be agreed yet, so nothing was agreed. " + " ".join(blocks))
    rules = sharing.current(conn, registry)
    if shown is not None and shown != rules:
        raise ConsentError("Your sharing choices changed while you were looking, so nothing was agreed. Look at "
                           "what it will get again.")
    state = sync.read_state(conn)
    if state is None:
        raise ConsentError("This computer has no permanent record IDs yet, so nothing was agreed.")
    if pairing_id is not None and not joining and latest(conn, pairing_id) is None:
        raise ConsentError("That pairing is not known on this computer, so nothing was agreed.")
    pairing_id = pairing_id or sync.new_id()
    now = _now()
    with db.transaction(conn):
        mark = conn.execute("SELECT COALESCE(MAX(id), 0) FROM core__audit").fetchone()[0]
        cursor = conn.execute(
            f"INSERT INTO {TABLE} (pairing_id, name, agreed_by, agreed_at, household_id, epoch, exchange_schema, "
            f"audit_mark, rules, modules) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (pairing_id, name, agreed_by, now, state["household_id"], state["epoch"], sync.EXCHANGE_SCHEMA, mark,
             json.dumps(rules, sort_keys=True), json.dumps(module_versions(registry), sort_keys=True)))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, ?, 'sync_consent', ?, ?, NULL, ?)",
                     (now, actor, TABLE, cursor.lastrowid,
                      json.dumps({"pairing_id": pairing_id, "name": name, "agreed_by": agreed_by}, sort_keys=True)))
    return latest(conn, pairing_id)


def needs_fresh_yes(conn, registry, consent: dict) -> dict:
    """Today's rules against the agreed ones, list by list and detail by detail: {"more": what would now share more
    (in `sync_sharing.starts` form), "now_kept_here": what is now kept here ({"table", "info", "columns",
    "list_stops"}), "needs_yes": any more at all, "private": whether the more is private (asked first, as on the
    page), "modules_changed": modules added, gone or at another version, "epoch_changed"}. Less never needs a yes."""
    agreed = {name: sharing.agreed_rules(info, consent["rules"]) for name, info in registry.items()}
    today = {name: sharing.rules(conn, info) for name, info in registry.items()}
    more = sharing.compare(registry, agreed, today)
    kept = [{"table": e["table"], "info": e["info"], "columns": e["columns"], "list_stops": e["list_starts"]}
            for e in sharing.compare(registry, today, agreed)]
    then, now = consent.get("modules") or {}, module_versions(registry)
    state = sync.read_state(conn) or {}
    return {"more": more, "now_kept_here": kept, "needs_yes": bool(more), "private": sharing.needs_confirmation(more),
            "modules_changed": sorted(m for m in set(then) | set(now) if then.get(m) != now.get(m)),
            "epoch_changed": state.get("epoch") != consent.get("epoch")}


def first_copy(conn, registry, consent: dict) -> dict:
    """The first full copy for a pairing, built offline from the agreed rules (PAIRING.md check 5): exactly what was
    agreed, less anything kept here since. Refused while `sync.check` finds a problem."""
    problems = sync.check(conn, registry)
    if problems:
        raise ConsentError("The first copy cannot be made yet. " + " ".join(problems))
    return sync.snapshot(conn, registry, agreed=consent["rules"])


def shared_again_since(conn, registry, consent: dict) -> list[dict]:
    """Lists and details shared again since this yes, which a later stage sends from a full copy (decision 0140)."""
    return sharing.shared_again(conn, registry, after_id=consent.get("audit_mark") or 0)
