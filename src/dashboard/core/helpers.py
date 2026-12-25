"""Helpers the household has given a key to: making a key, checking it, replacing it, and turning it off."""
from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dashboard.core import connections, db, hello, schema, sensitive
from dashboard.core.connections import access_hints, machinery  # noqa: F401  (other files ask for them here)
from dashboard.errors import PlainError

KEY_PREFIX = "dph_"
KEYS_FILE = "secrets/helper_keys.json"
MAX_HEADER = 100          # an Authorization header longer than this is refused without being looked at
MAX_NAME = 40
ACCESS_LEVELS = {"read": "Look only", "suggest": "Look and suggest new records"}
TOUCH_EVERY = timedelta(minutes=1)
_lock = threading.Lock()


Helper = connections.Connection  # a helper is a connection of the kind "program" (decision 0352)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(key: str) -> str:
    """The SHA-256 of a key: all that is ever kept of it."""
    return hello.fingerprint(key)


# ----- the file of fingerprints (outside the database, so a restored backup cannot revive a key) -----

def _keys_path(data_dir: Path) -> Path:
    return Path(data_dir) / KEYS_FILE


def _read_keys(data_dir: Path) -> dict[str, str]:
    try:
        found = json.loads(_keys_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in found.items()} if isinstance(found, dict) else {}


def known_key_ids(data_dir: Path) -> set[str]:
    """The helpers (by key_id) whose key still works: the ones with a fingerprint in the file."""
    return set(_read_keys(data_dir).values())


def active_fingerprints(data_dir: Path) -> list[str]:
    """The fingerprints of every key that still works, for Dashboard's answer to a connector's hello (0086)."""
    return list(_read_keys(data_dir))


def _write_keys(data_dir: Path, keys: dict[str, str]) -> None:
    """Write the file whole, under a temporary name first, readable only by this computer account."""
    path = _keys_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    db.keep_private(path.parent)
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps(keys, sort_keys=True), encoding="utf-8")
    db.keep_private(partial)
    db.replace_file(partial, path)
    db.keep_private(path)


# ----- making, listing and turning off -----------------------------------------------------------------

def make_slug(conn, name: str) -> str:
    """A short lower-case label for history ("Pet diary helper" -> pet-diary-helper), never used twice."""
    base = re.sub(r"-+", "-", re.sub(r"[^a-z0-9-]", "-", name.lower())).strip("-")[:MAX_NAME].strip("-") or "helper"
    taken = {r[0] for r in conn.execute("SELECT slug FROM core__connections")}
    slug, number = base, 2
    while slug in taken:
        slug, number = f"{base}-{number}", number + 1
    return slug


def issue(conn, data_dir: Path, name: str, access: str, modules: list[str],
          lists: list[str] | None = None, owner: str | None = None) -> tuple[Helper, str]:
    """Make a helper and its key. The key is returned once; only its fingerprint is kept. `lists` names the lists
    it is given inside its parts (decision 0308); None gives every list of its parts, as the program's own tests do.
    `owner` is the person it belongs to (decision 0375), whoever is signed in; None is the household's own."""
    name = " ".join((name or "").split())
    if not name:
        raise PlainError("Give the connection a name.")
    if len(name) > MAX_NAME:
        raise PlainError(f"Keep the name to {MAX_NAME} letters or fewer.")
    if access not in ACCESS_LEVELS:
        raise PlainError("Choose what it may do.")
    modules = sorted(set(modules))
    if not modules:
        raise PlainError("Choose at least one part of your records.")
    if lists is not None:
        lists = sorted({n for n in lists if n.partition("__")[0] in modules})
        if not lists:
            raise PlainError(NO_LISTS)
    key = _new_key()
    key_id = secrets.token_hex(8)
    now = _now()
    with _lock:
        with db.transaction(conn):  # the database row first, then the file
            slug = make_slug(conn, name)
            cursor = conn.execute(
                "INSERT INTO core__connections (kind, key_id, slug, name, access, modules, created_at, owner_uid) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (connections.PROGRAM, key_id, slug, name, access, json.dumps(modules), now, owner))
            helper_id = cursor.lastrowid
            connections.write_lists(conn, helper_id, lists)
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, 'person', 'helper_add', 'core__helpers', ?, NULL, ?)",
                         (now, helper_id, json.dumps({"access": access, "modules": modules}
                                                     | ({} if lists is None else {"lists": lists}), sort_keys=True)))
        keys = _read_keys(data_dir)
        keys[fingerprint(key)] = key_id
        _write_keys(data_dir, keys)
    return get(conn, helper_id), key


