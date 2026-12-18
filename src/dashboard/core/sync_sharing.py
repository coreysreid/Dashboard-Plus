"""What your other computers get: the household's sharing choice for each list and detail, never more than each module's own travel rule and nothing until someone says yes (decisions 0140, 0306).

A list is Shared with your other computers, Shared but not the private details (said "but not the amount" where
a private detail is an amount), or Only on this computer. A detail is Shared, Only on this computer, or, where its
module shares it only for some kinds (an Important detail), Shared only for those kinds. The module's own rule in
tables.toml (decision 0100) is the most a list or detail may share; nothing is shared without a yes (decision 0306).

A column a module marks `travels_fixed` (codes, which work like passwords) and a private column whose module has
not said whether it travels can never be shared: they show as fixed, with the reason. Keeping something on this
computer happens at once and also cleans what is already waiting in the change log; starting to share something
private needs the person's confirmation, and every choice is a line in history, with Undo for one that shared more.
Nothing here names a module: it works over every declared table and column.

Every list its module lets travel starts "not answered yet" (decision 0306, as health lists did since decision 0145):
kept here exactly like Only on this computer until someone in the household answers "Share them or keep them
here?"; a list its module says `travels = "never"` starts Only on this computer. The answer is saved like any other
choice (Shared is saved too, so it outlives any later change of where lists start), and Undo of sharing puts the
question back. "Not answered yet" is never offered as a choice: only the answer is. A private detail goes only once
its list is answered Shared, which names it and asks first; "Share all of these" answers Shared but not the private
details. A health list (`health = true`) is always answered on its own.

For pairing (decision 0302, not used until pairing is built): the rules a household agreed to can be read back as
Rules (`agreed_rules`), never looser than today's (`stricter`), compared with today's by the same test as the page's
confirmation (`compare`), and the history says which lists were shared again after a point (`shared_again`).
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone

from dashboard.core import db, fraud_guard
from dashboard.core.modules import Column
from dashboard.core.schema import join_table_name, target_table
from dashboard.errors import PlainError

TABLE = "core__sharing_choices"
HISTORY = TABLE  # history lines are kept in core__audit under this name, record_id 0
LOG = "core__sync_changes"
LIST_CHOICES = ("local", "shared_not_private", "shared")  # strictest first
ASK = "ask"  # decision 0145: a health list nobody has answered for yet; kept here exactly as "local" is
LIST_RANK = {ASK: 0, "local": 0, "shared_not_private": 1, "shared": 2}
DETAIL_CHOICES = ("local", "kinds", "shared")  # strictest first
LIST_WORDS = {"shared": "Shared with your other computers",
              "shared_not_private": "Shared, but not the private details",
              "local": "Only on this computer",
              ASK: "Not answered yet, so only on this computer"}
DETAIL_WORDS = {"shared": "Shared with your other computers", "kinds": "Shared only for some kinds",
                "local": "Only on this computer"}
MONEY_TYPES = ("money",)
# Decision 0304: the wire form of a link from a shared record to a record whose list stays on this computer (kept here,
# a health list not answered yet, or a list whose module is off here). It carries no ID and no name: only that the
# linked record is kept on this computer. When that list is shared again, its full copy reconnects the link.
KEPT_LINK = {"kept_here": True}
UNREVIEWED = "Its module has not said yet whether this may travel, so it stays on this computer."


class SharingError(PlainError):
    """A sharing choice could not be saved; nothing was changed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ----- what each list and detail may be -------------------------------------------------------------------

def fixed_reason(column: Column) -> str | None:
    """Why this detail can never travel, or None when the household may choose."""
    if column.travels_fixed:
        return column.travels_fixed
    if not column.travels_reviewed:
        return UNREVIEWED
    return None


def private_columns(info) -> list[Column]:
    """The private details of a list that could travel by choice (not the fixed ones)."""
    return [c for c in info.table.columns.values() if c.sensitive and fixed_reason(c) is None]


