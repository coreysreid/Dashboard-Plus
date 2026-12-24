"""Sync between a household's computers, who is connected (decision 0381): whether it is on, the one-use code that joins two computers, and this computer's own file of connected computers and their keys, kept outside the records."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
from pathlib import Path

from dashboard.core import db, tls, tls_devices as devices, users, users_sign_in as sign_in
from dashboard.core.users_password import CODE_LETTERS
from dashboard.errors import PlainError

FILE = "computers.json"  # beside the certificates: a restored or copied data file never connects to anything
HISTORY = "core__sync"  # history lines are kept in core__audit under this name, record_id 0
MAIN, JOINED = "main", "joined"  # what this computer is to the other one
CHECK_LETTERS = 16  # the part of the code that is the home certificate's own mark: about 79 bits
MOST_COMPUTERS = 10
LINK_ID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_lock = threading.RLock()

SIGN_IN = ("Sync needs Sign-in on first, so that each computer gets only what its person may see. Turn on Sign-in in "
           "Settings (two or more people, each with a password), then come back. Nothing was changed.")
TURN_ON = "Turn on Sync first. Nothing was changed."
CODE_WRONG = ("That code did not work. It may be mistyped, used already or more than "
              f"{devices.CODE_MINUTES} minutes old. Make a new one on the main computer.")
NOT_THAT_ONE = ("The computer at that address is not the one the code came from, so nothing was sent to it. Check the "
                "code and the address on the main computer's Sync page.")
ADDRESS = "Type the address as the main computer's Sync page shows it, such as 192.168.1.20:8443. Nothing was changed."
JOINED_ALREADY = ("This computer already syncs with a main computer. Every computer syncs with that one. Take it off the "
                  "list first if this has changed. Nothing was changed.")
IS_MAIN = ("Other computers already sync with this one, so it is the main computer and cannot join another. Take them off "
           "the list first if this has changed. Nothing was changed.")
TOO_MANY = f"There are {MOST_COMPUTERS} computers already. Take one off first. Nothing was changed."


class LinkError(PlainError):
    """Connecting a computer, or a change to the list, was refused."""


# ----- this computer's own file --------------------------------------------------------------------------------------

def _path(data_dir: Path) -> Path:
    return tls.folder(data_dir) / FILE


def read(data_dir: Path | None) -> dict:
    """{on, computers}. A missing or damaged file, or one copied here from another computer, is off with none."""
    empty = {"on": False, "computers": []}
    if data_dir is None:
        return empty
    with _lock:
        try:
            found = json.loads(_path(data_dir).read_text(encoding="utf-8"))
            if not hmac.compare_digest(str(found["computer"]), devices.this_computer()):
                return empty
            computers = [{k: c[k] for k in ("id", "name", "role", "person", "own", "added", "key", "address", "port", "certificate")}
                         for c in found["computers"] if LINK_ID.fullmatch(c["id"]) and c["role"] in (MAIN, JOINED)]
            return {"on": found["on"] is True, "computers": computers}
        except (OSError, ValueError, KeyError, TypeError):
            return empty


def _write(data_dir: Path, state: dict) -> None:
    tls.write_private(_path(data_dir), json.dumps(dict(state, computer=devices.this_computer())).encode())


def note(conn: sqlite3.Connection, action: str, actor: str = "person", **after) -> None:
    """A line in history: what was done, the computer's name and counts; never a code, key, address or value."""
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, 0, NULL, ?)",
                 (tls.now().isoformat(timespec="seconds"), actor, action, HISTORY, json.dumps(after, sort_keys=True)))