def _new_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def get(conn, helper_id: int) -> Helper | None:
    return next(iter(connections.load(conn, "id = ?", (helper_id,))), None)


def all_helpers(conn) -> list[Helper]:
    """Every helper ever made, turned-on ones first, newest first."""
    return connections.load(conn, order="revoked_at IS NOT NULL, id DESC")


def verify(conn, data_dir: Path, header: str | None) -> Helper | None:
    """The helper an `Authorization: Bearer <key>` header belongs to, or None. Never raises on bad input."""
    if not header or len(header) > MAX_HEADER:
        return None
    scheme, _, key = header.partition(" ")
    if scheme != "Bearer" or not key.startswith(KEY_PREFIX) or " " in key:
        return None
    wanted = fingerprint(key)
    found = None
    for known, key_id in _read_keys(data_dir).items():  # compare against every one, so timing says nothing
        if hmac.compare_digest(known, wanted):
            found = key_id
    if found is None:
        return None
    # Turned off, or in the middle of a key change: no key of it works (0093).
    return next(iter(connections.load(conn, "key_id = ? AND revoked_at IS NULL AND key_pending_at IS NULL", (found,))),
                None)


def still_current(conn, helper: Helper) -> bool:
    """Inside a write transaction: True only if `helper`, as it was when its key was checked, may still write.

    A request checked with a key that was then turned off or replaced is refused at the write (decision 0093).
    A yes taken back meanwhile (decision 0305), a list taken back (decision 0308) or a detail marked sensitive
    (decision 0351) is refused the same way, so it holds from that moment."""
    now = get(conn, helper.id)
    if now is None:
        return False
    if now.lists is None:
        lists_kept = True
    elif helper.lists is not None:
        lists_kept = set(helper.lists) <= set(now.lists)
    else:  # checked as every list of its parts: still so only if its lists were since written in, never changed
        lists_kept = conn.execute("SELECT 1 FROM core__audit WHERE table_name = 'core__helpers' AND record_id = ? "
                                  "AND action = 'helper_lists'", (helper.id,)).fetchone() is None
    return (now.active and not now.key_unfinished and now.marked <= helper.marked
            and now.key_generation == helper.key_generation and (now.reads_health or not helper.reads_health)
            and (now.reads_access_hints or not helper.reads_access_hints) and lists_kept)


def turn_off(conn, data_dir: Path, helper_id: int) -> Helper:
    """Stop a helper's key working at once. Its suggestions and history are kept."""
    helper = get(conn, helper_id)
    if helper is None:
        raise PlainError("That connection could not be found.")
    if not helper.active:
        return helper
    with _lock:
        keys = {k: v for k, v in _read_keys(data_dir).items() if v != helper.key_id}  # the file first
        _write_keys(data_dir, keys)
        now = _now()
        with db.transaction(conn):
            conn.execute("UPDATE core__connections SET revoked_at = ? WHERE id = ?", (now, helper_id))
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, 'person', 'helper_off', 'core__helpers', ?, NULL, NULL)", (now, helper_id))
    return get(conn, helper_id)


class HelperOff(PlainError):
    """A new key was asked for a helper whose access is off: nothing is made."""


class KeyNotChanged(PlainError):
    """The key file could not be written, or the last step failed: the helper is paused and no key is shown."""


HELPER_OFF = "This connection's access is off. No key was made."
NOT_CHANGED = ("The key could not be changed. This connection's access is paused so the old key cannot be used. "
               "Check the data folder, then make a new key from Connections.")


