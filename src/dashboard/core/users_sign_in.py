"""Sign-in with a name and a PIN (decision 0310): each person's PIN and recovery code kept only as a scrypt hash in Dashboard Plus's own tables, wrong tries slowed down, sign-in turned on only once every person who is on has a PIN, and a reset file in the data folder as the last way back in.

Stage 2 of per-person logins. A PIN is this program's own sign-in, not household data: decision 0141 still keeps
every PIN, password and code out of the household's records, and this credential is allowed because it is a hash
only, in core__sign_in, which export, sync, helpers and the helper API never read. Backups are full copies of the
data file, so they hold the hashes; a restore always keeps today's sign-in rows, never the backup's.

Nothing here writes a PIN or a recovery code anywhere but into its hash, and nothing here logs one. Signing in does
not hide any record yet: everyone signed in sees everything until records get owners (stage 3).
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import math
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dashboard.core import db, users
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.sign_in")

TABLE = "core__sign_in"
LOG = "core__sign_in_log"
PIN_MIN = 6  # digits
PIN_MAX = 12
TRIES_BEFORE_WAIT = 5  # wrong tries in a row before the first wait
FIRST_WAIT = 30  # seconds after the fifth wrong try; each wrong try after that doubles it
LONGEST_WAIT = 3600  # one hour at most
IDLE_MINUTES = 30  # a signed-in session ends after this long without use
ON_FILE = "sign-in-on.txt"  # in the data folder while sign-in is on: read without asking the data file anything
RESET_FILE = "turn-off-sign-in.txt"  # an empty file of this name in the data folder turns sign-in off at the next start
SECRET_FILE = "sign-in.key"  # the key that signs the browser's sign-in cookie; in the data folder, never in the data file
# scrypt's cost: 16 MB and a few tens of milliseconds a check on an ordinary computer. Kept in each hash, so a later
# change still checks older hashes.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L: easy to copy by hand
CODE_LENGTH = 12  # about 59 bits, shown as three groups of four

NOT_OFFERED = ("Sign-in is offered once Who uses Dashboard Plus lists two or more people who are on. "
               "Nothing was changed.")
PIN_DIGITS = f"A PIN is {PIN_MIN} to {PIN_MAX} digits, numbers only, so nothing was changed."
PIN_EASY = ("That PIN is too easy to guess (all one digit, or counting up or down), so nothing was changed. "
            "Choose another.")
PIN_AGAIN = "The two PINs are not the same, so nothing was changed."
PIN_WRONG = "That PIN is not right for {name}."
CODE_WRONG = "That recovery code is not right for {name}, so nothing was changed."
WAIT = ("Too many wrong tries for {name} in a row. Wait {wait} before trying again. Nothing was checked.")
OWNER_FIRST = "An owner chooses their own PIN first, so nothing was changed."
OWNERS_ONLY = "Only an owner who is signed in can do that, so nothing was changed."
NO_PERSON = "That person is not on in Who uses Dashboard Plus, so nothing was changed."
NOT_YET = "Every person who is on needs a PIN before sign-in can be turned on. Still without one: {names}."
NO_PIN = "{name} has no PIN, so nothing was changed."
OWN_ONLY = "Use Change my PIN for your own PIN, so nothing was changed."
ALREADY_ON = "Sign-in is already on. Nothing was changed."
ALREADY_OFF = "Sign-in is already off. Nothing was changed."


class SignInError(PlainError):
    """A sign-in or a change to sign-in was refused; nothing was changed (or, for a wrong try, only the count)."""


def now() -> datetime:
    """The time now (UTC); tests set another."""
    return datetime.now(timezone.utc)


def _stamp(when: datetime | None = None) -> str:
    return (when or now()).isoformat(timespec="seconds")


def _has(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


# ----- hashes, PINs and codes ---------------------------------------------------------------------------------

def hash_secret(text: str) -> str:
    """A PIN's or code's scrypt hash with its own random salt: "scrypt$n$r$p$salt$hash". The text is not kept."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(text.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def matches(text: str, stored: str | None) -> bool:
    """True when `text` gives `stored`'s hash; compared in constant time. False for no hash or one that cannot be read."""
    try:
        kind, n, r, p, salt, digest = (stored or "").split("$")
        if kind != "scrypt":
            return False
        found = hashlib.scrypt(text.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p),
                               dklen=len(digest) // 2)
    except (ValueError, TypeError, OverflowError, MemoryError):
        return False
    return hmac.compare_digest(found.hex(), digest)


