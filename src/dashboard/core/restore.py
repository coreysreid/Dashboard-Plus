"""Restore from a backup: check copies without changing them, put one back safely, and undo it.

A restore puts records back, never a yes that was taken back since (decision 0307): for each list and detail it keeps
the stricter of the backup's sharing answer and the one in use just before, and it does not bring back a pairing yes or
a helper's access that the records in use no longer hold. Undo of a restore does the same for what was changed after
the restore, so a yes taken back then stays taken back. A person turned off in Who uses Dashboard Plus stays turned off
(decision 0309), and a copy from before that list gets its first owner as an upgrade would. Erase for good stays
switched off if it is off in the records in use (decision 0335). Passwords are always today's (decision 0367). Ticks
given to a connection before passwords existed do not come back with a copy from then (decision 0372). An encrypted
copy opens only with its keys, and a copy put back into encrypted records is encrypted with theirs (decision 0376)."""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from dashboard.core import backups, connections, connections_cleared, connections_crossed, db, encryption, encryption_store, erase, helpers, migrations, questions, records, sensitive, startup, sync, sync_consent
from dashboard.core import sync_sharing as sharing, users, users_owners, users_password, users_sign_in
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.restore")
JOURNAL_FILE = "restore.json"  # in the data folder: the last restore, so Undo works after a restart
# What a browser or a computer adds to a second file of the same name: "(1)", " 2", " - Copy (2)", " copy 2", " (copy)".
RENAMED = r"(?P<renamed> ?\([0-9]{1,3}\)| [0-9]{1,3}| - Copy(?: \([0-9]{1,3}\))?| copy(?: [0-9]{1,3})?| \(copy\))"
NAME = re.compile(rf"^({backups.KINDS})-[0-9][0-9-]*{RENAMED}?\.db$")  # its own names, and renamed ones (0327)
KINDS = {"daily": "Daily", "close": "When the dashboard was closed", "before-update": "Before an update",
         "before-restore": "Before a restore", "before-undo": "Before an undo",
         "before-move": "Before a reminder was moved",  # decision 0117
         "before-tidy": "Before a sensitive detail was tidied",  # decision 0141
         "before-sync": "Before the first sync with another computer",
         "before-repair": "Before a repair on Is my data healthy?"}  # decision 0382
PLACES = {"data": "Data folder", "computer": "This computer"}
NOTHING_CHANGED = "Nothing was changed."
SQLITE_HEADER = b"SQLite format 3\x00"
WAIT_SECONDS = 30.0  # how long a restore waits for open pages to finish with the data file
_one_at_a_time = threading.Lock()
KEPT_ACTOR = "system:restore"  # decision 0307: who history says kept an answer from just before a restore
YES_SUFFIX = "_yes_at"  # a helper's own yes (decision 0305): a core__helpers column named like this, empty for no
HELPER_FIELDS = ("id", "revoked_at", "access", "modules", "lists")
ANSWERS_CHANGED = ("Your sharing choices, a connection, a pairing or the Erase for good choice changed while the backup "
                   "was being prepared, so it was not put back. Try again.")


LOCKED = "This copy is encrypted with other keys than the ones in use here."


class RestoreError(PlainError):
    """A restore could not be done. The records in use were not changed."""


@dataclass
class Copy:
    """One backup file, and what checking it found."""
    place: str          # "data" or "computer"
    name: str
    path: Path
    size: int
    made: datetime
    stamp: str          # its size and change time: shows whether the file changed after it was looked at
    state: str = "unchecked"  # ready, update, damaged, newer, unknown, edited, not-ours, locked (needs its own keys, 0376)
    reason: str = ""
    pending: int = 0    # database changes this program would make to a copy of it
    encrypted: bool = False  # decision 0376
    made_from: str = "inside"  # where `made` was read: inside, change (its last change) or file (decision 0327)

    @property
    def kind(self) -> str:
        match = NAME.match(self.name)
        return KINDS[match.group(1)] if match else "Backup"

    @property
    def renamed(self) -> bool:
        """True for a copy whose name was added to, such as "daily-2026-06-01 (1).db" (decision 0327)."""
        match = NAME.match(self.name)
        return bool(match and match.group("renamed"))

    @property
    def where(self) -> str:
        return PLACES[self.place]

    @property
    def usable(self) -> bool:
        return self.state in ("ready", "update")


# ----- finding copies ---------------------------------------------------------------------------------

