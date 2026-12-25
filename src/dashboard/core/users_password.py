"""One password per person (decision 0367): kept only as a slow salted hash that no export, connection or log can read, with a wait after wrong tries, a recovery code shown once, an owner's reset, and a reset file as the last way back in."""
from __future__ import annotations

import hashlib
import hmac
import logging
import math
import secrets
import sqlite3
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dashboard.core import db, users
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.passwords")

TABLE = "core__passwords"
LOG = "core__password_log"
LEAST, MOST = 12, 200  # characters
TRIES_BEFORE_WAIT = 5  # wrong tries in a row before the first wait
FIRST_WAIT = 30  # seconds after the fifth wrong try; each wrong try after that doubles it
LONGEST_WAIT = 3600  # one hour at most
RESET_FILE = "remove-passwords.txt"  # a file of this name in the data folder clears every password at the next start
# scrypt's cost: 32 MB of memory and about a fifth of a second a try on an ordinary computer. It is written into each
# hash, so a later change of cost still checks the older ones.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 15, 8, 3
MOST_MEMORY = 256 * 1024 * 1024  # a stored hash asking for more than this is not worked out
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L: easy to copy by hand
CODE_LENGTH = 16  # about 79 bits, shown as four groups of four
COMMON = ("password", "passphrase", "qwerty", "qwertyuiop", "asdfghjkl", "letmein", "iloveyou", "dashboard",
          "dashboardplus", "welcome", "administrator")

UNCHANGED = "Nothing was changed."
TOO_SHORT = f"A password needs at least {LEAST} characters. {UNCHANGED}"
TOO_LONG = f"A password can be up to {MOST} characters. {UNCHANGED}"
TOO_EASY = (f"That password is too easy to guess (one word, a name, a repeat or a run of keys). Four ordinary words "
            f"that do not belong together work well. {UNCHANGED}")
NOT_SAME = f"The two passwords are not the same. {UNCHANGED}"
WRONG = "That password is not right for {name}. " + UNCHANGED
CODE_WRONG = "That recovery code is not right for {name}. " + UNCHANGED
WAIT = "Too many wrong tries for {name} in a row. Wait {wait} before trying again. Nothing was checked."
NO_PERSON = f"That person is not on in Who uses Dashboard Plus. {UNCHANGED}"
NONE_SET = "{name} has no password. " + UNCHANGED
SET_ALREADY = "{name} already has a password. Use Change it instead. " + UNCHANGED
NO_CODE = "{name} has no recovery code. An owner can reset the password. " + UNCHANGED
ASK_AN_OWNER = "{owner} already has a password, so only they can give {name}, also an owner, a first one. " + UNCHANGED
OWNERS_ONLY = f"Only an owner with their own password can do that. {UNCHANGED}"
OWN_ONLY = f"Use Change it for your own password. {UNCHANGED}"
CHANGE_FIRST = "{name}'s password was given to them by an owner, so {name} changes it first. " + UNCHANGED


class PasswordError(PlainError):
    """A password was refused; nothing was changed (for a wrong try, only the count of tries)."""


def now() -> datetime:
    """The time now (UTC); tests set another."""
    return datetime.now(timezone.utc)


def _stamp(when: datetime | None = None) -> str:
    return (when or now()).isoformat(timespec="seconds")


def _ready(conn: sqlite3.Connection) -> bool:
    return db.kept_read(conn, ("has_table", TABLE), lambda: conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (TABLE,)).fetchone() is not None)  # once a page (0392)


# ----- hashes, new passwords and recovery codes ---------------------------------------------------------------

def hash_secret(text: str) -> str:
    """A slow hash with its own random salt: "scrypt$n$r$p$salt$hash". The text itself is kept nowhere."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(text.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32, maxmem=MOST_MEMORY)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def matches(text: str, stored: str | None) -> bool:
    """True when `text` gives `stored`'s hash, compared in constant time. False for no hash or one it cannot read."""
    try:
        kind, n, r, p, salt, digest = (stored or "").split("$")
        if kind != "scrypt" or len(digest) != 64:
            return False
        found = hashlib.scrypt(text.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32,
                               maxmem=MOST_MEMORY)
    except (ValueError, TypeError, OverflowError, MemoryError):
        return False
    return hmac.compare_digest(found.hex(), digest)


def typed(text) -> str:
    """A password as it is hashed and checked: the same letters give the same text on every keyboard and computer,
    and a space before or after is not part of it."""
    return unicodedata.normalize("NFKC", text).strip() if isinstance(text, str) else ""


