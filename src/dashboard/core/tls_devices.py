"""Other devices at home (decision 0377): whether this computer lets them in, on which home networks, the one-use pairing code held in memory, and the paired devices, each known only by a scrambled check of its own key."""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import secrets
import socket
import sqlite3
import sys
import threading
from datetime import timedelta
from pathlib import Path

from dashboard.core import db, tls, users, users_password as passwords, users_sign_in as sign_in
from dashboard.core.users_password import CODE_LETTERS
from dashboard.errors import PlainError

FILE = "devices.json"  # beside the certificates, on this computer only: an old backup never lets a device back in
HISTORY = "core__devices"  # history lines are kept in core__audit under this name, record_id 0
FIRST_PORT, PORTS = 8443, 10
CODE_LENGTH = 8  # about 40 bits, shown as two groups of four; five tries in ten minutes is no way to guess it
CODE_MINUTES = 10
CODE_TRIES = 5
MOST_DEVICES = 50
_lock = threading.RLock()

CODE_WRONG = ("That code did not work. It may be mistyped, used already or more than "
              f"{CODE_MINUTES} minutes old. After {CODE_TRIES} wrong tries it stops, and a new one is made on the main computer.")
TOO_MANY = f"There are {MOST_DEVICES} devices already. Turn off access for one you no longer use first. Nothing was changed."
TURN_ON_FIRST = "Turn on access for other devices first. Nothing was changed."
SIGN_IN_FIRST = ("Other devices at home needs Sign-in on first, so that each person signs in on their own device and "
                 "private lists stay private. Turn on Sign-in in Settings (everyone needs a password first), then come "
                 "back. Nothing was changed.")
ONE_PERSON = ("Other devices at home needs Sign-in on first, and Sign-in needs two or more people, each with a password. "
              "Only one person is on now. Add the other person in Who uses Dashboard Plus, give each a password, turn on "
              "Sign-in, then come back. Nothing was changed.")


class DeviceError(PlainError):
    """A pairing, or a change to who may connect, was refused."""


# ----- this computer's own file -----------------------------------------------------------------------------------

def _path(data_dir: Path) -> Path:
    return tls.folder(data_dir) / FILE


def _empty() -> dict:
    return {"on": False, "computer": "", "port": None, "networks": [], "devices": []}


def read(data_dir: Path | None) -> dict:
    """{on, computer, port, networks, devices}. A missing or damaged file means off with no devices."""
    if data_dir is None:
        return _empty()
    with _lock:
        try:
            found = json.loads(_path(data_dir).read_text(encoding="utf-8"))
            devices = [{k: str(d[k]) for k in ("id", "name", "hash", "paired", "seen")} for d in found["devices"]]
            port = found["port"]
            return {"on": found["on"] is True, "computer": str(found["computer"]),
                    "port": port if type(port) is int and 1024 <= port <= 65535 else None,
                    "networks": [str(ipaddress.ip_network(n)) for n in found["networks"]], "devices": devices}
        except (OSError, ValueError, KeyError, TypeError):
            return _empty()


def _write(data_dir: Path, state: dict) -> None:
    tls.write_private(_path(data_dir), json.dumps(state).encode())


def _note(conn: sqlite3.Connection, action: str, actor: str = "person", **after) -> None:
    """A line in history: what was done and a device's name; never a code, key, address or certificate."""
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) "
                 "VALUES (?, ?, ?, ?, 0, NULL, ?)",
                 (tls.now().isoformat(timespec="seconds"), actor, action, HISTORY, json.dumps(after, sort_keys=True)))


