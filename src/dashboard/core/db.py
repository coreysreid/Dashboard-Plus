"""Open the SQLite database with settings that are safe on USB drives."""
from __future__ import annotations

import json
import os
import secrets
import sqlite3
import sys
import threading
import time
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from dashboard.errors import PlainError

BUSY_TIMEOUT_MS = 5000
MADE_AT = "backups.made_at"  # kept only inside a backup copy: when it was made (decision 0327)
ENCRYPTED = b"Dashboard Plus encrypted 1\n"  # how an encrypted data file or backup begins (decision 0376)


class DatabaseError(PlainError):
    """The database could not be opened or used safely."""


class LockedError(DatabaseError):
    """The records are encrypted and nobody has typed the password since Dashboard Plus opened or was locked (0376)."""

    def __init__(self) -> None:
        super().__init__("Your records are locked. Type the password to open them.")


# Encrypted data files that are open now (decision 0376), by full path: each is an encryption_store.Store, which keeps
# the records in memory and writes only the encrypted file. Everything that opens a data file by path goes through here.
_open_stores: dict[str, object] = {}


def _file_key(path: Path) -> str:
    """One text for one file however it is spelled: the full path, with capital letters ignored on Windows and Mac (their
    drives treat "Dashboard.db" and "dashboard.db" as one file) and letters with accents written one way (a Mac may hand
    back a folder name in the other form), so a lock or an open encrypted file is never missed by a different spelling."""
    key = unicodedata.normalize("NFC", os.path.normcase(str(Path(path).resolve())))
    return key.casefold() if sys.platform in ("win32", "darwin") else key


def replace_file(source: Path, target: Path) -> None:
    """Put `source` in place of `target` in one step. On Windows a virus scanner or the search indexer can hold the old
    file for a moment and the swap is refused with PermissionError: it is tried again a few times, then the error stays."""
    for wait in (.05, .1, .2, .4, .8, None):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def fsync(descriptor: int) -> None:
    """Make a written file reach the drive. On a Mac `os.fsync` only hands it to the drive's own cache, which a pulled
    USB stick loses, so a Mac asks the drive to write it out (F_FULLFSYNC); a drive that refuses gets the ordinary flush."""
    if sys.platform == "darwin":
        try:
            import fcntl
            fcntl.fcntl(descriptor, fcntl.F_FULLFSYNC)
            return
        except (OSError, AttributeError, ImportError):
            pass
    os.fsync(descriptor)


def store_for(path: Path):
    """The open encrypted store for this data file, or None (not encrypted, or locked)."""
    return _open_stores.get(_file_key(path)) if _open_stores else None


def open_stores() -> list:
    return list(_open_stores.values())


def set_store(path: Path, store) -> None:
    """Records of this data file are now read and written through `store`, or, with None, from the file itself."""
    if store is None:
        _open_stores.pop(_file_key(path), None)
    else:
        _open_stores[_file_key(path)] = store


def is_encrypted(path: Path) -> bool:
    """Whether this file begins as an encrypted data file or backup of ours."""
    try:
        with open(path, "rb") as handle:
            return handle.read(len(ENCRYPTED)) == ENCRYPTED
    except OSError:
        return False


def keep_private(*paths: Path) -> None:
    """On Mac and Linux, let only this computer account read the household's files: folders 0700,
    files 0600. Another account on a shared computer could otherwise read medical details or the
    session key (security review, decision 0055). Windows keeps each user's files private already."""
    if os.name != "posix":
        return
    for path in paths:
        try:
            path = Path(path)
            if path.is_dir():
                path.chmod(0o700)
            elif path.exists():
                path.chmod(0o600)
        except OSError:
            pass  # a drive that doesn't keep permissions (such as a FAT USB stick) is left as it is


DAMAGED_FILE = ("The data file ({name}) is damaged, so it was not opened and nothing was changed. {copies}")
USE_A_COPY = ("Close Dashboard Plus, keep the damaged file somewhere safe (rename it, never delete it), then copy your "
              "newest backup from the 'backups' folder into the data folder and name the copy {name}. Or ask whoever "
              "helps you with your computer.")


