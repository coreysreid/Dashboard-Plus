"""Encrypted records while they are open (decision 0376): kept in memory only, the whole encrypted file written again after every saved change, and turning encryption on, off, a new password and the household's earlier backups."""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import sqlite3
import threading
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from dashboard.core import backups, db, encryption, settings
from dashboard.core.encryption import Damaged, EncryptionError, WrongKeys  # noqa: F401  (used by callers)

log = logging.getLogger("dashboard.encryption")

HISTORY = "core__encryption"  # history lines are kept in core__audit under this name, record_id 0
IDLE_SETTING = "encryption.idle_minutes"
IDLE_CHOICES = (0, 10, 30, 60, 240)  # minutes without use before the records lock by themselves; 0 is never
LEAST_SQLITE = (3, 36, 0)  # the first with a memory database that several connections can share safely
WAIT_SECONDS = 30.0
READS = re.compile(r"\s*(SELECT|EXPLAIN|BEGIN|SAVEPOINT|ROLLBACK)\b", re.IGNORECASE)
NEW = ".new"  # beside the data file while it is written; never seen by a household unless the program was stopped then
PLAIN_START = b"SQLite format 3\x00"

NOT_SAVED = ("Your last change could not be saved to the drive. Check that it is plugged in and has free space. The change "
             "is still open here: Dashboard Plus tries to save it again with your next change and when you close it.")
CHANGED_ELSEWHERE = ("The data file was changed by something else while it was open here, such as a second copy of Dashboard "
                     "Plus or a program that syncs files. To keep both, nothing was written over it. Close Dashboard Plus: "
                     "a backup of what is open here is made as it closes.")
TOO_OLD = ("The Python on this computer is too old to encrypt your records. Nothing was changed. Install the newest Python, then "
           "try again.")
IN_USE = "Another page is still using your records. Wait a moment and try again. Nothing was changed."
ALREADY_ON = "Your records are encrypted already. Nothing was changed."
NOT_ON = "Your records are not encrypted. Nothing was changed."


class NotSaved(db.DatabaseError):
    """A change is in memory but not on the drive yet."""


class StoreConnection(sqlite3.Connection):
    """An ordinary connection to the records in memory that sees to it that each saved change also reaches the file
    before the program goes on, as SQLite itself does for a file that is not encrypted."""
    store: "Store | None" = None
    wrote = False  # whether anything but a read was asked of this connection

    def _reached_the_file(self) -> None:
        self.wrote = True
        if self.store is not None and not self.in_transaction:
            self.store.save()

    def execute(self, sql, *args):
        found = super().execute(sql, *args)
        if not READS.match(sql):
            self._reached_the_file()
        return found

    def executemany(self, *args):
        found = super().executemany(*args)
        self._reached_the_file()
        return found

    def executescript(self, *args):
        found = super().executescript(*args)
        self._reached_the_file()
        return found

    def commit(self) -> None:
        super().commit()
        self._reached_the_file()

    def close(self) -> None:
        super().close()
        store, self.store = self.store, None
        if store is not None and (self.wrote or store.unsaved):
            try:
                store.save()  # normally nothing is left to do
            except db.DatabaseError as error:
                log.error("A change waits to be saved: %s", type(error).__name__)