def rotate(conn, data_dir: Path, helper_id: int) -> tuple[Helper, str]:
    """Give a helper a new key and stop its old one, keeping its id, name, grant, suggestions and history.

    The database and the key file cannot change in one step, so (decision 0093):
    1. the helper is marked as changing its key, and its key count goes up: from now no key of it works, and
       a suggestion checked with the old key is refused when it reaches the write;
    2. the key file is replaced whole, holding the new fingerprint instead of every old one for this helper;
    3. the mark is cleared and the change noted in the history, without any key or fingerprint.
    Only then is the new key returned, to be shown once. If any step fails, the helper stays paused, no key is
    returned, and the old key never works again."""
    with _lock:
        helper = get(conn, helper_id)
        if helper is None:
            raise PlainError("That connection could not be found.")
        if not helper.active:
            raise HelperOff(HELPER_OFF)
        key = _new_key()
        with db.transaction(conn):
            changed = conn.execute(
                "UPDATE core__connections SET key_pending_at = ?, key_generation = key_generation + 1 "
                "WHERE id = ? AND revoked_at IS NULL", (_now(), helper_id)).rowcount
        if not changed:
            raise HelperOff(HELPER_OFF)
        try:
            _swap_fingerprint(data_dir, helper.key_id, fingerprint(key))
            _finish_rotation(conn, helper_id)
        except (OSError, sqlite3.Error) as error:
            raise KeyNotChanged(NOT_CHANGED) from error
    return get(conn, helper_id), key


def _swap_fingerprint(data_dir: Path, key_id: str, new_fingerprint: str) -> None:
    """One whole-file replacement: every fingerprint of this helper out, the new one in. Never both at once."""
    keys = {k: v for k, v in _read_keys(data_dir).items() if v != key_id}
    keys[new_fingerprint] = key_id
    _write_keys(data_dir, keys)


def _finish_rotation(conn, helper_id: int) -> None:
    now = _now()
    with db.transaction(conn):
        conn.execute("UPDATE core__connections SET key_pending_at = NULL, rotated_at = ? WHERE id = ?", (now, helper_id))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, 'person', 'helper_rotate', 'core__helpers', ?, NULL, NULL)", (now, helper_id))


def stop_unfinished_key_changes(conn, data_dir: Path) -> list[int]:
    """At start-up: a key change that did not finish (the program stopped half way) leaves no working key.

    Every fingerprint of such a helper is removed and the helper stays marked, so its card says the change
    did not finish and offers a new key. The old key is never brought back. Returns the helpers stopped."""
    unfinished = conn.execute("SELECT id, key_id FROM core__connections WHERE key_pending_at IS NOT NULL "
                              "AND revoked_at IS NULL").fetchall()
    if not unfinished:
        return []
    with _lock:
        stale = {r["key_id"] for r in unfinished}
        keys = _read_keys(data_dir)
        if any(v in stale for v in keys.values()):
            _write_keys(data_dir, {k: v for k, v in keys.items() if v not in stale})
    return [r["id"] for r in unfinished]


def touch(conn, helper: Helper) -> None:
    """Note that the helper was just used, at most once a minute."""
    now = datetime.now(timezone.utc)
    if helper.last_used_at:
        try:
            if now - datetime.fromisoformat(helper.last_used_at) < TOUCH_EVERY:
                return
        except ValueError:
            pass
    stamp = now.isoformat(timespec="seconds")
    with db.transaction(conn):
        conn.execute("UPDATE core__connections SET last_used_at = ? WHERE id = ?", (stamp, helper.id))
    helper.last_used_at = stamp


# The words a helper is given when a list takes no suggestions, the same in /tables, the guide and a refused send
# (decision 0158). Money's own lists say who types them in, since a household asks "why can it not add this?".
NOT_SUGGESTED = "A person fills this list in on its own screens, so connections can look but cannot suggest records for it."
NOT_SUGGESTED_MONEY = ("Connections cannot add to Money: the household types in every account, amount and plan itself. "
                       "Ask the household.")
NEEDS_PRIVATE = "Connections cannot add to this list, because it needs a private detail."
NEEDS_FILE = "Connections cannot add to this list, because it needs a file."
NEEDS_HIDDEN_LINK = ("This connection cannot add to this list, because it needs a link to a part of the records this "
                     "connection was not given.")
# A look-only helper: one sentence for /tables' `reason` and a refused send alike (decision 0191). It used to say
# "may look but not suggest changes" on a send, which read as if new records were still allowed.
LOOK_ONLY = ("This helper may only look: it cannot suggest new records or changes. "
             "Ask the household to change its access in Settings.")