def folders(data_dir: Path, extra_dir: Path | None, conn) -> dict[str, Path]:
    """Where this data folder's backups are: its own backups folder and, if there is one, its second copy
    folder on this computer. Nothing is created or written. On a Mac the earlier hidden folder is used until the
    new one holds a copy (decision 0327)."""
    found = {"data": Path(data_dir) / "backups"}
    folder_id = _folder_id(extra_dir, conn)
    if folder_id:
        found["computer"] = Path(extra_dir) / folder_id
        earlier = earlier_copies(extra_dir, conn)
        if earlier and earlier["listed"]:
            found["computer"] = earlier["folder"]
    return found


def _folder_id(extra_dir: Path | None, conn) -> str | None:
    """The name of this data folder's own part of the second backup folder, if it has one."""
    from dashboard.core import settings

    folder_id = settings.get(conn, "backups.folder_id") if extra_dir is not None else None
    return folder_id if isinstance(folder_id, str) and backups.FOLDER_ID.fullmatch(folder_id) else None


def earlier_copies(extra_dir: Path | None, conn) -> dict | None:
    """On a Mac, this data folder's second copies still in the earlier hidden folder (decision 0327), or None:
    {"folder", "count", "shown": the folder in words, "listed": True until the new folder holds a copy}."""
    hidden, folder_id = backups.earlier_extra_dir(extra_dir), _folder_id(extra_dir, conn)
    if hidden is None or folder_id is None:
        return None
    folder = Path(hidden) / folder_id
    count = backups.count_copies(folder)
    if not count:
        return None
    return {"folder": folder, "count": count, "shown": f"{backups.EARLIER_MAC_FOLDER}/{folder_id}",
            "listed": not backups.count_copies(Path(extra_dir) / folder_id)}


def other_folders(extra_dir: Path | None, conn) -> Path | None:
    """The second backup folder on this computer when it also holds copies of another data folder, such as a USB stick
    that was lost (decision 0393), or None. Those copies are not listed: they may be another household's."""
    if extra_dir is None:
        return None
    own = _folder_id(extra_dir, conn)
    try:
        found = any(backups.FOLDER_ID.fullmatch(f.name) and f.name != own and backups.count_copies(f)
                    for f in Path(extra_dir).iterdir())
    except OSError:
        return None  # not there yet, or it cannot be read
    return Path(extra_dir) if found else None


def _copy(place: str, path: Path) -> Copy:
    info = path.stat()
    moment, source = backups.made(path)
    return Copy(place, path.name, path, info.st_size, moment, f"{info.st_size}-{info.st_mtime_ns}", encrypted=db.is_encrypted(path), made_from=source)


def find(places: dict[str, Path]) -> list[Copy]:
    """Every backup this program made in those folders, newest first. Only names it makes are listed, and those
    names as a browser or computer renames a second copy (decision 0327)."""
    copies = []
    for place, folder in places.items():
        try:
            paths = [p for p in Path(folder).iterdir() if NAME.match(p.name) and p.is_file()]
        except OSError:
            continue  # the folder is not there (yet), or cannot be read
        for path in paths:
            try:
                copies.append(_copy(place, path))
            except OSError:
                continue
    return sorted(copies, key=lambda c: (c.made, c.name), reverse=True)


def get(places: dict[str, Path], place: str, name: str) -> Copy | None:
    """One copy, named by its place and exact file name, or None. A name with a folder in it is never used."""
    if place not in places or not NAME.match(name or ""):
        return None
    path = places[place] / name
    try:
        return _copy(place, path) if path.is_file() else None
    except OSError:
        return None


# ----- checking a copy, read-only ---------------------------------------------------------------------

def known_tracks(loaded) -> dict[str, list[migrations.Migration]]:
    """The database changes this program knows: its own, then each module's in use."""
    tracks = {migrations.CORE_TRACK: migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)}
    for module in loaded:
        tracks[module.name] = module.migrations
    return tracks