class Store:
    """The records of one data file, open. SQLite's own shared memory database holds them, with the same locks between
    connections as a file, and one connection of ours is kept open so it lasts. With `on_disk` False it is a prepared
    copy (a restore's), which is never written anywhere."""

    def __init__(self, path: Path, lock: encryption.Lock, key: bytes, secret: bytes, records: bytes,
                 on_disk: bool = True) -> None:
        if sqlite3.sqlite_version_info < LEAST_SQLITE:
            raise EncryptionError(TOO_OLD)
        self.path, self.lock, self.on_disk = Path(path), lock, on_disk
        self._key, self._secret = key, secret
        self._guard = threading.RLock()
        self._holding = False
        self.unsaved = False  # True while a change is in memory and not on the drive
        self._written: str | None = None  # the nonce of the file as we last wrote or read it
        self._load(records)

    # ----- memory ---------------------------------------------------------------------------------------------

    def _load(self, records: bytes) -> None:
        name = f"file:/dashboard-{secrets.token_hex(8)}?vfs=memdb"
        keeper = sqlite3.connect(name, uri=True, isolation_level=None, check_same_thread=False)
        try:
            keeper.execute("PRAGMA temp_store=MEMORY")
            if records:
                with closing(open_records(records)) as source:
                    source.backup(keeper)
            version = keeper.execute("PRAGMA data_version").fetchone()[0]
        except BaseException:
            keeper.close()
            raise
        keeper.execute("PRAGMA busy_timeout=15000")
        self._name, self._keeper, self._version = name, keeper, version

    def connect(self) -> StoreConnection:
        """A connection for one page or task, set up as db.connect sets one up. Its rollback notes, and anything
        SQLite would put in a temporary file, stay in memory."""
        conn = sqlite3.connect(self._name, uri=True, isolation_level=None, timeout=15, factory=StoreConnection)
        conn.row_factory = sqlite3.Row
        for setting in ("temp_store=MEMORY", "foreign_keys=ON", "busy_timeout=15000"):
            conn.execute(f"PRAGMA {setting}")
        conn.store = self
        return conn

    def contents(self) -> bytes:
        """The records as one plain database file, in memory, from one moment."""
        return self._read()[1]

    def _read(self) -> tuple[int, bytes]:
        self._keeper.execute("BEGIN")
        try:
            self._keeper.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
            version = self._keeper.execute("PRAGMA data_version").fetchone()[0]
            return version, self._keeper.serialize()
        finally:
            self._keeper.execute("COMMIT")

    # ----- the file -------------------------------------------------------------------------------------------

    def save(self, force: bool = False) -> bool:
        """Write the encrypted file if anything was saved since it was last written. Returns whether it wrote."""
        with self._guard:
            if not self.on_disk or self._holding or self._keeper is None:
                return False
            try:
                if not force and self._keeper.execute("PRAGMA data_version").fetchone()[0] == self._version:
                    return False
                self.unsaved = True
                version, records = self._read()
            except sqlite3.OperationalError as error:  # another change held the records for longer than we wait
                self.unsaved = True
                raise NotSaved(NOT_SAVED) from error
            self._write(encryption.seal(self.lock, self._key, records))
            self._version, self.unsaved = version, False
            return True

    def _write(self, data: bytes) -> None:
        there = self._nonce_there()
        if there is not None and self._written is not None and there != self._written:
            log.error("The data file was changed by something else and was not written over")
            raise NotSaved(CHANGED_ELSEWHERE)
        try:
            encryption.write_whole(self.path, data, NEW)
        except OSError as error:
            log.error("The encrypted data file could not be written (%s)", type(error).__name__)
            raise NotSaved(NOT_SAVED) from error
        self._written = encryption.parse_head(data[:len(encryption.MAGIC) + 4 + encryption.MOST_HEAD]).nonce

    def _nonce_there(self) -> str | None:
        try:
            head = encryption.read_head(self.path)
        except EncryptionError:
            return "not ours"
        return head.nonce if head else ("not ours" if self.path.exists() else None)

    @contextmanager
    def one_step(self) -> Iterator[None]:
        """Many changes written once at the end, such as bringing the records up to date: if the program stops part
        way, the file is as it was before the first of them."""
        with self._guard:
            self._holding = True
        try:
            yield
        finally:
            self._holding = False
        self.save()

    def replace(self, records: bytes) -> None:
        """Other records in place of these (a restore). The file is written first: if that fails, nothing changed."""
        with self._guard:
            self._write(encryption.seal(self.lock, self._key, records))
            old, self.unsaved = self._keeper, False
            self._load(records)
            old.close()

    def close(self) -> None:
        """Drop the records from memory. Whatever could not be saved is lost, so `save` comes first."""
        with self._guard:
            keeper, self._keeper = self._keeper, None
            if keeper is not None:
                keeper.close()

    # ----- keys -----------------------------------------------------------------------------------------------

    def check(self, password: str) -> bytes:
        """The Secret Key, once the password has been checked; WrongKeys otherwise."""
        if not secrets.compare_digest(encryption.open_lock(self.lock, password, self._secret), self._key):
            raise WrongKeys(encryption.WRONG)
        return self._secret

    def opens(self, head: encryption.Head) -> bool:
        return head.lock.id == self.lock.id

    def new_password(self, password: str) -> None:
        """The same data key, wrapped by the new password and the same Secret Key; then the file is written."""
        with self._guard:
            old = self.lock
            self.lock, _ = encryption.make_lock(password, self._secret, self._key, old.id)
            try:
                self.save(force=True)
            except BaseException:
                self.lock = old
                raise

    def prepared(self, path: Path) -> "Store":
        """An empty copy in memory beside this one, for a restore to get ready, found by `path` as if it were a file."""
        store = Store(path, self.lock, self._key, self._secret, b"", on_disk=False)
        db.set_store(path, store)
        return store

    def back_up(self, conn: sqlite3.Connection, destination: Path) -> Path:
        """An encrypted copy of what `conn` reads, checked before it takes its name (see db.backup_to)."""
        with closing(sqlite3.connect(":memory:")) as copy:
            conn.backup(copy)
            db.keep_made_time(copy)
            if not db.integrity_ok(copy):
                raise db.DatabaseError("A backup copy failed its check and was not kept.")
            records = copy.serialize()
        self.write_copy(Path(destination), records, db.made_now())
        return Path(destination)

    def write_copy(self, destination: Path, records: bytes, made: str | None) -> None:
        data = encryption.seal(self.lock, self._key, records, made)
        if encryption.unseal(data, self._key) != records:
            raise db.DatabaseError("A backup copy failed its check and was not kept.")
        encryption.write_whole(destination, data, ".partial")