def allowed_registry(registry: dict, helper: Helper) -> dict:
    """The tables a helper may use: those of the modules switched on that the household ticked for it. A private
    table (decision 0120), such as medicine doses, is never one of them: a helper cannot read or find it. A health
    list (decision 0301), such as a pet's treatments or People's important details, is one of them only if the
    household said yes to this helper reading health lists (decision 0305); without that yes, whichever parts were
    ticked, every route a helper has starts here, so none of them reads, counts or suggests into one. Nor is a
    money ledger's bank file layouts (decision 0158): how a bank's file is laid out is for the person bringing one
    in, and it can tell which bank the household uses. Inside a part, only the lists the household left ticked for
    this helper are given (decision 0308); a helper from before that has every list of its parts until the next start."""
    return connections.lists_crossing(helper, registry)


# ----- the lists of a part (decision 0308) ---------------------------------------------------------------------

NO_LISTS = "Tick at least one list in the parts you chose."


def part_lists(registry: dict) -> dict[str, list[str]]:
    """Every list a helper could be given, by part (module): all but private lists (0120) and bank file layouts
    (0158), which are never given. Health lists are here: they are given only with a list tick and the health yes."""
    never, found = machinery(registry), {}
    for name, info in registry.items():
        if not info.table.private and name not in never:
            found.setdefault(info.module.name, []).append(name)
    return found


def given_lists(registry: dict, helper: Helper) -> set[str]:
    """The lists of `registry` this helper has a tick for: its own lists, or for a helper from before decision 0308,
    every list of its parts. A health list here is still used only with the health yes."""
    lists = {n for part in helper.modules for n in part_lists(registry).get(part, [])}
    return lists if helper.lists is None else lists & set(helper.lists)


def set_lists(conn, helper_id: int, registry: dict, offered: set[str], ticked: set[str]) -> Helper:
    """Give or take back lists inside a helper's parts (decision 0308). `offered` are the lists the household saw a
    box for; of those, only `ticked` are given. Lists it was not offered (a part switched off, say) stay as they
    were. A list is never given outside the helper's parts, nor to a turned-off helper. A real change is one line
    in the history (`helper_lists`), naming the lists before and after, never a key; it holds from the next request."""
    helper = get(conn, helper_id)
    if helper is None:
        raise PlainError("That connection could not be found.")
    possible = {n for part in helper.modules for n in part_lists(registry).get(part, [])}
    offered = offered & possible
    before = given_lists(registry, helper) if helper.lists is None else set(helper.lists)
    after = (before - offered) | (ticked & offered)
    if after == before:
        return helper
    if after - before and not helper.active:
        raise HelperOff("This connection's access is off, so nothing was given.")
    now = _now()
    with db.transaction(conn):
        connections.write_lists(conn, helper_id, sorted(after))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, 'person', 'helper_lists', 'core__helpers', ?, ?, ?)",
                     (now, helper_id, json.dumps({"lists": sorted(before)}),
                      json.dumps({"lists": sorted(after), "given": sorted(after - before),
                                  "taken_back": sorted(before - after)}, sort_keys=True)))
    return get(conn, helper_id)


def settle_lists(conn, registry: dict, actor: str = "system") -> list[int]:
    """Write in, by name, the lists of every helper made before decision 0308 (its `lists` empty): every list of its
    parts, exactly what it has now. From then on a list that a later update adds to a part is not given until the
    household ticks it. A helper with a part not loaded now is left for a later start, so it loses nothing it has.
    Each is noted in the history (`helper_lists_named`). Returns the helpers written in."""
    loaded, lists, done = {i.module.name for i in registry.values()}, part_lists(registry), []
    rows = connections.load(conn, "every_list = 1")
    now = _now()
    with db.transaction(conn):
        for row in rows:
            if not set(row.modules) <= loaded:
                continue
            named = sorted(n for part in row.modules for n in lists.get(part, []))
            connections.write_lists(conn, row.id, named)
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, 'helper_lists_named', 'core__helpers', ?, NULL, ?)",
                         (now, actor, row.id, json.dumps({"lists": named})))
            done.append(row.id)
    return done