def open_read_only(path: Path) -> sqlite3.Connection:
    """Open a database file so that nothing can be written to it, not even SQLite's own bookkeeping. Encrypted records
    in use are read where they are open, and an encrypted copy is opened in memory (decision 0376)."""
    store = db.store_for(path)
    if store is not None:
        conn = store.connect()
        conn.execute("PRAGMA query_only=ON")
        return conn
    if db.is_encrypted(path):
        return encryption_store.open_copy(path)
    conn = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _applied(conn) -> dict[str, dict[int, str]]:
    """{track: {number: checksum}} as recorded in a copy, or {} if it has no such record."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'core__migrations'").fetchone():
        return {}
    found: dict[str, dict[int, str]] = {}
    for row in conn.execute("SELECT track, number, checksum FROM core__migrations"):
        found.setdefault(row["track"], {})[int(row["number"])] = row["checksum"]
    return found


def compatibility(done: dict[str, dict[int, str]], tracks: dict) -> tuple[str, str, int]:
    """Whether this program can use a copy with these database changes: (state, reason, changes to make)."""
    if not done.get(migrations.CORE_TRACK):
        return "not-ours", "This file is not a Dashboard Plus backup.", 0
    unknown = sorted(t for t in done if t not in tracks and done[t])
    if unknown:
        return ("unknown", f"This copy has records for a part this copy of Dashboard Plus does not have "
                f"({', '.join(unknown)}). Restoring it could lose them, so it cannot be used here.", 0)
    pending = 0
    for track, steps in tracks.items():
        known = {m.number: m.checksum for m in steps}
        for number, checksum in done.get(track, {}).items():
            if number not in known:
                return ("newer", "This copy was made by a newer version of Dashboard Plus. Update Dashboard "
                        "Plus first, then try again.", 0)
            if known[number] != checksum:
                return ("edited", "This copy was made with a changed version of Dashboard Plus, so it cannot "
                        "be brought up to date safely.", 0)
        pending += len([n for n in known if n not in done.get(track, {})])
    if pending:
        return "update", "Check passed. It was made by an older version and will be brought up to date.", pending
    return "ready", "Check passed.", 0


def check(copy: Copy, tracks: dict, full: bool = False) -> Copy:
    """Check a copy without changing it: is it whole, and can this program use it? `full` runs SQLite's
    complete integrity check; otherwise its quicker check is used (for the list)."""
    damaged = "This copy is damaged, so it cannot be used. Try another copy."
    try:
        with open(copy.path, "rb") as handle:
            header = handle.read(len(SQLITE_HEADER))
    except OSError:
        copy.state, copy.reason = "damaged", "This copy could not be read."
        return copy
    if copy.encrypted:
        try:
            if not encryption_store.can_open(copy.path):
                copy.state, copy.reason = "locked", LOCKED
                return copy
        except PlainError:
            copy.state, copy.reason = "damaged", damaged
            return copy
    elif header != SQLITE_HEADER:
        copy.state, copy.reason = ("damaged", damaged) if copy.size < 512 else ("not-ours", "This file is not a Dashboard Plus backup.")
        return copy
    try:
        conn = open_read_only(copy.path)
    except (sqlite3.Error, encryption.EncryptionError, OSError):
        copy.state, copy.reason = "damaged", damaged
        return copy
    try:
        result = conn.execute("PRAGMA integrity_check" if full else "PRAGMA quick_check").fetchall()
        if [tuple(r) for r in result] != [("ok",)]:
            copy.state, copy.reason = "damaged", damaged
            return copy
        copy.state, copy.reason, copy.pending = compatibility(_applied(conn), tracks)
    except sqlite3.Error:
        copy.state, copy.reason = "damaged", damaged
    finally:
        conn.close()
    return copy


def counts(conn, table_names) -> dict[str, int | None]:
    """How many records (not deleted) each table holds; None for a table this database does not have."""
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    found: dict[str, int | None] = {}
    for name in table_names:
        if name not in have:
            found[name] = None
            continue
        columns = {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}
        where = " WHERE deleted_at IS NULL" if "deleted_at" in columns else ""
        found[name] = conn.execute(f"SELECT COUNT(*) FROM {name}{where}").fetchone()[0]
    return found


def copy_counts(copy: Copy, table_names) -> dict[str, int | None]:
    """Record counts in a backup, read-only."""
    conn = open_read_only(copy.path)
    try:
        return counts(conn, table_names)
    finally:
        conn.close()


# ----- the restore journal ----------------------------------------------------------------------------

def journal(data_dir: Path) -> dict | None:
    """The last restore that can still be undone, or None. A journal naming a copy that is not there,
    or a name this program does not make, is ignored."""
    try:
        found = json.loads((Path(data_dir) / JOURNAL_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(found, dict):
        return None
    before = found.get("before_restore")
    if not isinstance(before, str) or not backups.MADE_NAME.match(before) or not before.startswith("before-restore-"):
        return None
    if not (Path(data_dir) / "backups" / before).is_file():
        return None
    return found


def dismiss(data_dir: Path) -> None:
    """Keep the restored records: Undo is no longer offered."""
    (Path(data_dir) / JOURNAL_FILE).unlink(missing_ok=True)


def _write_journal(data_dir: Path, entry: dict) -> None:
    path = Path(data_dir) / JOURNAL_FILE
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps(entry, indent=1), encoding="utf-8")
    db.keep_private(partial)
    db.replace_file(partial, path)
    db.keep_private(path)


# ----- putting a copy back ----------------------------------------------------------------------------

def restore(data_dir: Path, source: Copy, loaded, seen: str | None = None) -> dict:
    """Put a backup back in place of the records in use. Returns what happened, for the result page.

    First checks the copy in full; copies it into the data folder as a new file and brings that copy up
    to date; then, with no page using the data file, makes a checked "before restore" backup of the
    records in use and swaps the prepared copy into place in one step. The journal names the
    before-restore backup so the restore can be undone. On any failure before the swap the prepared copy
    is deleted, the records in use are as they were, and RestoreError says "Nothing was changed."
    `seen` is the copy's stamp when the household looked at it; a copy changed since then is refused."""
    entry = _put_back(data_dir, source, loaded, seen, "before-restore")
    entry["undo_saved"] = True
    try:
        _write_journal(data_dir, {k: v for k, v in entry.items() if k != "undo_saved"})
    except OSError:
        log.exception("The restore worked but its Undo note could not be saved")
        entry["undo_saved"] = False
    return entry