def open_records(records: bytes) -> sqlite3.Connection:
    """A plain database file's bytes opened in memory, on their own."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.deserialize(records)
        conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
    except BaseException:
        conn.close()
        raise
    conn.row_factory = sqlite3.Row
    return conn


# ----- opening and locking ----------------------------------------------------------------------------------------

def _data_file(data_dir: Path) -> Path:
    return Path(data_dir) / "dashboard.db"


def head_of(data_dir: Path) -> encryption.Head | None:
    """What the encrypted data file says in the open, or None when the records are not encrypted. On a drive that lost
    power as the new file took the old one's place, the file may stand under its other name only."""
    path = _data_file(data_dir)
    found = encryption.read_head(path)
    if found is None and not path.exists():
        found = encryption.read_head(path.with_name(path.name + NEW))
    return found


def is_on(data_dir: Path | None) -> bool:
    """Whether this data folder's records are encrypted, open or locked."""
    if data_dir is None:
        return False
    path = _data_file(data_dir)
    return (db.store_for(path) is not None or db.is_encrypted(path)
            or (not path.exists() and db.is_encrypted(path.with_name(path.name + NEW))))


def settle(data_dir: Path) -> None:
    """Before the records are opened: finish or clear away a turn on or off that was cut short. An encrypted data file
    is looked at by `unlock`, which can tell a whole file from a damaged one."""
    path = _data_file(data_dir)
    fresh = path.with_name(path.name + NEW)
    if not fresh.exists() or db.is_encrypted(path):
        return
    if path.exists():
        fresh.unlink()  # turning it on had not finished, so the records are still the ordinary file
    elif _starts_plain(fresh):  # turning it off had, except for the last rename
        with closing(sqlite3.connect(fresh)) as conn:
            whole = db.integrity_ok(conn)
        if whole:
            db.replace_file(fresh, path)


def is_locked(data_dir: Path) -> bool:
    return is_on(data_dir) and db.store_for(_data_file(data_dir)) is None


def unlock(data_dir: Path, password: str, secret: bytes) -> Store:
    """Open the records in memory. WrongKeys or Damaged leaves everything as it was."""
    path = _data_file(data_dir)
    if db.store_for(path) is not None:
        return db.store_for(path)
    fresh = path.with_name(path.name + NEW)
    problem: Exception = EncryptionError(NOT_ON)
    for candidate in (path, fresh):  # the second only when the first is missing or damaged
        try:
            head = encryption.read_head(candidate)
            if head is None:
                continue
            key = encryption.open_lock(head.lock, password, secret)
            data = candidate.read_bytes()
            store = Store(path, head.lock, key, secret, encryption.unseal(data, key))
        except WrongKeys:
            raise
        except sqlite3.DatabaseError:
            problem = Damaged(encryption.DAMAGED)
            continue
        except EncryptionError as error:
            problem = error
            continue
        if candidate == fresh:
            log.warning("The data file was missing or damaged; the copy that was being written is used")
            if path.exists():
                db.replace_file(path, path.with_name(f"dashboard-damaged-{secrets.token_hex(3)}.db"))  # kept, never deleted
            db.replace_file(fresh, path)
        else:
            fresh.unlink(missing_ok=True)  # half written when the program was stopped: that change was never "saved"
        store._written = head.nonce
        db.set_store(path, store)
        return store
    raise problem