def _newest_copy(path: Path) -> str:
    """The sentence that points to the newest backup beside this data file, or one that says there is none."""
    try:
        found = sorted((p for p in (Path(path).parent / "backups").glob("*.db") if p.stat().st_size),
                       key=lambda p: p.stat().st_mtime)
    except OSError:
        found = []
    if not found:
        return "No backup copies were found beside it. If you have a copy of your records elsewhere, put it back here."
    return USE_A_COPY.format(name=Path(path).name) + f" The newest copy is {found[-1].name}."


def explain(error: BaseException, path: Path) -> DatabaseError:
    """Say in plain words what went wrong with the data file and what to do, for an error from the file or the drive. The
    words never name the database program or show how the error was raised, and never say a record was lost."""
    path = Path(path)
    text = str(error).lower()
    code = getattr(error, "errno", None)
    if isinstance(error, DatabaseError):
        return error
    if "locked" in text or "busy" in text:
        return DatabaseError("The data file is in use by another program, such as a second copy of Dashboard Plus or a "
                             "program that syncs or scans the folder. Close it, wait a moment and try again. Nothing was "
                             "changed.")
    if code == 28 or "full" in text:
        return DatabaseError("The drive is full, so this could not be saved. Free some space (empty the bin, or move "
                             "something else off the drive) and try again. Your earlier records were not changed.")
    if isinstance(error, PermissionError) or code in (1, 13, 30) or "readonly" in text or "read-only" in text \
            or "read only" in text:
        return DatabaseError("The data folder cannot be written to. It may be read-only, locked, or belong to another "
                             "account. Check the drive's lock switch, or move the data folder somewhere you can save to. "
                             "Nothing was changed.")
    if isinstance(error, FileNotFoundError) or "unable to open" in text or code in (2, 5, 19, 121):
        return DatabaseError(f"The data file could not be opened ({path.name}). Is the drive still plugged in? Plug it in "
                             "and open Dashboard Plus again. Nothing was changed.")
    if "i/o" in text or "disk" in text and "image" not in text:
        return DatabaseError("The drive stopped answering while the records were being read or saved. Check that it is "
                             "plugged in, then open Dashboard Plus again. Nothing was changed.")
    if isinstance(error, (sqlite3.DatabaseError, UnicodeError)):
        return DatabaseError(DAMAGED_FILE.format(name=path.name, copies=_newest_copy(path)))
    return DatabaseError("The records could not be read or saved. Nothing was changed. Check the drive and try again.")


def check_before_opening(path: Path) -> None:
    """Refuse, in plain words and without changing anything, to start on something that is not a data file: a folder where the
    file should be, or an empty file (an empty file is a data file that was cut short, and starting new on it would hide the
    household's backups) while backups exist. A missing file is a new household and is allowed."""
    path = Path(path)
    if path.is_dir():
        raise DatabaseError(f"There is a folder named {path.name} where the data file should be. Rename or remove that "
                            "folder (it is not your records), then open Dashboard Plus again.")
    try:
        empty = path.is_file() and path.stat().st_size == 0
    except OSError:
        return
    if empty and (Path(path).parent / "backups").is_dir() and "No backup copies" not in _newest_copy(path):
        raise DatabaseError(f"The data file ({path.name}) is empty, which usually means it was cut short when a drive was "
                            f"unplugged or the computer stopped. It was left as it is. {_newest_copy(path)}")


def connect(path: Path) -> sqlite3.Connection:
    """Open the database file with the removable-drive settings from decision 0009.

    - journal_mode=DELETE: no extra side files that WAL mode keeps open.
    - synchronous=FULL: every change is on disk before we say it is saved.
    - foreign_keys=ON: links between records cannot point at nothing.
    The connection uses explicit transactions (see `transaction`).
    """
    path = Path(path)
    store = store_for(path)
    if store is not None:
        return store.connect()
    if is_encrypted(path):
        raise LockedError()
    path.parent.mkdir(parents=True, exist_ok=True)
    keep_private(path.parent)
    try:
        conn = sqlite3.connect(path, isolation_level=None, timeout=BUSY_TIMEOUT_MS / 1000)
    except sqlite3.Error as error:
        raise DatabaseError(f"The data file could not be opened ({path.name}). Is the drive still plugged in?") from error
    conn.row_factory = sqlite3.Row
    keep_private(path)
    try:
        mode = conn.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        if str(mode).lower() != "delete":
            raise DatabaseError("The data file could not be set up safely for this drive.")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA fullfsync=ON")  # a Mac's drive cache is emptied too (no effect elsewhere)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    except Exception:
        conn.close()
        raise
    return conn