def check_new(password, again, name: str = "") -> str:
    """A new password, ready to hash: long enough, not one of the easy ones, and typed the same twice. There are no
    rules about capitals, digits or symbols."""
    password = typed(password)
    if len(password) < LEAST:
        raise PasswordError(TOO_SHORT)
    if len(password) > MOST:
        raise PasswordError(TOO_LONG)
    if _easy(password, name):
        raise PasswordError(TOO_EASY)
    if not hmac.compare_digest(password.encode(), typed(again).encode()):
        raise PasswordError(NOT_SAME)
    return password


def _easy(password: str, name: str) -> bool:
    plain = "".join(ch for ch in password.casefold() if ch.isalnum())
    letters = plain.strip("0123456789")
    if len(set(password.casefold())) < 5:
        return True
    steps = {ord(b) - ord(a) for a, b in zip(password, password[1:])}
    if steps <= {1} or steps <= {-1} or plain in "12345678901234567890" or plain in "09876543210987654321":
        return True
    known = [*COMMON, "".join(ch for ch in name.casefold() if ch.isalnum())]
    return any(word and letters == word * max(1, len(letters) // len(word)) for word in known)


def _new_code() -> str:
    raw = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
    return "-".join(raw[i:i + 4] for i in range(0, CODE_LENGTH, 4))


def _code_text(code) -> str:
    """A typed recovery code as compared: capitals, letters and digits only (spaces and dashes left out)."""
    return "".join(ch for ch in code.upper() if ch.isalnum()) if isinstance(code, str) else ""


# ----- reading ------------------------------------------------------------------------------------------------

def people(conn: sqlite3.Connection) -> list[dict]:
    """Everyone who is on in Who uses Dashboard Plus, owners first: {uid, name, role, has_password, first, has_code,
    set_at}. Never a hash."""
    if not _ready(conn):
        return []
    rows = conn.execute(f"SELECT u.uid, u.name, u.role, p.user_uid IS NOT NULL AS has_password, "
                        f"COALESCE(p.first, 0) AS first, p.recovery_hash IS NOT NULL AS has_code, p.set_at "
                        f"FROM {users.TABLE} u LEFT JOIN {TABLE} p ON p.user_uid = u.uid "
                        f"WHERE u.disabled_at IS NULL ORDER BY u.role != 'owner', u.id").fetchall()
    return [dict(r, has_password=bool(r["has_password"]), first=bool(r["first"]), has_code=bool(r["has_code"]))
            for r in rows]


def any_set(conn: sqlite3.Connection) -> bool:
    """True once anyone who is on has a password. Until then the program asks nobody for one."""
    return any(p["has_password"] for p in people(conn))


def approvers(conn: sqlite3.Connection) -> list[dict]:
    """The owners who are on and have a password of their own: who can say yes where a password is needed."""
    return [p for p in people(conn) if p["role"] == "owner" and p["has_password"] and not p["first"]]


def _row(conn, uid: str) -> dict | None:
    row = conn.execute(f"SELECT * FROM {TABLE} WHERE user_uid = ?", (uid,)).fetchone()
    return dict(row) if row else None


def kept_hash(conn: sqlite3.Connection, uid) -> str | None:
    """The kept hash of a person's password, for sign-in to notice that it changed (decision 0369); never shown."""
    row = _row(conn, uid) if isinstance(uid, str) and _ready(conn) else None
    return row["password_hash"] if row else None


def history(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    """The latest changes to anyone's password, newest first; never a password, code or hash."""
    return [dict(r) for r in conn.execute(f"SELECT id, at, actor, action, user_uid FROM {LOG} ORDER BY id DESC LIMIT ?",
                                          (limit,))]


# ----- writing ------------------------------------------------------------------------------------------------

def note(conn, actor: str, action: str, uid: str | None) -> None:
    """A line in the history of passwords and sign-in, inside a transaction: who did what, for whom; never a secret."""
    conn.execute(f"INSERT INTO {LOG} (at, actor, action, user_uid) VALUES (?, ?, ?, ?)", (_stamp(), actor, action, uid))


def _person(conn, uid) -> dict:
    user = users.get(conn, uid) if isinstance(uid, str) else None
    if user is None or user["disabled_at"]:
        raise PasswordError(NO_PERSON)
    return user


def _keep(conn, uid: str, password: str, first: bool = False, code: str | None = None, keep_code: bool = False) -> None:
    """Write a person's password. Without `keep_code` their recovery code is the one given, or none."""
    old = _row(conn, uid)
    recovery = old["recovery_hash"] if keep_code and old else hash_secret(_code_text(code)) if code else None
    conn.execute(f"INSERT INTO {TABLE} (user_uid, password_hash, first, recovery_hash, set_at) VALUES (?, ?, ?, ?, ?) "
                 "ON CONFLICT (user_uid) DO UPDATE SET password_hash = excluded.password_hash, first = excluded.first, "
                 "recovery_hash = excluded.recovery_hash, set_at = excluded.set_at, wrong_tries = 0, wait_until = NULL, "
                 "version = version + 1", (uid, hash_secret(password), 1 if first else 0, recovery, _stamp()))


def set_first(conn: sqlite3.Connection, uid: str, password, again) -> str:
    """A person who has no password sets one. Returns their recovery code, shown once. Nobody signs in to do this, so
    whoever is at the computer can, as with everything before a password is set; but once an owner has one, another
    owner's first password is given by them (`give_first`), or anybody could make themselves an approver."""
    user = _person(conn, uid)
    password = check_new(password, again, user["name"])
    with db.transaction(conn):
        user = _person(conn, uid)
        if _row(conn, uid):
            raise PasswordError(SET_ALREADY.format(name=user["name"]))
        others = [p for p in people(conn) if p["role"] == "owner" and p["has_password"]]
        if user["role"] == "owner" and others:
            raise PasswordError(ASK_AN_OWNER.format(owner=others[0]["name"], name=user["name"]))
        code = _new_code()
        _keep(conn, uid, password, code=code)
        note(conn, users.ACTOR_PREFIX + uid, "set", uid)
    return code


def wait_for(tries: int) -> int:
    """Seconds to wait after `tries` wrong tries in a row: none before 5, then 30 doubling each time, up to an hour."""
    if tries < TRIES_BEFORE_WAIT:
        return 0
    return min(FIRST_WAIT * 2 ** min(tries - TRIES_BEFORE_WAIT, 20), LONGEST_WAIT)


def _wait_words(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} second{'s' if seconds != 1 else ''}"
    minutes = -(-seconds // 60)
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


def _try(conn, uid: str, secret: str, column: str = "password_hash", wrong: str = WRONG) -> dict:
    """Inside a transaction: check one try. Refused unchecked while they must wait. A wrong try is counted, and the
    count saved, before it is refused; a right one clears it."""
    user, row = _person(conn, uid), _row(conn, uid)
    if row is None:
        raise PasswordError(NONE_SET.format(name=user["name"]))
    moment = now()
    if row["wait_until"] and datetime.fromisoformat(row["wait_until"]) > moment:
        left = max(1, math.ceil((datetime.fromisoformat(row["wait_until"]) - moment).total_seconds()))
        raise PasswordError(WAIT.format(name=user["name"], wait=_wait_words(left)))
    if secret and len(secret) <= MOST and matches(secret, row[column]):
        if row["wrong_tries"] or row["wait_until"]:
            conn.execute(f"UPDATE {TABLE} SET wrong_tries = 0, wait_until = NULL WHERE user_uid = ?", (uid,))
        return user
    tries = row["wrong_tries"] + 1
    seconds = wait_for(tries)
    until = _stamp(moment + timedelta(seconds=seconds)) if seconds else None
    conn.execute(f"UPDATE {TABLE} SET wrong_tries = ?, wait_until = ? WHERE user_uid = ?", (tries, until, uid))
    if tries == TRIES_BEFORE_WAIT:
        note(conn, "system", "wait_started", uid)
    conn.execute("COMMIT")  # the count is kept although the try is refused
    conn.execute("BEGIN IMMEDIATE")
    message = wrong.format(name=user["name"])
    if seconds:
        message += f" That is {tries} wrong tries in a row: wait {_wait_words(seconds)} before the next one."
    raise PasswordError(message)


def check(conn: sqlite3.Connection, uid, password, own: bool = True) -> dict:
    """Check a person's password; returns the person, or is refused. `own` also refuses a password an owner gave them
    that they have not changed yet, since somebody else knows it."""
    with db.transaction(conn):
        user = _try(conn, uid, typed(password))
        if own and _row(conn, uid)["first"]:
            raise PasswordError(CHANGE_FIRST.format(name=user["name"]))
    return user


def change(conn: sqlite3.Connection, uid: str, current, password, again) -> str | None:
    """A person changes their own password, typing the current one first. The recovery code stays; somebody changing a
    first password an owner gave them has none yet, so theirs is returned, shown once."""
    password = check_new(password, again, _person(conn, uid)["name"])
    with db.transaction(conn):
        _try(conn, uid, typed(current))
        code = None if _row(conn, uid)["recovery_hash"] else _new_code()
        _keep(conn, uid, password, code=code, keep_code=code is None)
        note(conn, users.ACTOR_PREFIX + uid, "changed", uid)
    return code


def remove(conn: sqlite3.Connection, uid: str, current) -> None:
    """A person removes their own password, typing it first. Their recovery code goes with it."""
    with db.transaction(conn):
        _try(conn, uid, typed(current))
        conn.execute(f"DELETE FROM {TABLE} WHERE user_uid = ?", (uid,))
        note(conn, users.ACTOR_PREFIX + uid, "removed", uid)


def use_code(conn: sqlite3.Connection, uid, code, password, again) -> str:
    """Forgotten password: the recovery code lets a person set a new one. The code is spent, and a new one is
    returned, shown once. A wrong code counts towards the same wait as a wrong password."""
    password = check_new(password, again, _person(conn, uid)["name"])
    with db.transaction(conn):
        user, row = _person(conn, uid), _row(conn, uid)
        if row and not row["recovery_hash"]:
            raise PasswordError(NO_CODE.format(name=user["name"]))
        _try(conn, uid, _code_text(code), "recovery_hash", CODE_WRONG)
        fresh = _new_code()
        _keep(conn, uid, password, code=fresh)
        note(conn, users.ACTOR_PREFIX + uid, "code_used", uid)
    return fresh


def new_recovery_code(conn: sqlite3.Connection, uid: str, current) -> str:
    """A person makes a new recovery code, typing their password first. The old code stops working."""
    with db.transaction(conn):
        _try(conn, uid, typed(current))
        code = _new_code()
        conn.execute(f"UPDATE {TABLE} SET recovery_hash = ? WHERE user_uid = ?", (hash_secret(_code_text(code)), uid))
        note(conn, users.ACTOR_PREFIX + uid, "new_code", uid)
    return code


def give_first(conn: sqlite3.Connection, by: str, by_password, uid: str, password, again) -> bool:
    """An owner, typing their own password, gives another person a first password: for somebody new, or somebody who
    forgot theirs and has no recovery code. That person changes it before it can approve anything, and history says
    who did it. Returns True when they had a password before (a reset)."""
    password = check_new(password, again, _person(conn, uid)["name"])
    with db.transaction(conn):
        if by == uid:
            raise PasswordError(OWN_ONLY)
        if by not in [p["uid"] for p in approvers(conn)]:
            raise PasswordError(OWNERS_ONLY)
        _try(conn, by, typed(by_password))
        _person(conn, uid)
        had = _row(conn, uid) is not None
        _keep(conn, uid, password, first=True)
        note(conn, users.ACTOR_PREFIX + by, "reset" if had else "given", uid)
    return had


def clear_from_file(conn: sqlite3.Connection, data_dir: Path) -> bool:
    """At start-up: with the reset file in the data folder, clear every password and recovery code and remove the
    file. The last way back in, for whoever can already open the data folder. Returns True when it did."""
    path = Path(data_dir) / RESET_FILE
    if not path.is_file() or not _ready(conn):
        return False
    with db.transaction(conn):
        conn.execute(f"DELETE FROM {TABLE}")
        note(conn, "system", "reset_file", None)
    try:
        path.unlink()
    except OSError:
        log.warning("The password reset file could not be removed; it will clear passwords again at the next start")
    log.warning("Every password was cleared because the reset file was in the data folder")
    return True


# ----- a restore keeps today's passwords ----------------------------------------------------------------------

def rows(conn: sqlite3.Connection) -> dict[str, list[tuple]]:
    """Every row of both tables, for a restore to keep. A data file from before decision 0367 has none."""
    if not _ready(conn):
        return {TABLE: [], LOG: []}
    return {name: [tuple(r) for r in conn.execute(f"SELECT * FROM {name} ORDER BY rowid")] for name in (TABLE, LOG)}


def put_rows(conn: sqlite3.Connection, today: dict[str, list[tuple]]) -> None:
    """In a restored copy, replace its rows with today's: an old backup never brings back an old password, nor takes
    away one that was set since."""
    with db.transaction(conn):
        for name, found in today.items():
            conn.execute(f"DELETE FROM {name}")
            if found:
                conn.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(found[0]))})", found)