def check_pin(pin, again) -> str:
    """A new PIN as kept before hashing: 6 to 12 digits, not all one digit or a straight run, typed the same twice."""
    pin = pin.strip() if isinstance(pin, str) else ""
    again = again.strip() if isinstance(again, str) else ""
    if not (PIN_MIN <= len(pin) <= PIN_MAX) or not pin.isascii() or not pin.isdigit():
        raise SignInError(PIN_DIGITS)
    steps = {(int(b) - int(a)) % 10 for a, b in zip(pin, pin[1:])}
    if steps in ({0}, {1}, {9}):
        raise SignInError(PIN_EASY)
    if not hmac.compare_digest(pin, again):
        raise SignInError(PIN_AGAIN)
    return pin


def new_code() -> str:
    """A fresh recovery code, shown once: three groups of four letters and digits."""
    raw = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
    return "-".join(raw[i:i + 4] for i in range(0, CODE_LENGTH, 4))


def _code_text(code) -> str:
    """A typed recovery code as compared: capitals, letters and digits only (spaces and dashes left out)."""
    return "".join(ch for ch in code.upper() if ch.isalnum()) if isinstance(code, str) else ""


# ----- the secret key and the reset file ------------------------------------------------------------------------

def secret_key(data_dir: Path) -> bytes:
    """The key that signs the browser's sign-in cookie: made once at the first start, kept in the data folder (only
    this computer account may read it), never in the data file, so no export, sync or backup holds it."""
    path = Path(data_dir) / SECRET_FILE
    try:
        key = path.read_bytes()
        if len(key) >= 32:
            return key
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_bytes(32)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(key)
    db.keep_private(path)
    return key


def reset_from_file(conn: sqlite3.Connection, data_dir: Path) -> bool:
    """At start-up: when the reset file is in the data folder, turn sign-in off, clear every PIN and recovery code
    (so the owner chooses a PIN again) and remove the file. Returns True when it did."""
    path = Path(data_dir) / RESET_FILE
    if not path.exists() or not _has(conn, TABLE):
        return False
    with db.transaction(conn):
        _mark_off(data_dir)
        conn.execute(f"UPDATE {TABLE} SET pin_hash = NULL, first_pin = 0, recovery_hash = NULL, pin_set_at = NULL, "
                     f"wrong_tries = 0, wait_until = NULL, session_version = session_version + 1")
        _log(conn, "system", "reset_file", None)
    try:
        path.unlink()
    except OSError:
        log.warning("The sign-in reset file could not be removed; it will turn sign-in off again at the next start")
    log.warning("Sign-in was turned off by the reset file in the data folder")
    return True


# ----- reading -----------------------------------------------------------------------------------------------

def is_on(data_dir: Path | None) -> bool:
    """True while sign-in is on: its file is in the data folder (no question to the data file, so every page costs
    nothing more while it is off). False with no data folder."""
    return data_dir is not None and (Path(data_dir) / ON_FILE).exists()


def turned_on_at(data_dir: Path | None) -> str | None:
    """When sign-in was turned on, from its file; None while it is off or when the file cannot be read."""
    if not is_on(data_dir):
        return None
    try:
        text = (Path(data_dir) / ON_FILE).read_text(encoding="utf-8").strip()
        return datetime.fromisoformat(text).isoformat(timespec="seconds")
    except (OSError, ValueError):
        return None