def list_default(info) -> str:
    """Where a list starts before anyone answers: Only on this computer where its module keeps it here
    (`travels = "never"`), otherwise "not answered yet" (decision 0306; health lists since decision 0145), which
    is kept here exactly as Only on this computer until someone in the household says yes."""
    return "local" if info.table.travels == "never" else ASK


def kept_here(choice: str) -> bool:
    """Only on this computer, or a health list not answered yet: nothing of it is written to go anywhere."""
    return choice in ("local", ASK)


def target_kept(conn, registry, target: str, saved: dict | None = None) -> bool:
    """Decision 0304: is the list a link points at kept on this computer, so another computer must not get the
    linked record's ID? True for a list kept here, a health list not answered yet, and a list that is not in
    `registry` (its module is off or not installed here, or no registry was given): fail closed."""
    if registry is None or target not in registry:
        return True
    return kept_here(rules(conn, registry[target], saved).list)


def unanswered(conn, registry) -> list[str]:
    """The lists nobody in the household has answered "Share them or keep them here?" for yet, in registry order
    (decisions 0145 and 0306). Pairing cannot start while any is left; until answered they stay on this computer."""
    saved = _saved(conn)
    return [name for name, info in registry.items() if rules(conn, info, saved).list == ASK]


def detail_default(column: Column) -> str:
    if fixed_reason(column) is not None or column.travels == "never":
        return "local"
    return "kinds" if column.travels == "when" else "shared"


def list_options(info) -> list[str]:
    """Shared, Shared but not the private details (only where there are any), Only on this computer."""
    return ["shared"] + (["shared_not_private"] if private_columns(info) else []) + ["local"]


def detail_options(column: Column) -> list[str]:
    """The choices one detail offers; none for a fixed detail. A detail its module shares only for some kinds
    (an Important detail) can be kept here, or shared for those kinds, never for every kind: the other kinds
    (access instructions) stay on this computer."""
    if fixed_reason(column) is not None:
        return []
    return ["kinds", "local"] if column.travels == "when" else ["shared", "local"]


def list_words(info, choice: str) -> str:
    if choice == "shared_not_private":
        if any(c.type in MONEY_TYPES for c in private_columns(info)):
            return "Shared, but not the amount"
        return LIST_WORDS[choice]
    return LIST_WORDS[choice]


def detail_words(column: Column, choice: str, kinds_words: str = "") -> str:
    if choice == "kinds" and kinds_words:
        return f"Shared only for {kinds_words}"
    return DETAIL_WORDS[choice]


def kinds_words(info, column: Column) -> str:
    """"allergy, condition or medication": the kinds a detail is shared for, in the module's own words."""
    if column.travels != "when":
        return ""
    (other, allowed), = column.travels_when.items()
    names = {c.key: c.label for c in info.table.columns[other].choices}
    found = [names.get(k, k).lower() for k in allowed]
    return found[0] if len(found) == 1 else ", ".join(found[:-1]) + " or " + found[-1]


# ----- the household's saved choices -------------------------------------------------------------------------

def _saved(conn, table: str | None = None) -> dict:
    """{(table, column or ''): choice} as saved; empty for a data file from before decision 0140."""
    try:
        if table is None:
            rows = conn.execute(f"SELECT table_name, column_name, choice FROM {TABLE}").fetchall()
        else:
            rows = conn.execute(f"SELECT table_name, column_name, choice FROM {TABLE} WHERE table_name = ?",
                                (table,)).fetchall()
    except sqlite3.OperationalError:
        return {}
    return {(r[0], r[1]): r[2] for r in rows}