def history(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    return [{"at": r["at"], "actor": r["actor"], "action": r["action"], "name": json.loads(r["after"]).get("name", "")}
            for r in conn.execute("SELECT at, actor, action, after FROM core__audit WHERE table_name = ? "
                                  "ORDER BY id DESC LIMIT ?", (HISTORY, limit))]


def sign_in_problem(conn: sqlite3.Connection, data_dir: Path | None) -> str | None:
    """Why other devices cannot be used now because Sign-in is off (decision 0377), in plain words, or None. A paired
    device is always a signed-in person, never an owner by default, so private lists stay private."""
    if sign_in.is_on(data_dir):
        return None
    return SIGN_IN_FIRST if sign_in.offered(conn) else ONE_PERSON


# ----- on, off, and where -----------------------------------------------------------------------------------------

def _mac_number() -> str:
    """The number a Mac keeps for itself whatever it is called, or nothing."""
    import ctypes
    found = ctypes.create_string_buffer(16)
    try:
        return found.raw.hex() if ctypes.CDLL(None).gethostuuid(found, (ctypes.c_long * 2)(5, 0)) == 0 else ""
    except (OSError, AttributeError):
        return ""


def this_computer() -> str:
    """A scrambled mark of this computer, so a data folder carried to another one does not open a door there. A Mac's
    name is left out where its number is known: a Mac renames itself when the network has another of that name, and
    that would shut the door and end every sync (decision 0390)."""
    number = ""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as key:
                number = str(winreg.QueryValueEx(key, "MachineGuid")[0])
        elif sys.platform.startswith("linux"):
            number = Path("/etc/machine-id").read_text(encoding="utf-8").strip()
    except OSError:
        pass  # the name alone still tells most computers apart
    name = socket.gethostname().split(".")[0].lower()
    if sys.platform == "darwin":
        number = _mac_number()
        name = "mac" if number else name
    return hashlib.sha256(f"dashboard-plus|{name}|{number}".encode()).hexdigest()


def network_of(address: str) -> str:
    """The home network an address is on, as most home routers divide them."""
    return str(ipaddress.ip_network(f"{address}/24", strict=False))


def where(data_dir: Path | None, addresses: list[str]) -> dict:
    """{on, elsewhere, paused (Sign-in is off), open: addresses to answer on, new: addresses on a network nobody here said yes to}."""
    state = read(data_dir)
    elsewhere = state["on"] and not hmac.compare_digest(state["computer"], this_computer())
    known = [a for a in addresses if network_of(a) in state["networks"]]
    paused = state["on"] and not elsewhere and not sign_in.is_on(data_dir)  # Sign-in turned off: nobody is let in
    ready = state["on"] and not elsewhere and not paused
    return {"on": state["on"], "elsewhere": elsewhere, "paused": paused, "open": known if ready else [],
            "new": [a for a in addresses if a not in known] if ready else []}


def turn_on(conn: sqlite3.Connection, data_dir: Path, addresses: list[str]) -> None:
    """Let paired devices in on the networks this computer is on now, making the home certificate the first time. Also
    the yes for a new network, or for another computer the data folder was moved to."""
    with _lock:
        problem = sign_in_problem(conn, data_dir)
        if problem:
            raise DeviceError(problem)
        state = read(data_dir)
        here = this_computer()
        moved = state["computer"] != here
        found = tls.home(data_dir)
        if found is None or found["days_left"] < 0:
            tls.make_home(data_dir)
            state["devices"] = []  # none of them trusts the new certificate
        networks = [] if moved else state["networks"]
        networks += [n for n in dict.fromkeys(network_of(a) for a in addresses) if n not in networks]
        with db.transaction(conn):
            _note(conn, "devices_network" if state["on"] and not moved else "devices_on")
            _write(data_dir, dict(state, on=True, computer=here, networks=networks))


def turn_off(conn: sqlite3.Connection, data_dir: Path) -> bool:
    """Let nobody in. Paired devices stay in the list and can do nothing until it is turned on again."""
    with _lock:
        state = read(data_dir)
        if not state["on"]:
            return False
        with db.transaction(conn):
            _note(conn, "devices_off")
            _write(data_dir, dict(state, on=False, networks=[]))
        return True


def start_again(conn: sqlite3.Connection, data_dir: Path) -> None:
    """A new home certificate, for one that ends soon or a data folder somebody else may have copied. Every device is
    taken off the list, since none of them trusts the new one yet."""
    with _lock:
        state = read(data_dir)
        if not state["on"]:
            raise DeviceError(TURN_ON_FIRST)
        with db.transaction(conn):
            _note(conn, "devices_new_certificate")
            _write(data_dir, dict(state, devices=[]))
        tls.make_home(data_dir)


def keep_port(data_dir: Path, port: int) -> None:
    """Remember the port, so the address a device saved keeps working."""
    with _lock:
        state = read(data_dir)
        if state["on"] and state["port"] != port:
            _write(data_dir, dict(state, port=port))


# ----- the pairing code -------------------------------------------------------------------------------------------

def _plain(code) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum()) if isinstance(code, str) else ""