def _mark_on(data_dir: Path) -> None:
    path = Path(data_dir) / ON_FILE
    path.write_text(_stamp() + "\n", encoding="utf-8")
    db.keep_private(path)


def _mark_off(data_dir: Path) -> None:
    try:
        (Path(data_dir) / ON_FILE).unlink()
    except FileNotFoundError:
        pass


def _row(conn, uid: str) -> dict | None:
    row = conn.execute(f"SELECT * FROM {TABLE} WHERE user_uid = ?", (uid,)).fetchone()
    return dict(row) if row else None


def people(conn: sqlite3.Connection) -> list[dict]:
    """Everyone who is on in Who uses Dashboard Plus, owners first, each with whether they have a PIN, whether it is
    a first PIN to change, and whether they have a recovery code."""
    rows = conn.execute(f"SELECT u.uid, u.name, u.role, s.pin_hash IS NOT NULL AS has_pin, "
                        f"COALESCE(s.first_pin, 0) AS first_pin, s.recovery_hash IS NOT NULL AS has_code "
                        f"FROM {users.TABLE} u LEFT JOIN {TABLE} s ON s.user_uid = u.uid "
                        f"WHERE u.disabled_at IS NULL ORDER BY u.role != 'owner', u.id").fetchall()
    return [dict(r, has_pin=bool(r["has_pin"]), first_pin=bool(r["first_pin"]), has_code=bool(r["has_code"]))
            for r in rows]


def offered(found: list[dict]) -> bool:
    """Sign-in is offered once two or more people are on (`found` from `people`)."""
    return len(found) >= 2


def owner_has_pin(found: list[dict]) -> bool:
    return any(p["role"] == "owner" and p["has_pin"] for p in found)


def missing(found: list[dict]) -> list[str]:
    """The names of people who are on and have no PIN yet."""
    return [p["name"] for p in found if not p["has_pin"]]


def session_person(conn: sqlite3.Connection, uid, version) -> dict | None:
    """The person a browser's sign-in cookie names, or None when they are off, have no PIN, or their sessions were
    ended since (`version` older than theirs). One question."""
    if not isinstance(uid, str) or not users.ACTOR.match(users.ACTOR_PREFIX + uid) or not isinstance(version, int):
        return None
    try:
        row = conn.execute(f"SELECT u.uid, u.name, u.role, s.first_pin, s.session_version FROM {users.TABLE} u "
                           f"JOIN {TABLE} s ON s.user_uid = u.uid WHERE u.uid = ? AND u.disabled_at IS NULL "
                           f"AND s.pin_hash IS NOT NULL", (uid,)).fetchone()
    except sqlite3.OperationalError:
        return None
    if row is None or row["session_version"] != version:
        return None
    return {"uid": row["uid"], "name": row["name"], "role": row["role"], "first_pin": bool(row["first_pin"]),
            "version": row["session_version"]}


def version(conn: sqlite3.Connection, uid: str) -> int | None:
    """A person's session number now: a browser signed in with an older one is signed out."""
    row = _row(conn, uid)
    return row["session_version"] if row else None