@dataclass
class Rules:
    """One list's sharing as it is now: the list's choice and each detail's, defaults filled in."""
    info: object
    list: str
    details: dict = field(default_factory=dict)

    def allows(self, column: Column, row: dict, held: bool = False) -> bool:
        """May this column's value in this row travel? Never more than the module's rule unless chosen."""
        if kept_here(self.list) or fixed_reason(column) is not None:
            return False
        if self.list == "shared_not_private" and column.sensitive:
            return False
        choice = self.details.get(column.name, detail_default(column))
        if choice == "local":
            return False
        if choice == "kinds":
            (other, allowed), = column.travels_when.items()
            return not held and row.get(other) in allowed
        return True

    def status(self, column: Column) -> int:
        """0 stays here, 1 travels for some rows (some kinds), 2 travels: for what will start travelling."""
        if kept_here(self.list) or fixed_reason(column) is not None:
            return 0
        if self.list == "shared_not_private" and column.sensitive:
            return 0
        choice = self.details.get(column.name, detail_default(column))
        return DETAIL_CHOICES.index(choice)


def rules(conn, info, saved: dict | None = None) -> Rules:
    """The sharing of one list now: saved choices over the module's rule."""
    found = _saved(conn, info.name) if saved is None else saved
    choice = found.get((info.name, ""), list_default(info))
    # "but not the private details" on a list that no longer has any is the same as Shared; any other choice this
    # list does not offer (a saved word this version does not know) fails closed: not answered, or kept here
    if choice != list_default(info) and choice not in list_options(info):
        choice = "shared" if choice == "shared_not_private" else (ASK if list_default(info) == ASK else "local")
    details = {}
    for column in info.table.columns.values():
        wanted = found.get((info.name, column.name))
        details[column.name] = wanted if wanted in detail_options(column) else detail_default(column)
    return Rules(info, choice, details)


def current(conn, registry) -> dict:
    """{item key: choice} for every list and every choosable detail: "table" and "table.column"."""
    saved = _saved(conn)
    found = {}
    for name, info in registry.items():
        now = rules(conn, info, saved)
        found[name] = now.list
        for column in info.table.columns.values():
            if detail_options(column):
                found[f"{name}.{column.name}"] = now.details[column.name]
    return found


def default_of(registry, key: str) -> str:
    table, _, column = key.partition(".")
    info = registry[table]
    return detail_default(info.table.columns[column]) if column else list_default(info)


def options_of(registry, key: str) -> list[str]:
    table, _, column = key.partition(".")
    info = registry.get(table)
    if info is None:
        return []
    if not column:
        return list_options(info)
    found = info.table.columns.get(column)
    return detail_options(found) if found is not None else []


def _rank(key: str, choice: str) -> int:
    return DETAIL_CHOICES.index(choice) if "." in key else LIST_RANK[choice]


def loosens(key: str, before: str, after: str) -> bool:
    return _rank(key, after) > _rank(key, before)


# ----- what a change would start or stop sharing -----------------------------------------------------------

def _with(conn, registry, wanted: dict) -> dict:
    """{table: Rules} for the tables in `wanted` as they would be with those choices."""
    saved = _saved(conn)
    for key, choice in wanted.items():
        table, _, column = key.partition(".")
        saved[(table, column)] = choice
    return {t: rules(conn, registry[t], saved) for t in {k.partition(".")[0] for k in wanted}}


def starts(conn, registry, wanted: dict) -> list[dict]:
    """What would start travelling with these choices, list by list: [{"table", "columns": [Column...],
    "list_starts": bool, "private": bool, "kept": [Column...]}]. A list that starts being shared also tells another
    computer that its records exist. `kept` is only for the words: the private details that still stay here."""
    before = {t: rules(conn, registry[t]) for t in {k.partition(".")[0] for k in wanted}}
    after = _with(conn, registry, wanted)
    return compare(registry, before, after)