def private_columns(info, helper: Helper | None) -> set[str]:
    """The fields of a table a helper is never sent and may never send: every private (`sensitive`) field, and its
    access hints unless the household said yes to this helper reading them (decision 0305), and every detail the
    household marked sensitive (decision 0351). They are left out and refused exactly like a private field, so a
    helper is told only that a private field was left out."""
    return connections.kept_back(info, helper)


def needs_private(info, helper: Helper) -> bool:
    """Whether a record of this list needs a detail that is private or marked sensitive (decision 0351), so a helper
    could never fill one in."""
    return any(c.required and (c.sensitive or (info.name, c.name) in helper.marked)
               for c in info.table.columns.values())


def without_marked(registry: dict, helper: Helper) -> dict:
    """The lists of `registry` with no detail marked sensitive (decision 0351): what a page that repeats names, amounts
    and days in its own words (what needs attention) may be built from for this helper."""
    lists = {name for name, _detail in helper.marked}
    return {name: info for name, info in registry.items() if name not in lists}


CONSENTS = {"health": ("health_yes_at", "helper_health"), "access_hints": ("access_hints_yes_at", "helper_hints")}


def set_yes(conn, helper_id: int, what: str, yes: bool) -> Helper:
    """Give or take back one of a helper's yeses (decision 0305): `health` or `access_hints`. It holds from the next
    request the helper makes. Giving a yes already given keeps when it was first given; each real change is noted in
    the history (`helper_health_yes`, `helper_health_no`, `helper_hints_yes`, `helper_hints_no`), never a key."""
    column, action = CONSENTS[what]
    helper = get(conn, helper_id)
    if helper is None:
        raise PlainError("That connection could not be found.")
    if yes and not helper.active:
        raise HelperOff("This connection's access is off, so nothing was given.")
    if (getattr(helper, column) is not None) == yes:
        return helper
    now = _now()
    with db.transaction(conn):
        conn.execute(f"UPDATE core__connections SET {column} = ? WHERE id = ?", (now if yes else None, helper_id))
        conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                     "VALUES (?, 'person', ?, 'core__helpers', ?, ?, ?)",
                     (now, f"{action}_{'yes' if yes else 'no'}", helper_id,
                      json.dumps({what: not yes}), json.dumps({what: yes})))
    return get(conn, helper_id)


def clear_yeses(conn, actor: str = "system") -> list[int]:
    """Take back every helper's yeses (decision 0305), noting each in the history. A restore does this, so a copy
    from before a yes was taken back can never give it again; the household ticks it again if it still wants it. Sensitive details given with a password (0368) go the same way."""
    now, cleared = _now(), []
    rows = conn.execute("SELECT id, health_yes_at, access_hints_yes_at FROM core__connections "
                        "WHERE health_yes_at IS NOT NULL OR access_hints_yes_at IS NOT NULL").fetchall()
    with db.transaction(conn):
        for row in rows:
            for what, (column, action) in CONSENTS.items():
                if row[column] is not None:
                    conn.execute(f"UPDATE core__connections SET {column} = NULL WHERE id = ?", (row["id"],))
                    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                                 "VALUES (?, ?, ?, 'core__helpers', ?, ?, ?)",
                                 (now, actor, f"{action}_no", row["id"], json.dumps({what: True}),
                                  json.dumps({what: False})))
            cleared.append(row["id"])
    from dashboard.core import connections_approval  # it reads this file
    return cleared + [i for i in connections_approval.clear(conn, actor) if i not in cleared]


def in_ledger(registry: dict, info) -> bool:
    """Whether a table is one of a money ledger's lists (decision 0147), which helpers can never add to."""
    return any(info.module.name == other.module.name and info.table.name in
               [v for v in other.table.ledger.values() if isinstance(v, str)]
               for other in registry.values() if other.table.ledger)


def hidden_links(info, helper: Helper, registry: dict) -> list:
    """The link columns of a table that point into a part this helper was not given (or one switched off).

    A helper never sees these: not in the table's description, not in records, and it may not suggest them.
    Leaving them out is what stops a helper given Vehicles from learning anything about People."""
    return connections.links_hidden(info, helper, registry)