def undo(data_dir: Path, loaded) -> dict:
    """Undo the last restore: put back the before-restore copy it made (itself a restore, which first
    makes a "before undo" backup). Afterwards Undo is no longer offered."""
    found = journal(data_dir)
    if found is None:
        raise RestoreError(f"There is no restore to undo. {NOTHING_CHANGED}")
    source = get({"data": Path(data_dir) / "backups"}, "data", found["before_restore"])
    if source is None:
        raise RestoreError(f"The copy from before the restore could not be found. {NOTHING_CHANGED}")
    mark = found.get("answers_mark")
    entry = _put_back(data_dir, source, loaded, None, "before-undo",
                      mark if isinstance(mark, int) and not isinstance(mark, bool) else None)
    dismiss(data_dir)
    return entry


def _put_back(data_dir: Path, source: Copy, loaded, seen: str | None, kind: str, mark: int | None = None) -> dict:
    if not _one_at_a_time.acquire(blocking=False):
        raise RestoreError(f"Another restore is already running. {NOTHING_CHANGED}")
    try:
        return _put_back_alone(Path(data_dir), source, loaded, seen, kind, mark)
    finally:
        _one_at_a_time.release()


def _put_back_alone(data_dir: Path, source: Copy, loaded, seen: str | None, kind: str,
                    mark: int | None = None) -> dict:
    current = startup.database_path(data_dir)
    tracks = known_tracks(loaded)
    try:
        fresh = _copy(source.place, source.path)
    except OSError:
        raise RestoreError(f"That backup could not be found. {NOTHING_CHANGED}") from None
    if seen is not None and fresh.stamp != seen:
        raise RestoreError(f"This backup changed after you looked at it. Look at it again first. {NOTHING_CHANGED}")
    check(fresh, tracks, full=True)
    if not fresh.usable:
        raise RestoreError(f"{fresh.reason} {NOTHING_CHANGED}")
    staged = data_dir / f"restore-staging-{secrets.token_hex(6)}.db"
    try:
        previous = _check_current(current, tracks)
        registry = records.build_registry(loaded)
        today = _read_answers(current, registry, mark if kind == "before-undo" else None)
        kept, answers_mark, people_off = _stage(fresh.path, staged, data_dir, loaded, tracks, previous,
                                                undo=kind == "before-undo", today=today, registry=registry)
        with db.gate(current).alone(WAIT_SECONDS):
            if _read_answers(current, registry, mark if kind == "before-undo" else None) != today:
                raise RestoreError(ANSWERS_CHANGED)  # a yes taken back while the copy was prepared must hold (0307)
            before = _backup_current(current, data_dir / "backups", kind)
            _keep_todays_own(current, staged)
            _swap(staged, current)
            _nobody_locked_out(current, data_dir)
    except PlainError as error:
        _remove(staged)
        log.warning("A restore was refused: %s", error)
        message = str(error)
        raise RestoreError(message if NOTHING_CHANGED in message else f"{message} {NOTHING_CHANGED}") from error
    except (sqlite3.Error, OSError) as error:
        _remove(staged)
        log.exception("A restore could not be done")
        raise RestoreError(f"The backup could not be put back. Check that the drive is still plugged in and "
                           f"has free space, then try again. {NOTHING_CHANGED}") from error
    except BaseException:
        _remove(staged)
        raise
    log.info("Restored backup %s from the %s; the records before were kept as %s", fresh.name, fresh.place, before.name)
    return {"restored_at": datetime.now().isoformat(timespec="seconds"),
            "from": {"place": fresh.place, "file": fresh.name, "made": fresh.made.isoformat(timespec="seconds")},
            "brought_up_to_date": fresh.pending, "before_restore" if kind == "before-restore" else "before_undo": before.name,
            "kept_as_today": kept, "people_kept_off": people_off, "answers_mark": answers_mark}