def compare(registry, before: dict, after: dict) -> list[dict]:
    """What would start travelling going from `before` to `after` ({table: Rules} each, same tables), in the
    format of `starts`: the one definition of "more" for a choice on the page and for a pairing's fresh yes
    (decision 0302)."""
    found = []
    for table in sorted(after):
        info = registry[table]
        old, new = before[table], after[table]
        columns = [c for c in info.table.columns.values() if new.status(c) > old.status(c)]
        list_starts = kept_here(old.list) and not kept_here(new.list)
        if columns or list_starts:
            # private history, a private detail, or a list with private details starting to be shared at all
            # (another computer would learn, say, that money came back)
            private = bool(info.table.private or any(c.sensitive for c in columns) or
                           (list_starts and any(c.sensitive for c in info.table.columns.values())) or
                           # decision 0300: a health list once kept here asks again before it starts going
                           (list_starts and info.table.health and old.list != ASK))
            kept = [c for c in info.table.columns.values() if c.sensitive and new.status(c) == 0]
            found.append({"table": table, "info": info, "columns": columns, "list_starts": list_starts,
                          "private": private, "kept": kept})
    return found


def needs_confirmation(found: list[dict]) -> bool:
    """Starting to share anything private (a private detail, or a list of private history) asks first."""
    return any(f["private"] for f in found)


def check(registry, wanted: dict) -> None:
    """Refuse a choice a list or detail does not offer, such as sharing a code."""
    for key, choice in wanted.items():
        options = options_of(registry, key)
        if options and choice == ASK and not key.partition(".")[2] and default_of(registry, key) == ASK:
            continue  # putting a health list's question back (Undo of an answer); never a choice on the page
        if not options:
            raise SharingError("That detail can never be shared, so nothing was changed.")
        if choice not in options:
            raise SharingError("That choice is not one this list offers, so nothing was changed.")


# ----- saving a choice -------------------------------------------------------------------------------------

def _store(conn, registry, key: str, choice: str, now: str) -> None:
    table, _, column = key.partition(".")
    if choice == default_of(registry, key):
        conn.execute(f"DELETE FROM {TABLE} WHERE table_name = ? AND column_name = ?", (table, column))
    else:
        conn.execute(f"INSERT INTO {TABLE} (table_name, column_name, choice, updated_at) VALUES (?, ?, ?, ?) "
                     f"ON CONFLICT(table_name, column_name) DO UPDATE SET choice = excluded.choice, "
                     f"updated_at = excluded.updated_at", (table, column, choice, now))


def apply(conn, registry, wanted: dict, actor: str = "person", undoing: int | None = None) -> int | None:
    """Save these choices in one transaction, with one line in history, and clean the change log of anything
    a tighter choice now keeps here. Returns the history line's number, or None when nothing changed.

    The caller decides whether the person has confirmed: this only refuses choices that are not offered."""
    check(registry, wanted)
    now_choices = current(conn, registry)
    changed = {k: v for k, v in wanted.items() if now_choices.get(k) != v}
    if not changed:
        return None
    before = {k: now_choices[k] for k in changed}
    loosened = any(loosens(k, before[k], changed[k]) for k in changed)
    tightened = [k for k in changed if loosens(k, changed[k], before[k])]
    now = _now()
    with db.transaction(conn):
        for key, choice in changed.items():
            _store(conn, registry, key, choice, now)
        after = {"choices": changed, "loosened": loosened}
        if undoing is not None:
            after["undid"] = undoing
        cursor = conn.execute(
            "INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
            "VALUES (?, ?, ?, ?, 0, ?, ?)",
            (now, actor, "sharing_undo" if undoing is not None else "sharing_choice", HISTORY,
             json.dumps({"choices": before}, sort_keys=True), json.dumps(after, sort_keys=True)))
        if tightened:
            scrub(conn, registry, {k.partition(".")[0] for k in tightened})
    return cursor.lastrowid