# The operation each open transaction belongs to, by connection: every record change made inside one
# transaction shares one operation ID in the change log (decision 0100). Removed when the transaction ends.
_operations: dict[int, str] = {}


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Run a block of changes all together or not at all, as one operation."""
    conn.execute("BEGIN IMMEDIATE")
    with operation(conn):
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")


@contextmanager
def operation(conn: sqlite3.Connection) -> Iterator[str]:
    """Mark the transaction already begun on `conn` as one operation with a fresh random ID."""
    key = id(conn)
    _operations[key] = secrets.token_hex(16)
    try:
        yield _operations[key]
    finally:
        _operations.pop(key, None)


def current_operation(conn: sqlite3.Connection) -> str | None:
    """The ID of the operation the open transaction on `conn` belongs to, or None outside one."""
    return _operations.get(id(conn)) if conn.in_transaction else None


# Reads kept for the rest of one page (decision 0199), by connection: the page's own connection is
# registered while it answers a GET, and forgotten when it closes. A kept read is used again only while
# nothing has changed through that connection since it was read (`total_changes` is unchanged), so a page
# that saves something reads afresh. Connections that are not registered always read from the file.
_kept_reads: dict[int, tuple[sqlite3.Connection, dict]] = {}


def keep_reads(conn: sqlite3.Connection) -> None:
    """Let repeated reads on this connection be answered once, until `forget_reads` (decision 0199)."""
    _kept_reads[id(conn)] = (conn, {})


def forget_reads(conn: sqlite3.Connection) -> None:
    """Stop keeping reads for this connection and drop the ones kept."""
    _kept_reads.pop(id(conn), None)


def keeps_reads(conn: sqlite3.Connection) -> bool:
    """True while this connection keeps reads for one page (so reading ahead in one go saves questions)."""
    held = _kept_reads.get(id(conn))
    return held is not None and held[0] is conn


def kept_read(conn: sqlite3.Connection, key, read):
    """`read()`, or the value it gave earlier on this page if the connection keeps reads and nothing has
    changed since. The value must not be changed by the caller (keep rows as sqlite3.Row or text)."""
    held = _kept_reads.get(id(conn))
    if held is None or held[0] is not conn:
        return read()
    kept, stamp = held[1], conn.total_changes
    found = kept.get(key)
    if found is not None and found[0] == stamp:
        return found[1]
    value = read()
    kept[key] = (stamp, value)
    return value


def kept_rows(conn: sqlite3.Connection, sql: str, params=()) -> tuple:
    """Every row of a read, as a tuple of rows, read once per page where the connection keeps reads. Rows cannot
    be changed, so a caller that builds dicts from them gets fresh ones each time."""
    params = tuple(params)
    return kept_read(conn, ("rows", sql, params), lambda: tuple(conn.execute(sql, params).fetchall()))


def row_by_id(conn: sqlite3.Connection, table: str, record_id) -> sqlite3.Row | None:
    """`SELECT * FROM table WHERE id = ?`, read once per page where the connection keeps reads."""
    return kept_read(conn, ("row", table, record_id),
                     lambda: conn.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone())


def prime_rows(conn: sqlite3.Connection, table: str, record_ids) -> None:
    """Read many records of one table in one go, so the `row_by_id` reads a page then makes for each of them are
    already answered (a calendar naming forty routines asks once, not forty times). Does nothing where the
    connection does not keep reads."""
    held = _kept_reads.get(id(conn))
    if held is None or held[0] is not conn:
        return
    wanted = sorted({int(r) for r in record_ids if r is not None} - {k[2] for k in held[1] if k[:2] == ("row", table)})
    if not wanted:
        return
    found = {r["id"]: r for r in conn.execute(f"SELECT * FROM {table} WHERE id IN (SELECT value FROM json_each(?))",
                                              (json.dumps(wanted),))}
    stamp = conn.total_changes
    for record_id in wanted:
        held[1][("row", table, record_id)] = (stamp, found.get(record_id))


def split_statements(sql: str) -> list[str]:
    """Split SQL text into complete statements (triggers with inner ';' stay whole)."""
    statements: list[str] = []
    buffer = ""
    for part in sql.split(";"):
        buffer += part + ";"
        if sqlite3.complete_statement(buffer):
            text = buffer.strip()
            if text.strip(";").strip() and not _only_comments(text):
                statements.append(text)
            buffer = ""
    if buffer.strip(";").strip() and not _only_comments(buffer):
        raise DatabaseError("A migration ends with an incomplete statement.")
    return statements


def _only_comments(text: str) -> bool:
    lines = [line.strip() for line in text.strip().rstrip(";").splitlines()]
    return all(not line or line.startswith("--") for line in lines)


def integrity_ok(conn: sqlite3.Connection) -> bool:
    """True if SQLite's own consistency check finds no damage."""
    return conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def backup_to(conn: sqlite3.Connection, destination: Path) -> Path:
    """Copy the whole database safely, even while it is open, and check the copy.

    The copy is written under a temporary name and only renamed into place once it passes its
    check, so a failed or interrupted backup never leaves a file that looks like a good one. The time it
    was made is written inside the new copy (never in the records in use), so it survives a move to another
    computer (decision 0327). A copy of encrypted records is encrypted too, with nothing plain on the way (0376)."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    keep_private(destination.parent)
    if getattr(conn, "store", None) is not None:
        return conn.store.back_up(conn, destination)
    partial = destination.with_name(destination.name + ".partial")
    target = sqlite3.connect(partial)
    keep_private(partial)
    try:
        target.execute("PRAGMA fullfsync=ON")  # as in connect(): reaches the drive on a Mac
        conn.backup(target)
        keep_made_time(target)
        ok = integrity_ok(target)
    except BaseException:
        target.close()
        partial.unlink(missing_ok=True)
        raise
    target.close()
    if not ok:
        partial.unlink(missing_ok=True)
        raise DatabaseError("A backup copy failed its check and was not kept.")
    replace_file(partial, destination)
    return destination


def made_now() -> str:
    """The time as a backup keeps it."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def keep_made_time(copy: sqlite3.Connection) -> None:
    """Write when a copy was made inside it. A data file from before settings existed has nowhere to keep it."""
    if not copy.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'core__settings'").fetchone():
        return
    now = made_now()
    copy.execute("INSERT OR REPLACE INTO core__settings (key, value, updated_at) VALUES (?, ?, ?)",
                 (MADE_AT, json.dumps(now), now))
    copy.commit()