def _nobody_locked_out(current: Path, data_dir: Path) -> None:
    """Sign-in is this device's own, so a restore leaves it on; but it turns off when no owner in the list of people
    that came back has a password (decision 0369). The restore is done by now, so a fault here only waits for the next
    start, which looks again."""
    if not users_sign_in.is_on(data_dir):
        return
    try:
        conn = db.connect(current)
        try:
            users_sign_in.settle(conn, data_dir)
        finally:
            conn.close()
    except (sqlite3.Error, OSError):
        log.exception("Sign-in could not be checked after a restore; it is checked at the next start")


def _keep_todays_own(current: Path, staged: Path) -> None:
    """Put what crossed until now into the prepared copy (decision 0353), read while nothing else uses the records, so
    an older copy cannot make it look as if a helper read less. Everyone's password is today's too (decision 0367):
    an old copy never brings back an old password or takes away one set since. So are owners and groups (decision
    0375): an old copy never shows a list to somebody who cannot see it today."""
    reader = open_read_only(current)
    try:
        today, passwords = connections_crossed.everything(reader), users_password.rows(reader)
        sensitive_read = connections_crossed.sensitive_everything(reader)
        owned = users_owners.rows(reader)
    finally:
        reader.close()
    conn = db.connect(staged)
    try:
        connections_crossed.keep(conn, today, sensitive_read)
        users_password.put_rows(conn, passwords)
        users_owners.put_rows(conn, owned, KEPT_ACTOR)
    finally:
        conn.close()
    _flush(staged)
    if _journal_of(staged).exists():
        raise RestoreError("The prepared copy was not finished cleanly.")


def _check_current(current: Path, tracks: dict) -> dict | None:
    """Refuse when the records in use have a part this program does not know: they could not be put back.
    Returns their household ID and epoch (decision 0100), so the restored copy's epoch can go above it."""
    conn = open_read_only(current)
    try:
        unknown = sorted(t for t, steps in _applied(conn).items() if t not in tracks and steps)
        previous = sync.read_state(conn)
    finally:
        conn.close()
    if unknown:
        raise RestoreError(f"Your records in use include a part this copy of Dashboard Plus does not have "
                           f"({', '.join(unknown)}), so a restore could not be undone. {NOTHING_CHANGED}")
    return previous


def _stage(source: Path, staged: Path, data_dir: Path, loaded, tracks: dict, previous: dict | None = None,
           undo: bool = False, today: dict | None = None, registry: dict | None = None) -> tuple[int, int, int]:
    """Copy the backup into a new file and make that copy ready to use. The backup itself is only read.
    Its records keep their permanent IDs (a copy from before them gets new ones) and it starts a new epoch
    above the records in use (`previous`), so revisions from before the restore are never taken as now.
    With `today` (the answers in use, `_read_answers`), no yes taken back since comes back (decision 0307).
    A copy from before Who uses Dashboard Plus gets its first owner, and a person turned off today stays turned off
    (decision 0309). Returns how many answers were kept as today's, the last history line of the prepared copy and
    how many people were kept turned off."""
    kept = people_off = 0
    reader = open_read_only(source)
    try:
        in_use = db.store_for(startup.database_path(data_dir))  # encrypted records: the prepared copy stays in memory
        writer = in_use.prepared(staged).connect() if in_use else sqlite3.connect(staged)
        try:
            reader.backup(writer)
        finally:
            writer.close()
    finally:
        reader.close()
    db.keep_private(staged)
    conn = db.connect(staged)
    try:
        migrations.migrate(conn, {migrations.CORE_TRACK: tracks[migrations.CORE_TRACK]})
        for module in loaded:
            migrations.migrate(conn, {module.name: module.migrations})
        if migrations.plan(conn, tracks):
            raise RestoreError("This copy could not be brought up to date.")
        conn.execute("DELETE FROM core__settings WHERE key = ?", (db.MADE_AT,))  # true of the copy only (0327)
        startup.record_modules(conn, loaded)
        sync.after_restore(conn, loaded, previous, undo)
        users.ensure_owner(conn)  # a copy from before decision 0309 gets its first owner, as at start-up
        questions.upgrade_loaded(conn, loaded)  # a copy from before decision 0113 follows the same rule
        _turn_off_lost_helpers(conn, data_dir)
        every = registry if registry is not None else records.build_registry(loaded)
        helpers.settle_lists(conn, every)  # decision 0308
        connections_cleared.once(conn, every)  # a copy from before decision 0372 has its earlier ticks cleared here
        helpers.clear_yeses(conn)  # a copy cannot give back a helper's yes that was taken back since (decision 0305)
        if today is not None:
            kept = _keep_answers(conn, every, today)
            people_off = _keep_people_off(conn, today)
        mark = conn.execute("SELECT COALESCE(MAX(id), 0) FROM core__audit").fetchone()[0]
        if not db.integrity_ok(conn):
            raise RestoreError("The prepared copy failed its check.")
    finally:
        conn.close()
    _flush(staged)
    if _journal_of(staged).exists():
        raise RestoreError("The prepared copy was not finished cleanly.")
    return kept, mark, people_off