def scrub(conn, registry, tables, after_seq: int = 0) -> int:
    """Clean change-log lines after `after_seq` (stage 1 sends nothing, so every line) of what these lists now
    keep here: every line of a list now Only on this computer (so not even that a record exists is left), and
    the values of details now kept here, which become withheld names. Returns how many lines changed."""
    touched = 0
    try:
        conn.execute(f"SELECT 1 FROM {LOG} LIMIT 1")
    except sqlite3.OperationalError:
        return 0
    for table in sorted(tables):
        info = registry.get(table)
        if info is None:
            continue
        now = rules(conn, info)
        if kept_here(now.list):
            joins = [join_table_name(info.module.name, info.table.name, c.name)
                     for c in info.table.columns.values() if c.type == "links"]
            for name in [table] + joins:
                touched += conn.execute(f"DELETE FROM {LOG} WHERE seq > ? AND table_name = ?",
                                        (after_seq, name)).rowcount
            touched += _scrub_links_into(conn, registry, table, after_seq)
            continue
        kept = {c.name for c in info.table.columns.values() if now.status(c) == 0}
        for column in info.table.columns.values():
            if column.type == "links" and column.name in kept:
                join = join_table_name(info.module.name, info.table.name, column.name)
                touched += conn.execute(f"DELETE FROM {LOG} WHERE seq > ? AND table_name = ?",
                                        (after_seq, join)).rowcount
        for line in conn.execute(f"SELECT seq, patch, withheld FROM {LOG} WHERE seq > ? AND table_name = ?",
                                 (after_seq, table)).fetchall():
            patch, withheld = json.loads(line["patch"]), set(json.loads(line["withheld"]))
            gone = kept & set(patch)
            if gone:
                for name in gone:
                    patch.pop(name)
                conn.execute(f"UPDATE {LOG} SET patch = ?, withheld = ? WHERE seq = ?",
                             (json.dumps(patch, sort_keys=True), json.dumps(sorted(withheld | gone)), line["seq"]))
                touched += 1
    return touched


def _scrub_links_into(conn, registry, table: str, after_seq: int = 0) -> int:
    """Decision 0304: a list now kept here leaves no ID of its records in other lists' waiting lines. A link to one
    of its records becomes the kept-here marker, and a many-to-many pair that names one is removed."""
    touched = 0
    for name, info in registry.items():
        if name == table:
            continue
        links = [c.name for c in info.table.columns.values()
                 if c.type == "link" and target_table(info.module.name, c) == table]
        for column in info.table.columns.values():
            if column.type == "links" and target_table(info.module.name, column) == table:
                join = join_table_name(info.module.name, info.table.name, column.name)
                touched += conn.execute(f"DELETE FROM {LOG} WHERE seq > ? AND table_name = ? AND target_id IN "
                                        f"(SELECT global_id FROM {table})", (after_seq, join)).rowcount
        if not links:
            continue
        for line in conn.execute(f"SELECT seq, patch FROM {LOG} WHERE seq > ? AND table_name = ?",
                                 (after_seq, name)).fetchall():
            patch = json.loads(line["patch"])
            found = [c for c in links if isinstance(patch.get(c), str)]
            if found:
                for column in found:
                    patch[column] = dict(KEPT_LINK)
                conn.execute(f"UPDATE {LOG} SET patch = ? WHERE seq = ?", (json.dumps(patch, sort_keys=True),
                                                                          line["seq"]))
                touched += 1
    return touched


def mask_waiting_cards(conn, after_seq: int = 0) -> int:
    """Decision 0142: a full card number that reached a waiting (unsent) change-log line before decision 0141 is
    replaced there by its last four digits (••••1234), whichever field it sits in. Stage 1 sends nothing, so every
    line after `after_seq` is waiting. Returns how many lines changed."""
    try:
        lines = conn.execute(f"SELECT seq, patch FROM {LOG} WHERE seq > ?", (after_seq,)).fetchall()
    except sqlite3.OperationalError:
        return 0
    changed = 0
    for line in lines:
        try:
            patch = json.loads(line["patch"])
        except ValueError:
            continue
        cleaned = {k: fraud_guard.mask_cards(v) if isinstance(v, str) else v for k, v in patch.items()}
        if cleaned != patch:
            conn.execute(f"UPDATE {LOG} SET patch = ? WHERE seq = ?", (json.dumps(cleaned, sort_keys=True), line["seq"]))
            changed += 1
    return changed