def lock(data_dir: Path, wait: float = WAIT_SECONDS) -> bool:
    """Save, then drop the records and the keys from memory. If saving fails they stay open, so nothing is lost."""
    path = _data_file(data_dir)
    store = db.store_for(path)
    if store is None:
        return False
    with db.gate(path).alone(wait):
        store.save()
        db.set_store(path, None)
        store.close()
    _typed_keys.clear()
    return True


def close(data_dir: Path) -> bool:
    """The program is stopping: save, and drop everything whatever happens. False when the last change is not in the
    data file."""
    path = _data_file(data_dir)
    store, saved = db.store_for(path), True
    if store is not None:
        try:
            store.save()
        except db.DatabaseError:
            saved = False
        db.set_store(path, None)
        store.close()
    _typed_keys.clear()
    return saved


# ----- on, off and a new password ---------------------------------------------------------------------------------

def note(conn: sqlite3.Connection, action: str, **after) -> None:
    """A line in history: what was done, with counts at most; never a key or a password."""
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, 'person', ?, ?, 0, NULL, ?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"), action, HISTORY,
                  json.dumps(after, sort_keys=True)))


def history(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT at, actor, action FROM core__audit WHERE table_name = ? "
                                          "ORDER BY id DESC LIMIT ?", (HISTORY, limit))]


@dataclass
class Made:
    """Keys made for turning encryption on, held in memory while the Emergency Kit is printed. Not the password."""
    lock: encryption.Lock
    key: bytes
    secret: bytes
    at: datetime


def make_keys(password: str) -> Made:
    """A fresh Secret Key and data key, tried once with the password before anybody relies on them."""
    secret = encryption.new_secret()
    lock_, key = encryption.make_lock(password, secret)
    if encryption.open_lock(lock_, password, encryption.read_secret(encryption.show_secret(secret))) != key:
        raise EncryptionError("The new keys failed their check. Nothing was changed.")
    return Made(lock_, key, secret, datetime.now(timezone.utc))


def turn_on(data_dir: Path, made: Made) -> Store:
    """Encrypt the data file: the encrypted one is checked first and takes the plain one's place in one step. The
    caller closes its own connection first."""
    path = _data_file(data_dir)
    if is_on(data_dir):
        raise EncryptionError(ALREADY_ON)
    lock_, key = made.lock, made.key
    with _alone(path):
        if path.with_name(path.name + "-journal").exists():
            raise EncryptionError("The data file has an unfinished change waiting. Close and open Dashboard Plus, then "
                                  "try again. Nothing was changed.")
        with closing(db.connect(path)) as conn, closing(sqlite3.connect(":memory:")) as copy:
            conn.backup(copy)
            if not db.integrity_ok(copy):
                raise EncryptionError("The data file did not pass its check, so it was not encrypted. Nothing was changed.")
            records = copy.serialize()
        store = Store(path, lock_, key, made.secret, records)
        try:
            data = encryption.seal(lock_, key, records)
            if encryption.unseal(data, key) != records:
                raise EncryptionError("The encrypted copy failed its check. Nothing was changed.")
            _put(path, data)
        except BaseException:
            store.close()
            raise
        store._written = encryption.read_head(path).nonce
        db.set_store(path, store)
    for left in [*Path(data_dir).glob("restore-staging-*"), *(Path(data_dir) / "backups").glob("*.partial")]:
        left.unlink(missing_ok=True)  # unfinished copies from a time the program was stopped, never used again
    with closing(db.connect(path)) as conn:
        note(conn, "encryption_on")
    log.info("Encryption was turned on")
    return store


def turn_off(data_dir: Path, password: str) -> Store:
    """Write the records back as an ordinary data file. Returns the closed store, whose keys still open its backups."""
    path = _data_file(data_dir)
    store = db.store_for(path)
    if store is None:
        raise EncryptionError(NOT_ON)
    store.check(password)
    with _alone(path):
        _put(path, store.contents())
        db.set_store(path, None)
        store.close()
    with closing(db.connect(path)) as conn:
        note(conn, "encryption_off")
    _typed_keys.clear()
    log.info("Encryption was turned off")
    return store