def history(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return [dict(json.loads(r["after"]), at=r["at"], actor=r["actor"], action=r["action"])
            for r in conn.execute("SELECT at, actor, action, after FROM core__audit WHERE table_name = ? "
                                  "ORDER BY id DESC LIMIT ?", (HISTORY, limit))]


# ----- on and off -----------------------------------------------------------------------------------------------------

def is_on(data_dir: Path | None) -> bool:
    """Whether anything may be exchanged: Sync is on here, and so is Sign-in."""
    return read(data_dir)["on"] and sign_in.is_on(data_dir)


def turn_on(conn: sqlite3.Connection, data_dir: Path) -> None:
    if not sign_in.is_on(data_dir):
        raise LinkError(SIGN_IN)
    with _lock:
        state = read(data_dir)
        if not state["on"]:
            with db.transaction(conn):
                note(conn, "sync_on")
                _write(data_dir, dict(state, on=True))


def turn_off(conn: sqlite3.Connection, data_dir: Path) -> None:
    """Exchange nothing until it is on again. The computers stay in the list."""
    with _lock:
        state = read(data_dir)
        if state["on"]:
            with db.transaction(conn):
                note(conn, "sync_off")
                _write(data_dir, dict(state, on=False))


# ----- joining two computers ----------------------------------------------------------------------------------------------

def certificate_mark(der: bytes) -> str:
    """The home certificate's own mark, in letters that are easy to copy: the part of the code that lets the joining
    computer know it reached the right one before it says anything."""
    number, found = int.from_bytes(hashlib.sha256(b"dashboard-plus-sync|" + der).digest(), "big"), ""
    for _ in range(CHECK_LETTERS):
        number, letter = divmod(number, len(CODE_LETTERS))
        found += CODE_LETTERS[letter]
    return found


class Joining(devices.Pairing):
    """The one code that joins a computer now, in memory only, with whose computer it is, who said yes and to what."""

    yes: dict | None = None

    def make_for(self, name: str, der: bytes, yes: dict) -> str:
        self.yes = yes
        whole = devices._plain(self.make(name)) + certificate_mark(der)
        return "-".join(whole[i:i + 4] for i in range(0, len(whole), 4))


def split_code(typed) -> tuple[str, str]:
    """(the secret part, the certificate's mark) of a typed code, or a refusal."""
    plain = devices._plain(typed[:80] if isinstance(typed, str) else "")
    if len(plain) != devices.CODE_LENGTH + CHECK_LETTERS:
        raise LinkError(f"The code has {devices.CODE_LENGTH + CHECK_LETTERS} letters and numbers, in groups of four. "
                        "Nothing was changed.")
    return plain[:devices.CODE_LENGTH], plain[devices.CODE_LENGTH:]


def split_address(typed) -> tuple[str, int]:
    """(address, port): only an address inside a home, never a name or a public one."""
    found = re.fullmatch(r"(?:https?://)?([0-9.]{7,15})(?::([0-9]{4,5}))?(?:/.*)?", typed.strip()[:100] if isinstance(typed, str) else "")
    port = int(found.group(2) or devices.FIRST_PORT) if found else 0
    if not found or not tls.at_home(found.group(1)) or not 1024 <= port <= 65535:
        raise LinkError(ADDRESS)
    return found.group(1), port


def check_name(name) -> str:
    try:
        return users.check_name(name)
    except users.UserError as error:
        raise LinkError(str(error)) from error


def check_can_be_main(data_dir: Path) -> None:
    state = read(data_dir)
    if not is_on(data_dir):
        raise LinkError(SIGN_IN if not sign_in.is_on(data_dir) else TURN_ON)
    if any(c["role"] == JOINED for c in state["computers"]):
        raise LinkError(JOINED_ALREADY)
    if len(state["computers"]) >= MOST_COMPUTERS:
        raise LinkError(TOO_MANY)


def check_can_join(data_dir: Path) -> None:
    state = read(data_dir)
    if not is_on(data_dir):
        raise LinkError(SIGN_IN if not sign_in.is_on(data_dir) else TURN_ON)
    if state["computers"]:
        raise LinkError(JOINED_ALREADY if state["computers"][0]["role"] == JOINED else IS_MAIN)


def add(conn: sqlite3.Connection, data_dir: Path, link_id: str, name: str, role: str, person: str, own: bool, key: str,
        address: str = "", port: int = 0, certificate: str = "", actor: str = "person") -> None:
    """Keep a connected computer. `own` is whether its person said yes themselves, so that lists that are only theirs
    may go too. The main computer keeps only a scrambled check of the joined one's key."""
    kept = hashlib.sha256(key.encode()).hexdigest() if role == MAIN else key
    with _lock:
        state = read(data_dir)
        state["computers"].append({"id": link_id, "name": name, "role": role, "person": person, "own": own, "key": kept,
                                   "address": address, "port": port, "certificate": certificate,
                                   "added": tls.now().isoformat(timespec="seconds")})
        with db.transaction(conn):
            conn.execute("INSERT INTO core__sync_peers (link_id, name) VALUES (?, ?) "
                         "ON CONFLICT(link_id) DO UPDATE SET name = excluded.name", (link_id, name))
            note(conn, "sync_joined", actor=actor, name=name)
            _write(data_dir, state)


def new_key() -> str:
    return secrets.token_urlsafe(32)


def known(data_dir: Path, key: str) -> dict | None:
    """The joined computer this key belongs to, or None. Nobody while Sync or Sign-in is off."""
    if not key or len(key) > 100 or not is_on(data_dir):
        return None
    given = hashlib.sha256(key.encode()).hexdigest()
    return next((c for c in read(data_dir)["computers"] if c["role"] == MAIN and hmac.compare_digest(c["key"], given)), None)


def main_computer(data_dir: Path) -> dict | None:
    """The main computer this one joined, or None."""
    return next((c for c in read(data_dir)["computers"] if c["role"] == JOINED), None)


def move(conn: sqlite3.Connection, data_dir: Path, address: str, port: int) -> None:
    """The main computer has another address now. Its certificate must still be the same one, so a wrong address
    reaches nobody."""
    with _lock:
        state = read(data_dir)
        for computer in state["computers"]:
            if computer["role"] == JOINED:
                computer.update(address=address, port=port)
                with db.transaction(conn):
                    note(conn, "sync_moved", name=computer["name"])
                    _write(data_dir, state)


def include_own(data_dir: Path, link_id: str) -> None:
    """A computer's person said yes themselves to the lists that are only theirs."""
    with _lock:
        state = read(data_dir)
        for computer in state["computers"]:
            if computer["id"] == link_id:
                computer["own"] = True
        _write(data_dir, state)


def take_off(conn: sqlite3.Connection, data_dir: Path, link_id: str) -> str | None:
    """Stop syncing with a computer from now on. Each keeps the records it has. Returns its name, or None."""
    from dashboard.core import sync_merge
    with _lock:
        state = read(data_dir)
        found = next((c for c in state["computers"] if c["id"] == link_id), None)
        if found is None:
            return None
        state["computers"].remove(found)
        with db.transaction(conn):
            sync_merge.forget(conn, link_id)
            note(conn, "sync_taken_off", name=found["name"])
            _write(data_dir, state)
        return found["name"]


def forget_joined(data_dir: Path) -> None:
    """After a new home certificate: no joined computer trusts this one any more, so each joins again."""
    with _lock:
        state = read(data_dir)
        left = [c for c in state["computers"] if c["role"] != MAIN]
        if left != state["computers"]:
            _write(data_dir, dict(state, computers=left))