def clean_waiting(conn, registry, after_seq: int = 0) -> int:
    """Decision 0300: at every start, waiting lines follow today's rules for every list, so a module that now keeps
    a list or detail here (or a health list not answered yet, decision 0145) leaves nothing of it ready to go. Only
    lists with something to clean are scrubbed, so a large household's start stays quick. Returns lines changed."""
    try:
        conn.execute(f"SELECT 1 FROM {LOG} LIMIT 1")
    except sqlite3.OperationalError:
        return 0
    dirty = []
    for table, info in registry.items():
        now = rules(conn, info)
        names = [table] + [join_table_name(info.module.name, info.table.name, c.name)
                           for c in info.table.columns.values() if c.type == "links"]
        if kept_here(now.list):
            if any(conn.execute(f"SELECT 1 FROM {LOG} WHERE seq > ? AND table_name = ? LIMIT 1", (after_seq, n))
                   .fetchone() for n in names):
                dirty.append(table)
            continue
        for column in info.table.columns.values():
            if now.status(column) != 0:
                continue
            if column.type == "links":
                join = join_table_name(info.module.name, info.table.name, column.name)
                found = conn.execute(f"SELECT 1 FROM {LOG} WHERE seq > ? AND table_name = ? LIMIT 1",
                                     (after_seq, join)).fetchone()
            else:
                found = conn.execute(f"SELECT 1 FROM {LOG} WHERE seq > ? AND table_name = ? AND patch LIKE ? LIMIT 1",
                                     (after_seq, table, f'%"{column.name}"%')).fetchone()
            if found:
                dirty.append(table)
                break
    return scrub(conn, registry, dirty, after_seq) if dirty else 0


def hold_unanswered(conn, registry, after_seq: int = 0) -> int:
    """Decision 0145: a health list not answered yet has nothing waiting to go. Lines written before it was asked
    about (when such lists started Shared) are removed, as for a list kept here. Returns how many went."""
    return scrub(conn, registry, unanswered(conn, registry), after_seq)


# ----- rules a household agreed to at pairing (decision 0302) ----------------------------------------------

def agreed_rules(info, agreed: dict) -> Rules:
    """One list's sharing exactly as agreed (`agreed` is `current()` as it was then). Anything the agreement does
    not name, or names with a choice this list or detail no longer offers, is kept here: a list or detail that
    appeared since (a module switched on, a detail its module now lets travel) was never agreed to."""
    choice = agreed.get(info.name)
    if choice not in LIST_RANK:
        choice = "local"
    details = {}
    for column in info.table.columns.values():
        wanted = agreed.get(f"{info.name}.{column.name}")
        details[column.name] = wanted if wanted in detail_options(column) else "local"
    return Rules(info, choice, details)


def stricter(one: Rules, other: Rules) -> Rules:
    """The tighter of two Rules for the same list, list and detail one at a time: a value travels only where both
    would let it (keeping something here takes effect at once, even over an agreement)."""
    choice = min(one.list, other.list, key=LIST_RANK.__getitem__)
    details = {name: min(one.details.get(name, "local"), other.details.get(name, "local"), key=DETAIL_CHOICES.index)
               for name in one.info.table.columns}
    return Rules(one.info, choice, details)


# ----- history and Undo ------------------------------------------------------------------------------------

def history(conn, limit: int = 20) -> list[dict]:
    """The household's sharing choices, newest first: {"id", "at", "action", "before", "after", "loosened",
    "undid", "actor"}. A restore that kept an answer from just before it (decision 0307) is a line too."""
    rows = conn.execute("SELECT id, at, actor, action, before, after FROM core__audit WHERE table_name = ? AND "
                        "action IN ('sharing_choice', 'sharing_undo') ORDER BY id DESC LIMIT ?",
                        (HISTORY, max(1, limit))).fetchall()
    found = []
    for r in rows:
        after = json.loads(r["after"] or "{}")
        found.append({"id": r["id"], "at": r["at"], "action": r["action"],
                      "before": json.loads(r["before"] or "{}").get("choices", {}),
                      "after": after.get("choices", {}), "loosened": bool(after.get("loosened")),
                      "undid": after.get("undid"), "actor": r["actor"]})
    return found