@contextmanager
def _alone(path: Path) -> Iterator[None]:
    with ExitStack() as held:
        try:
            held.enter_context(db.gate(path).alone(WAIT_SECONDS))
        except db.DatabaseError as error:
            raise EncryptionError(IN_USE) from error
        yield


def _put(path: Path, data: bytes) -> None:
    try:
        encryption.write_whole(path, data, NEW)
    except OSError as error:
        path.with_name(path.name + NEW).unlink(missing_ok=True)
        raise EncryptionError("The data file could not be written. Check that the drive is plugged in and has free space, "
                              "then try again. Nothing was changed.") from error


def idle_minutes(conn: sqlite3.Connection) -> int:
    found = settings.get(conn, IDLE_SETTING, 0)
    return found if type(found) is int and found in IDLE_CHOICES else 0


# ----- backups ----------------------------------------------------------------------------------------------------

_typed_keys: dict[str, bytes] = {}  # data keys of backups opened by typing their own password and Secret Key, until a lock


def _key_for(head: encryption.Head) -> bytes | None:
    for store in db.open_stores():
        if store.opens(head):
            return store._key
    return _typed_keys.get(head.lock.id)


def can_open(path: Path) -> bool:
    """Whether the keys in use now, or typed since, are the ones for this encrypted copy."""
    head = encryption.read_head(path)
    return head is not None and _key_for(head) is not None


def open_copy(path: Path) -> sqlite3.Connection:
    """An encrypted backup opened in memory. The file itself is only read."""
    head = encryption.read_head(path)
    key = _key_for(head) if head else None
    if key is None:
        raise WrongKeys(encryption.WRONG)
    return open_records(encryption.unseal(Path(path).read_bytes(), key))


def type_keys(path: Path, password: str, secret: bytes) -> None:
    """Open a copy from another computer, or from before encryption was turned off, with its own keys."""
    head = encryption.read_head(path)
    if head is None:
        raise Damaged(encryption.DAMAGED)
    _typed_keys[head.lock.id] = encryption.open_lock(head.lock, password, secret)


def copies(folders) -> list[Path]:
    """Every backup in these folders, those with a name a computer changed included."""
    from dashboard.core import restore
    found = []
    for folder in folders:
        try:
            found += sorted(p for p in Path(folder).iterdir() if restore.NAME.match(p.name) and p.is_file())
        except OSError:
            continue
    return found


def plain_copies(folders) -> list[Path]:
    """The backups anyone can still read without a key."""
    return [p for p in copies(folders) if _starts_plain(p)]


def _starts_plain(path: Path) -> bool:
    try:
        with open(path, "rb") as handle:
            return handle.read(len(PLAIN_START)) == PLAIN_START
    except OSError:
        return False


def encrypt_copies(store: Store, folders) -> tuple[int, int]:
    """Encrypt every plain backup, and give those of these records the password of now. (done, could not be done)."""
    def fresh(path: Path) -> bool:
        if _starts_plain(path):
            made, known_from = backups.made(path)  # a time only guessed at stays a guess: the file keeps its own time
            store.write_copy(path, path.read_bytes(), made.astimezone().isoformat() if known_from == "inside" else None)
            return True
        head = encryption.read_head(path)
        if head is None or not store.opens(head) or head.lock == store.lock:
            return False
        store.write_copy(path, encryption.unseal(path.read_bytes(), store._key), head.made)
        return True
    return _each(folders, fresh)


def decrypt_copies(store: Store, folders) -> tuple[int, int]:
    """Turn the backups these keys open into ordinary ones again. (done, could not be done)."""
    def plain(path: Path) -> bool:
        head = encryption.read_head(path)
        if head is None or not store.opens(head):
            return False
        encryption.write_whole(path, encryption.unseal(path.read_bytes(), store._key), ".partial")
        return True
    return _each(folders, plain)


def _each(folders, change) -> tuple[int, int]:
    done = failed = 0
    for path in copies(folders):
        try:
            times = path.stat()
            if change(path):
                os.utime(path, ns=(times.st_atime_ns, times.st_mtime_ns))
                done += 1
        except (OSError, EncryptionError) as error:
            log.warning("A backup could not be rewritten (%s)", type(error).__name__)
            path.with_name(path.name + ".partial").unlink(missing_ok=True)
            failed += 1
    return done, failed