class Pairing:
    """The one pairing code that works now, in memory only: closing Dashboard Plus ends it. Making another replaces it,
    the right try uses it up, and the fifth wrong try stops it whoever made them, so guesses cannot be spread out."""

    def __init__(self) -> None:
        self._held: dict | None = None
        self._guard = threading.Lock()

    def make(self, name: str) -> str:
        """A fresh code for one device, whose name is decided here and not by whoever types the code."""
        code = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
        with self._guard:
            self._held = {"hash": hashlib.sha256(code.encode()).digest(), "name": name, "tries": 0,
                          "ends": tls.now() + timedelta(minutes=CODE_MINUTES)}
        return f"{code[:4]}-{code[4:]}"

    def waiting(self) -> dict | None:
        """{name, ends} of the code that works now, or None."""
        with self._guard:
            if self._held is not None and self._held["ends"] <= tls.now():
                self._held = None
            return {"name": self._held["name"], "ends": self._held["ends"]} if self._held else None

    def cancel(self) -> None:
        with self._guard:
            self._held = None

    def use(self, code) -> tuple[str | None, bool]:
        """(the device's name when the code is right, whether this wrong try stopped the code)."""
        given = hashlib.sha256(_plain(code[:60] if isinstance(code, str) else "").encode()).digest()
        with self._guard:
            held = self._held
            if held is None or held["ends"] <= tls.now():
                self._held = None
                return None, False
            if hmac.compare_digest(given, held["hash"]):
                self._held = None
                return held["name"], False
            held["tries"] += 1
            if held["tries"] >= CODE_TRIES:
                self._held = None
                return None, True
            return None, False


# ----- paired devices ---------------------------------------------------------------------------------------------

def check_room(data_dir: Path, name) -> str:
    """The name for a device about to be paired, or a refusal."""
    state = read(data_dir)
    if not state["on"]:
        raise DeviceError(TURN_ON_FIRST)
    if len(state["devices"]) >= MOST_DEVICES:
        raise DeviceError(TOO_MANY)
    try:
        return users.check_name(name)
    except users.UserError as error:
        raise DeviceError(str(error)) from error


def pair(conn: sqlite3.Connection, data_dir: Path, pairing: Pairing, code) -> str:
    """Use the code; returns the device's own key, given to it once and kept here only as a scrambled check."""
    problem = sign_in_problem(conn, data_dir)
    if problem:
        raise DeviceError(problem)
    name, stopped = pairing.use(code)
    if name is None:
        if stopped:
            with db.transaction(conn):
                _note(conn, "device_code_stopped", actor="system")
        raise DeviceError(CODE_WRONG)
    key, today = secrets.token_urlsafe(32), tls.now().isoformat(timespec="seconds")
    with _lock:
        state = read(data_dir)
        if not state["on"] or len(state["devices"]) >= MOST_DEVICES:
            raise DeviceError(CODE_WRONG)
        state["devices"].append({"id": secrets.token_hex(8), "name": name, "paired": today, "seen": today,
                                 "hash": hashlib.sha256(key.encode()).hexdigest()})
        with db.transaction(conn):
            _note(conn, "device_paired", name=name)
            _write(data_dir, state)
    return key


def known(data_dir: Path, key: str) -> dict | None:
    """The paired device this key belongs to, {id, name, first_today}, or None. The day it was last used is kept, not
    the time or the page."""
    if not key or len(key) > 100 or not sign_in.is_on(data_dir):  # with Sign-in off, no device is let in
        return None
    given, day = hashlib.sha256(key.encode()).hexdigest(), tls.now().isoformat(timespec="seconds")
    with _lock:
        state = read(data_dir)
        found = next((d for d in state["devices"] if hmac.compare_digest(d["hash"], given)), None)
        if found is None or not state["on"]:
            return None
        first = found["seen"][:10] != day[:10]
        if first:
            found["seen"] = day
            try:
                _write(data_dir, state)
            except OSError:
                pass  # a full or read-only drive does not keep a paired device out
        return {"id": found["id"], "name": found["name"], "first_today": first}


def listing(data_dir: Path) -> list[dict]:
    """The paired devices, newest first: {id, name, paired, seen}; never a key or its scrambled check."""
    return [{k: d[k] for k in ("id", "name", "paired", "seen")} for d in reversed(read(data_dir)["devices"])]


def take_off(conn: sqlite3.Connection, data_dir: Path, device_id: str) -> str | None:
    """Turn off a device's access, from its next press on. Returns its name, or None when it was not there."""
    with _lock:
        state = read(data_dir)
        found = next((d for d in state["devices"] if d["id"] == device_id), None)
        if found is None:
            return None
        state["devices"].remove(found)
        with db.transaction(conn):
            _note(conn, "device_off", name=found["name"])
            _write(data_dir, state)
        return found["name"]