def history(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    """The latest sign-in changes, newest first."""
    return [dict(r) for r in conn.execute(f"SELECT id, at, actor, action, user_uid FROM {LOG} ORDER BY id DESC LIMIT ?",
                                          (limit,))]


# ----- writing -----------------------------------------------------------------------------------------------

def _log(conn, actor: str, action: str, uid: str | None) -> None:
    conn.execute(f"INSERT INTO {LOG} (at, actor, action, user_uid) VALUES (?, ?, ?, ?)", (_stamp(), actor, action, uid))


def _person_on(conn, uid) -> dict:
    user = users.get(conn, uid) if isinstance(uid, str) else None
    if user is None or user["disabled_at"]:
        raise SignInError(NO_PERSON)
    return user


def _owner(conn, by: str | None) -> dict:
    """The owner who is signed in (`by`, a uid), or refused."""
    user = users.get(conn, by) if isinstance(by, str) else None
    row = _row(conn, by) if user else None
    if user is None or user["disabled_at"] or user["role"] != "owner" or not row or not row["pin_hash"]:
        raise SignInError(OWNERS_ONLY)
    return user


def _set(conn, uid: str, pin_hash: str, first: bool, recovery_hash: str | None, keep_code: bool = False) -> None:
    """Write a person's PIN (and recovery code) and end their other sessions."""
    stamp = _stamp()
    if _row(conn, uid) is None:
        conn.execute(f"INSERT INTO {TABLE} (user_uid) VALUES (?)", (uid,))
    code_part = "" if keep_code else ", recovery_hash = ?"
    params = [pin_hash, 1 if first else 0, stamp] + ([] if keep_code else [recovery_hash]) + [uid]
    conn.execute(f"UPDATE {TABLE} SET pin_hash = ?, first_pin = ?, pin_set_at = ?{code_part}, wrong_tries = 0, "
                 f"wait_until = NULL, session_version = session_version + 1 WHERE user_uid = ?", params)


def first_owner_pin(conn: sqlite3.Connection, uid: str, pin, again, actor: str = "person") -> str:
    """While no owner who is on has a PIN, an owner chooses theirs (the first step; anyone at this computer could do
    this before, as sign-in is off). Returns their recovery code, shown once."""
    found = people(conn)
    if not offered(found):
        raise SignInError(NOT_OFFERED)
    pin = check_pin(pin, again)
    with db.transaction(conn):
        user = _person_on(conn, uid)
        if user["role"] != "owner" or owner_has_pin(people(conn)):
            raise SignInError(OWNERS_ONLY)
        code = new_code()
        _set(conn, uid, hash_secret(pin), False, hash_secret(_code_text(code)))
        _log(conn, actor, "owner_pin", uid)
    return code


def give_first_pin(conn: sqlite3.Connection, by: str, uid: str, pin, again) -> bool:
    """An owner who is signed in gives another person a first PIN, or resets their PIN to one: they change it at their
    first sign-in. Their recovery code is cleared (a new one comes with their own PIN), their wait is cleared and their
    signed-in sessions end. Returns True when they had a PIN before (a reset)."""
    if not owner_has_pin(people(conn)):
        raise SignInError(OWNER_FIRST)
    pin = check_pin(pin, again)
    with db.transaction(conn):
        _owner(conn, by)
        if by == uid:
            raise SignInError(OWN_ONLY)
        _person_on(conn, uid)
        before = _row(conn, uid)
        had = bool(before and before["pin_hash"])
        _set(conn, uid, hash_secret(pin), True, None)
        _log(conn, users.ACTOR_PREFIX + by, "pin_reset" if had else "first_pin", uid)
    return had


def _wait_words(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} second{'s' if seconds != 1 else ''}"
    minutes = -(-seconds // 60)
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


def wait_for(tries: int) -> int:
    """Seconds to wait after `tries` wrong tries in a row: none before 5, then 30 doubling each time, up to an hour."""
    if tries < TRIES_BEFORE_WAIT:
        return 0
    return min(FIRST_WAIT * 2 ** (tries - TRIES_BEFORE_WAIT), LONGEST_WAIT)


def _try(conn, uid: str, secret: str, column: str, wrong: str) -> dict:
    """Check one try of a PIN or recovery code for a person who is on. Refused unchecked while they must wait; a
    wrong try counts (and may start a wait) and is saved before it is refused; a right one clears the count."""
    user = _person_on(conn, uid)
    row = _row(conn, uid)
    if row is None or not row["pin_hash"]:
        raise SignInError(NO_PIN.format(name=user["name"]))
    moment = now()
    if row["wait_until"] and datetime.fromisoformat(row["wait_until"]) > moment:
        left = max(1, math.ceil((datetime.fromisoformat(row["wait_until"]) - moment).total_seconds()))
        raise SignInError(WAIT.format(name=user["name"], wait=_wait_words(left)))
    if matches(secret, row[column]):
        if row["wrong_tries"] or row["wait_until"]:
            conn.execute(f"UPDATE {TABLE} SET wrong_tries = 0, wait_until = NULL WHERE user_uid = ?", (uid,))
        return user
    tries = row["wrong_tries"] + 1
    seconds = wait_for(tries)
    until = _stamp(moment + timedelta(seconds=seconds)) if seconds else None
    conn.execute(f"UPDATE {TABLE} SET wrong_tries = ?, wait_until = ? WHERE user_uid = ?", (tries, until, uid))
    if tries == TRIES_BEFORE_WAIT:
        _log(conn, "system", "wait_started", uid)
    conn.execute("COMMIT")  # the count is kept although the try is refused
    conn.execute("BEGIN IMMEDIATE")
    message = wrong.format(name=user["name"])
    if seconds:
        message += f" After {TRIES_BEFORE_WAIT} wrong tries in a row, wait {_wait_words(seconds)} before the next try."
    raise SignInError(message)


def sign_in(conn: sqlite3.Connection, uid, pin) -> dict:
    """Check a name and PIN. Returns {uid, name, role, first_pin, version} for the cookie; refused when wrong, while
    they must wait, or when they are off or have no PIN. The PIN is never written or logged."""
    with db.transaction(conn):
        _try(conn, uid, pin if isinstance(pin, str) else "", "pin_hash", PIN_WRONG)
    found = session_person(conn, uid, _row(conn, uid)["session_version"])
    if found is None:
        raise SignInError(NO_PERSON)
    return found


def choose_own_pin(conn: sqlite3.Connection, uid: str, pin, again) -> str:
    """After signing in with a first PIN: the person chooses their own PIN. Returns their new recovery code."""
    pin = check_pin(pin, again)
    with db.transaction(conn):
        _person_on(conn, uid)
        row = _row(conn, uid)
        if row is None or not row["pin_hash"] or not row["first_pin"]:
            raise SignInError("Your PIN is already your own. Use Change my PIN instead. Nothing was changed.")
        code = new_code()
        _set(conn, uid, hash_secret(pin), False, hash_secret(_code_text(code)))
        _log(conn, users.ACTOR_PREFIX + uid, "own_pin", uid)
    return code


def change_pin(conn: sqlite3.Connection, uid: str, current, pin, again) -> None:
    """A signed-in person changes their own PIN, typing the current one first. Their recovery code is kept."""
    pin = check_pin(pin, again)
    with db.transaction(conn):
        _try(conn, uid, current if isinstance(current, str) else "", "pin_hash", PIN_WRONG)
        _set(conn, uid, hash_secret(pin), False, None, keep_code=True)
        _log(conn, users.ACTOR_PREFIX + uid, "pin_changed", uid)


def use_code(conn: sqlite3.Connection, uid, code, pin, again) -> str:
    """Forgot your PIN: a person's recovery code lets them set a new PIN. The code is spent and a new one is returned,
    shown once. Wrong codes count towards the same wait as wrong PINs."""
    pin = check_pin(pin, again)
    with db.transaction(conn):
        user = _person_on(conn, uid)
        row = _row(conn, uid)
        if row is None or not row["recovery_hash"]:
            raise SignInError(f"{user['name']} has no recovery code. Ask an owner to reset the PIN. "
                              f"Nothing was changed.")
        _try(conn, uid, _code_text(code), "recovery_hash", CODE_WRONG)
        fresh = new_code()
        _set(conn, uid, hash_secret(pin), False, hash_secret(_code_text(fresh)))
        _log(conn, users.ACTOR_PREFIX + uid, "code_used", uid)
    return fresh


def new_recovery_code(conn: sqlite3.Connection, uid: str, pin) -> str:
    """A signed-in person makes a new recovery code (the old one stops working), typing their PIN first."""
    with db.transaction(conn):
        _try(conn, uid, pin if isinstance(pin, str) else "", "pin_hash", PIN_WRONG)
        code = new_code()
        conn.execute(f"UPDATE {TABLE} SET recovery_hash = ? WHERE user_uid = ?", (hash_secret(_code_text(code)), uid))
        _log(conn, users.ACTOR_PREFIX + uid, "new_code", uid)
    return code


def turn_on(conn: sqlite3.Connection, data_dir: Path, by: str) -> None:
    """An owner who is signed in turns sign-in on, once two or more people are on and every one of them has a PIN."""
    with db.transaction(conn):
        _owner(conn, by)
        if is_on(data_dir):
            raise SignInError(ALREADY_ON)
        found = people(conn)
        if not offered(found):
            raise SignInError(NOT_OFFERED)
        if missing(found):
            raise SignInError(NOT_YET.format(names=", ".join(missing(found))))
        _log(conn, users.ACTOR_PREFIX + by, "sign_in_on", None)
        _mark_on(data_dir)  # last: if the file cannot be written, the history line is taken back too


def turn_off(conn: sqlite3.Connection, data_dir: Path, by: str, pin) -> None:
    """An owner who is signed in turns sign-in off, typing their PIN. Everyone's PIN is kept."""
    with db.transaction(conn):
        _owner(conn, by)
        if not is_on(data_dir):
            raise SignInError(ALREADY_OFF)
        _try(conn, by, pin if isinstance(pin, str) else "", "pin_hash", PIN_WRONG)
        _log(conn, users.ACTOR_PREFIX + by, "sign_in_off", None)
        _mark_off(data_dir)


def locks_out(conn: sqlite3.Connection) -> bool:
    """True when nobody could turn sign-in off or give a PIN: no owner who is on has a PIN."""
    return _has(conn, TABLE) and not owner_has_pin(people(conn))


def settle(conn: sqlite3.Connection, data_dir: Path) -> bool:
    """Nobody is locked out: while sign-in is on but no owner who is on has a PIN (after a restore brought back a list
    whose owner has none), sign-in turns off with a history line. Returns True when it did."""
    if not is_on(data_dir) or not locks_out(conn):
        return False
    with db.transaction(conn):
        _log(conn, "system", "off_no_owner_pin", None)
        _mark_off(data_dir)
    log.warning("Sign-in was turned off because no owner who is on has a PIN")
    return True


# ----- a restore keeps today's sign-in (decision 0310) ----------------------------------------------------------

def rows(conn: sqlite3.Connection) -> dict:
    """Every row of the three sign-in tables, as a restore copies them from today's records."""
    if not _has(conn, TABLE):
        return {}
    return {name: [tuple(r) for r in conn.execute(f"SELECT * FROM {name} ORDER BY rowid")] for name in (TABLE, LOG)}


def put_rows(conn: sqlite3.Connection, today: dict, on: bool) -> bool:
    """In a prepared copy, replace its sign-in rows with today's (`rows`). Returns True when sign-in (`on` today) must
    turn off once the copy is in place, because its list has no owner who is on with a PIN; the history line for that
    is written into the copy."""
    if not today:
        return False
    with db.transaction(conn):
        for name, found in today.items():
            conn.execute(f"DELETE FROM {name}")
            if found:
                marks = ", ".join("?" * len(found[0]))
                conn.executemany(f"INSERT INTO {name} VALUES ({marks})", found)
        if on and locks_out(conn):
            _log(conn, "system", "off_no_owner_pin", None)
            return True
    return False


def after_restore(data_dir: Path, turn_off_now: bool) -> None:
    """Once a restored copy is in place: turn sign-in off when `put_rows` said nobody could sign in as an owner."""
    if turn_off_now:
        try:
            _mark_off(data_dir)
        except OSError:
            log.exception("Sign-in could not be turned off after a restore; put the reset file in the data folder")
        log.warning("Sign-in was turned off because no owner who is on has a PIN")