class Gate:
    """Lets any number of pages use one data file at once, or a restore hold it alone (decision 0079).

    Pages enter as "shared" and leave when they close their connection. `alone` stops new pages from
    entering, waits until every open connection is closed, and holds the file until the block ends."""

    def __init__(self):
        self._lock = threading.Condition()
        self._users = 0
        self._held = False

    def enter(self, timeout: float = 60.0) -> None:
        with self._lock:
            if not self._lock.wait_for(lambda: not self._held, timeout):
                raise DatabaseError("The dashboard is busy putting back a backup. Try again in a moment.")
            self._users += 1

    def leave(self) -> None:
        with self._lock:
            self._users = max(0, self._users - 1)
            self._lock.notify_all()

    @contextmanager
    def shared(self, timeout: float = 120.0) -> Iterator[None]:
        self.enter(timeout)
        try:
            yield
        finally:
            self.leave()

    @contextmanager
    def alone(self, timeout: float = 30.0) -> Iterator[None]:
        with self._lock:
            if not self._lock.wait_for(lambda: not self._held, timeout):
                raise DatabaseError("Another change to the whole data file is still running.")
            self._held = True
            if not self._lock.wait_for(lambda: self._users == 0, timeout):
                self._held = False
                self._lock.notify_all()
                raise DatabaseError("The data file is still in use by another page.")
        try:
            yield
        finally:
            with self._lock:
                self._held = False
                self._lock.notify_all()


_gates: dict[str, Gate] = {}
_gates_lock = threading.Lock()


def gate(path: Path) -> Gate:
    """The one gate for a data file in this program, found by its full path."""
    key = _file_key(path)
    with _gates_lock:
        return _gates.setdefault(key, Gate())
