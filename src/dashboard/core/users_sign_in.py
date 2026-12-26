"""Sign-in on a shared device (decision 0369): off until an owner turns it on once two or more people are on and each has a password; who is signed in is held in memory only, for 30 minutes without use, and an optional PIN, kept as a slow hash on this device alone, stops after five wrong tries."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from dashboard.core import db, users, users_password as passwords
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.sign_in")

FILE = "secrets/sign-in.json"  # in the data folder, never in the data file: no backup, export or sync holds a PIN's hash
IDLE_MINUTES = 30
PIN_LEAST, PIN_MOST, PIN_TRIES = 6, 12, 5
SESSIONS_KEPT = 50
_lock = threading.RLock()

NOT_OFFERED = "Sign-in is for a computer two or more people use. Add them in Who uses Dashboard Plus first."
NEED_PASSWORD = "Everyone who is on needs a password first. Still without one: {names}. Nothing was changed."
ALREADY = "Sign-in is already like that. Nothing was changed."
NOT_THIS_PIN = ("That PIN did not work. After {tries} wrong tries in a row it stops, and only the password signs "
                "that person in.")
PIN_STOPPED = "The PIN cannot be used now. Sign in with the password."
PIN_SHAPE = f"A PIN is {PIN_LEAST} to {PIN_MOST} digits, numbers only. Nothing was changed."
PIN_EASY = "That PIN is too easy to guess, such as one digit repeated or counting up. Nothing was changed."
PIN_AGAIN = "The two PINs are not the same. Nothing was changed."
PIN_NEEDS_SIGN_IN = "A PIN is for a computer where sign-in is on. Nothing was changed."


class SignInError(PlainError):
    """A sign-in, or a change to sign-in, was refused."""


def now() -> datetime:
    """The time now; tests set another."""
    return datetime.now(timezone.utc)


# ----- this device's own file -----------------------------------------------------------------------------------

def _path(data_dir: Path) -> Path:
    return Path(data_dir) / FILE


def _read(data_dir: Path) -> dict:
    """{since, pins: {uid: {hash, mark, tries}}}. A file that cannot be read still means sign-in is on, with no PIN: it
    never opens the program by being damaged."""
    try:
        found = json.loads(_path(data_dir).read_text(encoding="utf-8"))
        pins = {uid: pin for uid, pin in found["pins"].items() if isinstance(pin, dict)
                and isinstance(pin.get("hash"), str) and isinstance(pin.get("mark"), str) and type(pin.get("tries")) is int}
        return {"since": str(found["since"]), "pins": pins}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"since": "", "pins": {}}


def _write(data_dir: Path, state: dict) -> None:
    path = _path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    db.keep_private(path.parent)
    fresh = path.with_name(f"{path.name}.{secrets.token_hex(4)}.new")
    try:
        with os.fdopen(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
            json.dump(state, handle)
            handle.flush()
            db.fsync(handle.fileno())
        db.replace_file(fresh, path)
    finally:
        fresh.unlink(missing_ok=True)


def is_on(data_dir: Path | None) -> bool:
    """Whether this device asks people to sign in. It asks the data file nothing, so every page costs no more."""
    return data_dir is not None and _path(data_dir).exists()


def since(data_dir: Path) -> str:
    """When sign-in was turned on, or nothing when it is off or cannot be read."""
    return _read(data_dir)["since"]


def _forget(data_dir: Path) -> None:
    """Turn sign-in off on this device. Every PIN goes with it."""
    _path(data_dir).unlink(missing_ok=True)


# ----- turning it on and off ------------------------------------------------------------------------------------

def offered(conn: sqlite3.Connection) -> bool:
    return len(passwords.people(conn)) >= 2


def without_password(conn: sqlite3.Connection) -> list[str]:
    """The names of people who are on and have no password."""
    return [p["name"] for p in passwords.people(conn) if not p["has_password"]]


def _owner(conn, by, password) -> str:
    """An owner who is on, by their own password; returns who, for history."""
    if by not in [p["uid"] for p in passwords.approvers(conn)]:
        raise SignInError(passwords.OWNERS_ONLY)
    passwords.check(conn, by, password)
    return users.ACTOR_PREFIX + by


def turn_on(conn: sqlite3.Connection, data_dir: Path, by, password) -> None:
    with _lock:
        if is_on(data_dir):
            raise SignInError(ALREADY)
        if not offered(conn):
            raise SignInError(NOT_OFFERED)
        if without_password(conn):
            raise SignInError(NEED_PASSWORD.format(names=", ".join(without_password(conn))))
        actor = _owner(conn, by, password)
        with db.transaction(conn):
            passwords.note(conn, actor, "sign_in_on", None)
            _write(data_dir, {"since": now().isoformat(timespec="seconds"), "pins": {}})


def turn_off(conn: sqlite3.Connection, data_dir: Path, by, password) -> None:
    with _lock:
        if not is_on(data_dir):
            raise SignInError(ALREADY)
        actor = _owner(conn, by, password)
        with db.transaction(conn):
            passwords.note(conn, actor, "sign_in_off", None)
            _forget(data_dir)


def settle(conn: sqlite3.Connection, data_dir: Path, cleared: bool = False) -> bool:
    """Nobody is locked out for good: sign-in turns off, with a line in history, when the reset file `cleared` every
    password, or when no owner who is on has one (a restore can bring back an older list of people)."""
    with _lock:
        if not is_on(data_dir) or (not cleared and any(p["role"] == "owner" and p["has_password"]
                                                       for p in passwords.people(conn))):
            return False
        with db.transaction(conn):
            passwords.note(conn, "system", "sign_in_off_alone", None)
            _forget(data_dir)
    log.warning("Sign-in was turned off: no owner who is on has a password")
    return True


# ----- the optional PIN -----------------------------------------------------------------------------------------

def _mark(conn, uid: str) -> str | None:
    """Which password a PIN or a sign-in goes with: it changes with every new password, so both end with the old one."""
    stored = passwords.kept_hash(conn, uid)
    return hashlib.sha256(stored.encode()).hexdigest() if stored else None


def has_pin(conn: sqlite3.Connection, data_dir: Path, uid: str) -> bool:
    """Whether this person can use a PIN on this device now."""
    pin = _read(data_dir)["pins"].get(uid)
    return bool(pin) and pin["tries"] < PIN_TRIES and pin["mark"] == _mark(conn, uid)


def set_pin(conn: sqlite3.Connection, data_dir: Path, uid: str, password, pin, again) -> None:
    """A person sets their own PIN for this device, typing their password. It replaces the one they had."""
    pin = pin.strip() if isinstance(pin, str) else ""
    if not PIN_LEAST <= len(pin) <= PIN_MOST or not pin.isascii() or not pin.isdigit():
        raise SignInError(PIN_SHAPE)
    if len(set(pin)) < 3 or {(int(b) - int(a)) % 10 for a, b in zip(pin, pin[1:])} <= {1} \
            or {(int(b) - int(a)) % 10 for a, b in zip(pin, pin[1:])} <= {9}:
        raise SignInError(PIN_EASY)
    if not isinstance(again, str) or again.strip() != pin:
        raise SignInError(PIN_AGAIN)
    passwords.check(conn, uid, password)
    with _lock:
        if not is_on(data_dir):
            raise SignInError(PIN_NEEDS_SIGN_IN)
        state = _read(data_dir)
        state["pins"][uid] = {"hash": passwords.hash_secret(pin), "mark": _mark(conn, uid), "tries": 0}
        with db.transaction(conn):
            passwords.note(conn, users.ACTOR_PREFIX + uid, "pin_set", uid)
            _write(data_dir, state)


def remove_pin(conn: sqlite3.Connection, data_dir: Path, uid: str) -> bool:
    with _lock:
        state = _read(data_dir)
        if not is_on(data_dir) or state["pins"].pop(uid, None) is None:
            return False
        with db.transaction(conn):
            passwords.note(conn, users.ACTOR_PREFIX + uid, "pin_removed", uid)
            _write(data_dir, state)
    return True


# ----- signing in -----------------------------------------------------------------------------------------------

def _person(conn, uid) -> dict | None:
    return next((p for p in passwords.people(conn) if p["uid"] == uid and p["has_password"]), None)


def with_password(conn: sqlite3.Connection, data_dir: Path, uid, password) -> dict:
    """Check a name and password; a wrong one waits as anywhere else (decision 0367). A right one lets that person's
    PIN be tried again."""
    passwords.check(conn, uid, password, own=False)
    with _lock:
        state = _read(data_dir)
        if is_on(data_dir) and state["pins"].get(uid, {}).get("tries"):
            state["pins"][uid]["tries"] = 0
            _write(data_dir, state)
    return _person(conn, uid)


def with_pin(conn: sqlite3.Connection, data_dir: Path, uid, pin) -> dict:
    """Check a name and PIN, on this device only. The try is counted, and the count saved, before the PIN is looked at,
    so tries sent together or a restart give nobody a sixth."""
    with _lock:
        person = _person(conn, uid)
        if person is None or not is_on(data_dir) or not has_pin(conn, data_dir, uid):
            raise SignInError(PIN_STOPPED)
        state = _read(data_dir)
        kept = state["pins"][uid]
        kept["tries"] += 1
        _write(data_dir, state)
        if isinstance(pin, str) and len(pin) <= 64 and passwords.matches(pin.strip(), kept["hash"]):
            kept["tries"] = 0
            _write(data_dir, state)
            return person
        if kept["tries"] >= PIN_TRIES:
            with db.transaction(conn):
                passwords.note(conn, "system", "pin_stopped", uid)
            raise SignInError(PIN_STOPPED)
    raise SignInError(NOT_THIS_PIN.format(tries=PIN_TRIES))


class Sessions:
    """Who is signed in, in memory only: closing Dashboard Plus signs everyone out, and nothing is written anywhere."""

    def __init__(self) -> None:
        self._held: dict[str, dict] = {}
        self._guard = threading.Lock()

    def start(self, conn: sqlite3.Connection, uid: str) -> str:
        """A fresh, unguessable token for this browser's cookie."""
        token, mark = secrets.token_urlsafe(32), _mark(conn, uid)
        with self._guard:
            self._held[token] = {"uid": uid, "mark": mark, "seen": now()}
            while len(self._held) > SESSIONS_KEPT:
                self._held.pop(next(iter(self._held)))
        return token

    def person(self, conn: sqlite3.Connection, token: str) -> tuple[dict | None, bool]:
        """(who this token is, whether it just ended for want of use). It ends when they were turned off, or their
        password changed, was reset or cleared since."""
        with self._guard:
            held = self._held.get(token)
            if held is None:
                return None, False
            if (now() - held["seen"]).total_seconds() > IDLE_MINUTES * 60:
                del self._held[token]
                return None, True
            uid, mark = held["uid"], held["mark"]
        person = _person(conn, uid)
        if person is None or mark != _mark(conn, uid):
            self.end(token)
            return None, False
        with self._guard:
            if token in self._held:
                self._held[token]["seen"] = now()
        return person, False

    def end(self, token: str) -> None:
        with self._guard:
            self._held.pop(token, None)

    def end_all(self) -> None:
        with self._guard:
            self._held.clear()