def _undone(conn) -> set[int]:
    found = set()
    for r in conn.execute("SELECT after FROM core__audit WHERE table_name = ? AND action = 'sharing_undo'",
                          (HISTORY,)):
        undid = json.loads(r[0] or "{}").get("undid")
        if undid is not None:
            found.add(int(undid))
    return found


def undoable(conn, registry, entry: dict) -> bool:
    """A choice that shared more can be undone while every one of its choices is still as it left them."""
    if entry["action"] != "sharing_choice" or not entry["loosened"] or entry["id"] in _undone(conn):
        return False
    now = current(conn, registry)
    return all(now.get(k) == v for k, v in entry["after"].items()) and \
        all(options_of(registry, k) for k in entry["before"])


def undo(conn, registry, entry_id: int, actor: str = "person") -> int:
    """Put back the choices from before one that shared more. Keeping things here happens at once."""
    found = next((e for e in history(conn, 10_000) if e["id"] == entry_id), None)
    if found is None or not undoable(conn, registry, found):
        raise SharingError("This choice has changed since then, or was already undone, so nothing was undone.")
    done = apply(conn, registry, found["before"], actor, undoing=entry_id)
    if done is None:
        raise SharingError("Nothing needed undoing.")
    return done


def _shared_again_kind(key: str, was: str, choice: str) -> str | None:
    """"list" for a list kept here (or not answered) now shared, "private details" for a list whose private details
    were kept here and now travel, "detail" for a detail kept here now shared; None for anything else."""
    if "." in key:
        return "detail" if was == "local" and choice != "local" else None
    if kept_here(was) and not kept_here(choice):
        return "list"
    return "private details" if was == "shared_not_private" and choice == "shared" else None


def shared_again(conn, registry, after_id: int = 0, after_time: str | None = None) -> list[dict]:
    """Lists, and details, that moved from kept here (or not answered yet) to shared after a point in history (an
    audit line number, or a time), and are still shared now, oldest move first: {"key", "table", "column", "kind",
    "id", "at"}. Their records' revisions did not move while they were kept here, so stage 2 must send them from a
    full copy, not the change log (decision 0140's downside, decision 0302)."""
    query = ("SELECT id, at, before, after FROM core__audit WHERE table_name = ? AND action IN "
             "('sharing_choice', 'sharing_undo') AND id > ?")
    params: list = [HISTORY, max(0, int(after_id or 0))]
    if after_time is not None:
        query += " AND at > ?"
        params.append(after_time)
    found: dict = {}
    for r in conn.execute(query + " ORDER BY id", params).fetchall():
        before = json.loads(r["before"] or "{}").get("choices", {})
        for key, choice in json.loads(r["after"] or "{}").get("choices", {}).items():
            kind = None if key in found or key not in before else _shared_again_kind(key, before[key], choice)
            if kind is not None:
                found[key] = {"key": key, "table": key.partition(".")[0], "column": key.partition(".")[2],
                              "kind": kind, "id": r["id"], "at": r["at"]}
    now = current(conn, registry)
    still = []
    for key, entry in found.items():
        if entry["table"] not in registry or kept_here(now.get(entry["table"], "local")):
            continue  # moved back to kept here since: nothing of it goes, so nothing to copy
        if entry["kind"] == "detail" and now.get(key, "local") == "local":
            continue
        if entry["kind"] == "private details" and now.get(key) != "shared":
            continue
        still.append(entry)
    return sorted(still, key=lambda e: (e["id"], e["key"]))