# ----- a yes taken back stays taken back (decision 0307) ---------------------------------------------------

def _pairing_key(consent: dict) -> str:
    """One pairing yes, as exactly as it was kept: the same yes in two copies has the same key."""
    return json.dumps([consent["pairing_id"], consent["agreed_at"], consent["rules"]], sort_keys=True)


def _answers(conn, registry) -> dict:
    """Every yes a data file holds, as names and choice words only: {"choices": each list's and detail's sharing
    answer, "pairings": the pairing yeses kept, "helpers": {key_id: its access, parts, off or on, and own yeses}}."""
    found = {}
    for row in conn.execute("SELECT * FROM core__helpers").fetchall():
        found[row["key_id"]] = {k: row[k] for k in row.keys() if k in HELPER_FIELDS or k.endswith(YES_SUFFIX)}
    return {"choices": sharing.current(conn, registry),
            "pairings": sorted(_pairing_key(c) for c in sync_consent.consents(conn)), "helpers": found,
            "users": users.states(conn),  # decision 0309: who is turned off
            "erase": erase.allowed(conn),  # decision 0335: whether Erase for good is switched on
            "marks": sorted(sensitive.marks(conn))}  # decision 0351: the details marked sensitive


def _changed_since(conn, mark: int) -> dict:
    """What history says changed after a restore's last line (`mark`): the sharing choices named, the helpers (by
    their number here) and whether any pairing yes changed. Undo of the restore holds these to today's answer."""
    keys, helper_ids, user_ids, pairings, erase_choice = set(), set(), set(), False, False
    for r in conn.execute("SELECT action, table_name, record_id, before, after FROM core__audit WHERE id > ?",
                          (mark,)).fetchall():
        if r["table_name"] == sharing.HISTORY:
            for side in (r["before"], r["after"]):
                try:
                    keys |= set(json.loads(side or "{}").get("choices", {}))
                except (ValueError, AttributeError):
                    keys.add("*")  # a line that cannot be read: hold every choice to today's (fails closed)
        elif r["table_name"] == "core__helpers":
            helper_ids.add(r["record_id"])
        elif r["table_name"] == sync_consent.TABLE:
            pairings = True
        elif r["table_name"] == users.TABLE:
            user_ids.add(r["record_id"])
        elif r["action"] == erase.CHOICE_ACTION:
            erase_choice = True
    return {"keys": sorted(keys), "helpers": sorted(helper_ids), "pairings": pairings, "users": sorted(user_ids),
            "erase": erase_choice, "marks": sorted(sensitive.marked_since(conn, mark))}


def _read_answers(path: Path, registry, mark: int | None = None) -> dict:
    """The answers in the records in use, read only. On Undo (`mark`), also what changed after the restore."""
    conn = open_read_only(path)
    try:
        found = _answers(conn, registry)
        if mark is not None:
            found["changed"] = _changed_since(conn, mark)
        return found
    finally:
        conn.close()


def _keep_answers(conn, registry, today: dict) -> int:
    """In the prepared copy, keep the stricter of its answer and today's for every list and detail (kept here or not
    answered yet beats shared), and leave out any pairing yes or helper access today's records do not hold. On Undo
    (`today["changed"]`), only what changed after the restore is held to today's. Returns how many were kept."""
    changed = today.get("changed")
    restored = sharing.current(conn, registry)
    if changed is None or "*" in changed["keys"]:
        keys = set(today["choices"])
    else:
        keys = set(changed["keys"]) & set(today["choices"])
    wanted = {k: today["choices"][k] for k in sorted(keys)
              if k in restored and sharing.loosens(k, today["choices"][k], restored[k])}
    if wanted:
        sharing.apply(conn, registry, wanted, actor=KEPT_ACTOR)
    kept = len(wanted)
    if not today["erase"] and erase.allowed(conn) and (changed is None or changed["erase"]):  # decision 0335
        erase.set_allowed(conn, "off", actor=KEPT_ACTOR)
        kept += 1
    if changed is None or changed["pairings"]:
        kept += _drop_pairings(conn, set(today["pairings"]))
    marks = {tuple(m) for m in today["marks"]}  # a detail marked sensitive stays marked (decision 0351)
    kept += sensitive.keep_marks(conn, marks if changed is None else marks & {tuple(m) for m in changed["marks"]},
                                 KEPT_ACTOR)
    watched = None if changed is None else {k for k, h in today["helpers"].items() if h["id"] in changed["helpers"]}
    return kept + _narrow_helpers(conn, today["helpers"], watched)


def _keep_people_off(conn, today: dict) -> int:
    """In the prepared copy, a person turned off in today's Who uses Dashboard Plus stays turned off (decision 0309):
    the stricter of the copy and today. On Undo, only people whose line changed after the restore are held."""
    changed = today.get("changed")
    found = today.get("users", {})
    watched = None if changed is None else {uid for uid, s in found.items() if s["id"] in changed.get("users", [])}
    return users.keep_turned_off(conn, found, watched, KEPT_ACTOR)


def _drop_pairings(conn, kept: set) -> int:
    """Remove the copy's pairing yeses that are not in today's records, each with a line in history."""
    gone = [c for c in sync_consent.consents(conn) if _pairing_key(c) not in kept]
    if not gone:
        return 0
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db.transaction(conn):
        for consent in gone:
            conn.execute(f"DELETE FROM {sync_consent.TABLE} WHERE id = ?", (consent["id"],))
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, 'sync_consent_not_restored', ?, ?, ?, NULL)",
                         (now, KEPT_ACTOR, sync_consent.TABLE, consent["id"], json.dumps(
                             {k: consent[k] for k in ("pairing_id", "name", "agreed_by", "agreed_at")}, sort_keys=True)))
    return len(gone)


def _narrow_helpers(conn, today: dict, watched: set | None) -> int:
    """A helper that is on in the copy keeps no more than today: off if today's records do not have it on, its parts
    only those it has today, Look only if that is what it has today, none of its own yeses that today lacks, and
    only the lists inside its parts that it has today as well (decision 0308; empty lists means every list).
    `watched` limits this to some helpers (by key_id) on Undo. Returns how many helpers changed."""
    yeses = [r[1] for r in conn.execute("PRAGMA table_info(core__helpers)") if r[1].endswith(YES_SUFFIX)]
    levels = list(helpers.ACCESS_LEVELS)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    changed = 0
    with db.transaction(conn):
        for row in conn.execute("SELECT * FROM core__helpers WHERE revoked_at IS NULL").fetchall():
            if watched is not None and row["key_id"] not in watched:
                continue
            now_row = today.get(row["key_id"])
            parts = sorted(set(json.loads(row["modules"])) & set(json.loads(now_row["modules"]))) if now_row else []
            if now_row is None or now_row["revoked_at"] is not None or not parts:
                conn.execute("UPDATE core__connections SET revoked_at = ? WHERE id = ?", (now, row["id"]))
                conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                             "VALUES (?, ?, 'helper_off', 'core__helpers', ?, NULL, NULL)", (now, KEPT_ACTOR, row["id"]))
                changed += 1
                continue
            new = {}
            if parts != sorted(json.loads(row["modules"])):
                new["modules"] = json.dumps(parts)
            access = min(row["access"], now_row["access"], key=lambda a: levels.index(a) if a in levels else -1)
            if access != row["access"]:
                new["access"] = access
            for column in yeses:
                if row[column] is not None and now_row.get(column) is None:
                    new[column] = None
            lists = _narrow_lists(row["lists"], now_row.get("lists"), parts)
            if lists != row["lists"]:
                new["lists"] = lists
                connections.write_lists(conn, row["id"], None if lists is None else json.loads(lists))
            if not new:
                continue
            columns = {c: v for c, v in new.items() if c != "lists"}
            if columns:
                conn.execute(f"UPDATE core__connections SET {', '.join(f'{c} = ?' for c in columns)} WHERE id = ?",
                             (*columns.values(), row["id"]))
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, ?, 'helper_narrowed', 'core__helpers', ?, ?, ?)",
                         (now, KEPT_ACTOR, row["id"],
                          json.dumps({c: (row[c] is not None if c in yeses else row[c]) for c in new}, sort_keys=True),
                          json.dumps({c: (v is not None if c in yeses else v) for c, v in new.items()},
                                     sort_keys=True)))
            changed += 1
    return changed


def _narrow_lists(copy: str | None, today: str | None, parts: list[str]) -> str | None:
    """The lists a restored helper keeps (decision 0308): those it has both in the copy and today, inside its parts.
    Empty (None) on one side means every list of its parts there, so the other side's lists are kept."""
    if copy is None and today is None:
        return None
    sides = [set(json.loads(side)) for side in (copy, today) if side is not None]
    kept = sorted(n for n in set.intersection(*sides) if n.partition("__")[0] in parts)
    return json.dumps(kept) if copy is None or kept != sorted(json.loads(copy)) else copy


def _turn_off_lost_helpers(conn, data_dir: Path) -> None:
    """A helper whose key is no longer kept (turned off, or made after another copy) is shown as off.
    Keys are never part of a backup, so a restore cannot bring one back (decision 0066)."""
    keys = helpers.known_key_ids(data_dir)
    lost = [r["id"] for r in conn.execute("SELECT id, key_id FROM core__helpers WHERE revoked_at IS NULL")
            if r["key_id"] not in keys]
    if not lost:
        return
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db.transaction(conn):
        for helper_id in lost:
            conn.execute("UPDATE core__connections SET revoked_at = ? WHERE id = ?", (now, helper_id))
            conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                         "VALUES (?, 'system', 'helper_off', 'core__helpers', ?, NULL, NULL)", (now, helper_id))


def _backup_current(current: Path, folder: Path, kind: str) -> Path:
    """A checked copy of the records in use, under a name not used before."""
    if not current.is_file():
        raise RestoreError("The data file in use could not be found.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target, number = folder / f"{kind}-{stamp}.db", 2
    while target.exists():
        target, number = folder / f"{kind}-{stamp}-{number}.db", number + 1
    conn = db.connect(current)
    try:
        return db.backup_to(conn, target)
    finally:
        conn.close()


def _swap(staged: Path, current: Path) -> None:
    """Put the prepared copy in place of the data file in one step (same folder, so the rename is atomic). Encrypted
    records are written encrypted, in one step too, before the ones in memory are replaced (decision 0376)."""
    prepared, in_use = db.store_for(staged), db.store_for(current)
    if (prepared is None) != (in_use is None):
        raise RestoreError(f"Encryption was turned on or off while the backup was being prepared. Try again. {NOTHING_CHANGED}")
    if in_use is not None:
        try:
            in_use.replace(prepared.contents())
        except encryption_store.NotSaved as error:
            raise RestoreError("The backup could not be written to the drive. Check that it is plugged in and has free "
                               "space, then try again.") from error
        _remove(staged)
        return
    if _journal_of(current).exists():
        raise RestoreError("The data file has an unfinished change waiting. Close and reopen Dashboard Plus, "
                           "then try again.")
    db.replace_file(staged, current)
    db.keep_private(current)
    _flush_folder(current.parent)


def _journal_of(path: Path) -> Path:
    return path.with_name(path.name + "-journal")


def _flush(path: Path) -> None:
    if db.store_for(path) is not None:
        return  # held in memory (decision 0376)
    with open(path, "rb+") as handle:
        db.fsync(handle.fileno())


def _flush_folder(folder: Path) -> None:
    """Make the rename itself reach the disk (Mac and Linux; Windows does not open folders this way)."""
    if os.name != "posix":
        return
    try:
        descriptor = os.open(folder, os.O_RDONLY)
    except OSError:
        return
    try:
        db.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _remove(path: Path) -> None:
    prepared = db.store_for(path)
    if prepared is not None:
        db.set_store(path, None)
        prepared.close()
    for leftover in (path, _journal_of(path)):
        try:
            leftover.unlink(missing_ok=True)
        except OSError:
            log.warning("Could not remove the unused restore file %s", leftover.name)
