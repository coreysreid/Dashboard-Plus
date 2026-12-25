"""Sync between a household's computers, one sync (decision 0381): the joined computer asks, the main one compares, and each saves the other's changes; over TLS to one known home certificate, and safe to stop and start again at any point."""
from __future__ import annotations

import gzip
import hmac
import http.client
import json
import logging
import secrets
import sqlite3
import ssl
import threading
import zlib
from pathlib import Path

from dashboard.core import backups, db, records, settings, sync, sync_consent, sync_link as links, sync_merge as merging
from dashboard.core import tls, users
from dashboard.core.startup import database_path
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.sync")
PROTOCOL = 1
MOST_SENT = 16 * 1024 * 1024 - 1024  # packed, either way: what the door takes (web/tls_door.py), less a little
MOST_UNPACKED = 200 * 1024 * 1024
CONNECT_SECONDS, SECONDS = 15, 110  # to be let in, and to be answered
CLOCKS = (9, 10)  # what OpenSSL calls a certificate that is not valid yet, or not any more
_one_at_a_time = threading.Lock()

# What can go wrong, by the short word kept and sent: (whether it needs a person, the words).
PROBLEMS = {
    "unreachable": (False, "Could not reach {name}. Check that it is on, that Dashboard Plus is open and not locked there, and "
                           "that both computers are on the same home network. Nothing is lost: the next sync brings everything."),
    "slow": (False, "{name} did not finish answering in time. It may still be working on it, so wait a few minutes, then press "
                    "Sync now again. Nothing is lost."),
    "unfinished": (False, "The last sync was stopped before it finished. Nothing is lost, and nothing is there twice: the next "
                          "sync goes on from here."),
    "clock": (True, "The date or time looks wrong on this computer or on {name}, so the connection could not be checked and "
                    "nothing was sent. Set both to the right date and time, then press Sync now again."),
    "certificate": (True, "The computer at that address is not {name}, or it made a new home certificate. Nothing was sent. "
                          "Check the address, or take it off the list and join again."),
    "unknown": (True, "{name} does not know this computer any more, or its person is turned off there. Join again with a new code."),
    "paused": (True, "Sync, Sign-in or Other devices at home is off on {name}. Turn it on there."),
    "encryption": (True, "The records are encrypted on one of the two computers and not on the other, so nothing was sent. "
                         "Encrypt both, or neither."),
    "yes_here": (True, "The yes for this computer was lost, such as when a backup from before it was put back. Say yes again below."),
    "yes_there": (True, "{name} needs its owner to say yes again. Open Settings, Sync there."),
    "version": (True, "The two computers have different versions of Dashboard Plus. Update both to the same one."),
    "again": (False, "Something changed on one of the computers during the sync. Press Sync now again."),
    "large": (True, "Your lists are larger than one sync can carry (16 MB packed), so nothing was changed. Long notes take the "
                    "most room. Keep one long list only on each computer, in What your other computers get, then try again."),
    "odd": (True, "{name} sent something this computer did not understand, so nothing was saved. Update both computers to the "
                  "same version."),
    "locked": (False, "{name} is locked. Type its password there, and press Sync now again."),
    "saving_here": (False, "This computer could not save the sync, such as when its drive is full or being checked by another "
                           "program. Nothing is lost. Make some room, then press Sync now again."),
    "saving_there": (False, "{name} could not save the sync, such as when its drive is full or in use. Nothing is lost. Look at "
                            "that computer, then press Sync now again."),
    "busy": (False, "A sync is running already. Wait a moment."),
}


class SyncStopped(PlainError):
    """A sync stopped before it finished; `why` is a word of PROBLEMS. What was saved stays saved, and is right."""

    def __init__(self, why: str):
        self.why = why if why in PROBLEMS else "odd"
        super().__init__(self.why)


def words(why: str, name: str) -> str:
    return PROBLEMS[why][1].format(name=name) if why in PROBLEMS else ""


def needs_person(why: str) -> bool:
    return why in PROBLEMS and PROBLEMS[why][0]


def _now() -> str:
    return tls.now().isoformat(timespec="seconds")


# ----- both computers -------------------------------------------------------------------------------------------------

def registry_of(conn: sqlite3.Connection, loaded: list) -> dict:
    """Every list that is switched on here, whoever it belongs to; what may cross is worked out from it."""
    return records.build_registry(records.switched_on(loaded, settings.enabled_modules(conn)))


def _person(computer: dict) -> str | None:
    return computer["person"] if computer["own"] else None


def offered(conn, registry: dict, computer: dict) -> dict:
    """What this computer may exchange with a connected one now, or SyncStopped."""
    person = users.get(conn, computer["person"])
    if person is None or person["disabled_at"]:
        raise SyncStopped("unknown")
    consent = sync_consent.latest(conn, computer["id"])
    if consent is None:
        raise SyncStopped("yes_here")
    return merging.offers(conn, registry, _person(computer), consent["rules"])[0]


def _about(conn, data_dir: Path, mine: dict, link: str) -> dict:
    return {"protocol": PROTOCOL, "epoch": (sync.read_state(conn) or {}).get("epoch", 0), "turn": _turn(conn, link),
            "encrypted": db.is_encrypted(database_path(data_dir)),
            "lists": {name: offer.manifest() for name, offer in mine.items()}}


def _check_about(data_dir: Path, sent: dict) -> None:
    if sent["protocol"] != PROTOCOL:
        raise SyncStopped("version")
    if bool(sent["encrypted"]) != db.is_encrypted(database_path(data_dir)):
        raise SyncStopped("encryption")
    if type(sent["epoch"]) is not int:
        raise ValueError("epoch")


def _agreed_on(both: dict) -> dict:
    return {name: sorted(offer.fields) for name, offer in both.items()}


def _peer(conn, computer: dict) -> dict:
    conn.execute("INSERT OR IGNORE INTO core__sync_peers (link_id, name) VALUES (?, ?)", (computer["id"], computer["name"]))
    return dict(conn.execute("SELECT * FROM core__sync_peers WHERE link_id = ?", (computer["id"],)).fetchone())


def _turn(conn, link: str) -> str:
    """The random mark of the last sync saved here, or nothing. The main computer keeps the last two until the
    joined one says it saved, because it never heard the newest when a sync stopped at that moment."""
    row = conn.execute("SELECT value FROM core__sync_state WHERE key = ?", (f"turn:{link}",)).fetchone()
    return row[0] if row else ""


def _same_past(conn, computer: dict, both: dict, here: int, there: int, turn: str | None = None) -> bool:
    """Whether what was agreed before still holds: not after a backup was put back on either computer, nor after a data
    folder was copied back by hand, which only the `turn` the other computer names gives away (decision 0390). Then
    every difference is asked about, because nobody can say which side is the newer one."""
    peer = _peer(conn, computer)
    held = (peer["epoch_here"], peer["epoch_there"]) == (here, there)
    if turn is not None and turn not in _turn(conn, computer["id"]).split(" "):
        held = False
    merging.forget(conn, computer["id"], both if held else None)
    conn.execute("UPDATE core__sync_peers SET epoch_here = ?, epoch_there = ? WHERE link_id = ?", (here, there, computer["id"]))
    return held


def _result(conn, computer: dict, problem: str = "", done: bool = False) -> None:
    now = _now()
    conn.execute("UPDATE core__sync_peers SET tried_at = ?, problem = ?, synced_at = CASE WHEN ? THEN ? ELSE synced_at END "
                 "WHERE link_id = ?", (now, problem, done, now, computer["id"]))


def _marks(found) -> dict:
    """Marks as the other computer sent them: names with a short text or a number."""
    if not isinstance(found, dict) or len(found) > 500:
        raise ValueError("marks")
    for name, mark in found.items():
        if not isinstance(name, str) or not (mark is None or isinstance(mark, (int, float)) or
                                             isinstance(mark, str) and len(mark) <= 64):
            raise ValueError("marks")
    return found


def _entries(found, both: dict) -> list[dict]:
    """The other computer's entries about records of lists agreed on."""
    if not isinstance(found, list):
        raise ValueError("entries")
    return [e for e in found if e["list"] in both and merging.GLOBAL_ID.fullmatch(e["id"])]


# ----- the main computer answers -----------------------------------------------------------------------------------------

def answer(conn: sqlite3.Connection, loaded: list, data_dir: Path, computer: dict, step: str, sent: dict) -> bytes:
    """The main computer's packed reply to one step from a joined computer. Raises SyncStopped, and ValueError, KeyError or
    TypeError for something odd; whatever it raises, nothing of that step is kept."""
    registry = registry_of(conn, loaded)
    try:
        mine = offered(conn, registry, computer)
        _check_about(data_dir, sent)
    except SyncStopped as stop:
        with db.transaction(conn):
            _peer(conn, computer)
            _result(conn, computer, stop.why)
        raise SyncStopped("yes_there") if stop.why == "yes_here" else stop
    if step == "start":
        return pack(_about(conn, data_dir, mine, computer["id"]))
    store = records.Records(conn, registry)
    both = merging.in_both(store, mine, sent["lists"])
    if sent["both"] != _agreed_on(both):
        raise SyncStopped("again")
    if step == "exchange":
        first = not _synced(conn, computer)
        if first:
            backups.before_sync(data_dir)
        try:
            with db.transaction(conn):
                return pack(_exchange(store, data_dir, computer, both, sent))  # too large, and nothing is kept here either
        except SyncStopped as stop:
            with db.transaction(conn):
                _result(conn, computer, stop.why)
            raise
    with db.transaction(conn):
        return pack(_confirm(store, computer, both, sent))


def _synced(conn, computer: dict) -> bool:
    row = conn.execute("SELECT synced_at FROM core__sync_peers WHERE link_id = ?", (computer["id"],)).fetchone()
    return bool(row and row[0])


def _exchange(store, data_dir, computer: dict, both: dict, sent: dict) -> dict:
    conn, link = store.conn, computer["id"]
    marks = merging.Marks(link, both)
    here_now = (sync.read_state(conn) or {}).get("epoch", 0)
    given = sent["turn"]
    if not isinstance(given, str) or len(given) > 40 or " " in given:
        raise ValueError("turn")
    held, turn = _same_past(conn, computer, both, here_now, sent["epoch"], given), secrets.token_hex(8)
    sync.put_state(conn, f"turn:{link}", f"{given} {turn}")
    there = merging.from_wire(both, sent["records"])
    here = merging.state(conn, both)
    before = merging.read_marks(conn, merging.BASE, link)
    base = {key: dict(found) for key, found in before.items()}
    if held:
        for e in _entries(sent["unconfirmed"], both):
            base.setdefault((e["list"], e["id"]), {}).update(_marks(e["marks"]))
        for e in _entries(sent["keep"], both):  # choices made there: this computer's value was seen and turned down
            row, given = here[e["list"]].get(e["id"]), _marks(e["marks"])
            now = marks.all(e["list"], e["id"], row) if row else {}
            if given and (now == given if e["kind"] == "deleted" else all(now.get(f) == m for f, m in given.items())):
                base[(e["list"], e["id"])] = merging.agreed_after(base.get((e["list"], e["id"]), {}), given, e["kind"])
    mine, theirs, choices = merging.compare(marks, base, here, there)
    saved = merging.bring_in(store, marks, mine, f"computer:{link}")
    _agree(base, saved.done)
    asked = {(c["list"], c["id"]) for c in choices}
    for r in saved.refused:
        name, gid = r["list"], r["id"]
        if (name, gid) in asked or r["why"] == "parent":
            continue  # it waits for the record it belongs to, which has its own line
        if r["why"] == "used":
            choices.append(merging.deleted_choice(marks, name, gid, here[name][gid], there[name][gid], "used"))
        else:
            choices.append({"list": name, "id": gid, "detail": "", "kind": "refused", "reason": "rule_main"})
    merging.write_marks(conn, merging.BASE, link, base, before)
    waiting = merging.write_choices(conn, link, choices, "here", _now())
    _result(conn, computer, "unfinished")  # until the other one says that it saved its part
    return {"turn": turn, "changes": theirs, "choices": choices, "saved": len({(d["list"], d["id"]) for d in saved.done}), "waiting": waiting}


def _agree(base: dict, done: list) -> None:
    for d in done:
        found = base.setdefault((d["list"], d["id"]), {})
        found.update(d["marks"])
        if d["marks"].get(merging.GONE) == 1:
            found.pop(merging.FORCE, None)


def _confirm(store, computer: dict, both: dict, sent: dict) -> dict:
    """The joined computer saved the changes: remember that, what it could not save, and that this sync is done."""
    conn, link = store.conn, computer["id"]
    before = merging.read_marks(conn, merging.BASE, link)
    base = {key: dict(found) for key, found in before.items()}
    done = _entries(sent["done"], both)
    _agree(base, [dict(e, marks=_marks(e["marks"])) for e in done])
    merging.write_marks(conn, merging.BASE, link, base, before)
    for e in _entries(sent["refused"], both):
        used = e["why"] == "used"
        conn.execute(f"INSERT OR IGNORE INTO {merging.CHOICES} (link_id, list_name, global_id, kind, reason, theirs, marks, "
                     "found_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (link, e["list"], e["id"], "deleted" if used else "refused", "used" if used else "rule_joined",
                      "false" if used else "null", json.dumps(_marks(e["marks"]) if used else {}, sort_keys=True), _now()))
    waiting = conn.execute(f"SELECT COUNT(*) FROM {merging.CHOICES} WHERE link_id = ? AND keep = 0", (link,)).fetchone()[0]
    sync.put_state(conn, f"turn:{link}", _turn(conn, link).split(" ")[-1])  # it has the newest: an older one is an old copy
    _result(conn, computer, done=True)
    links.note(conn, "sync_done", "system", name=computer["name"], got=int(sent["saved"]), sent=len(done), waiting=waiting)
    return {}


# ----- the joined computer asks ---------------------------------------------------------------------------------------------

def _context(certificate: str) -> ssl.SSLContext:
    """Trust one home certificate and nothing else, not even the certificates this computer trusts for websites."""
    found = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    found.minimum_version = ssl.TLSVersion.TLSv1_2
    found.load_verify_locations(cadata=certificate)
    return found


def _ask(address: str, port: int, certificate: str, path: str, sent: dict, key: str = "") -> dict:
    """One question to the main computer over TLS, and its answer."""
    body = _squeeze(sent)
    asking = http.client.HTTPSConnection(address, port, timeout=CONNECT_SECONDS, context=_context(certificate))
    let_in = False
    try:
        asking.connect()
        let_in = True
        asking.sock.settimeout(SECONDS)
        asking.request("POST", path, body, {"Content-Type": "application/json", "Content-Encoding": "gzip",
                                            "Origin": f"https://{address}:{port}", "Authorization": f"Bearer {key}"})
        reply = asking.getresponse()
        data, status = reply.read(MOST_SENT + 1), reply.status
    except ssl.SSLCertVerificationError as error:
        raise SyncStopped("clock" if error.verify_code in CLOCKS else "certificate") from error
    except TimeoutError as error:
        raise SyncStopped("slow" if let_in else "unreachable") from error
    except (OSError, http.client.HTTPException) as error:
        raise SyncStopped("unreachable") from error
    finally:
        asking.close()
    if len(data) > MOST_SENT:
        raise SyncStopped("large")
    if status == 403 and not data.startswith(b"\x1f\x8b"):
        raise SyncStopped("paused")  # the door's own page: Sign-in is off there
    try:
        found = unpack(data)
    except ValueError as error:
        raise SyncStopped("odd") from error
    if status != 200:
        raise SyncStopped(str(found.get("problem", "odd")))
    return found


def _squeeze(found: dict) -> bytes:
    plain = json.dumps(found).encode()
    packed = gzip.compress(plain, 6)
    if len(packed) > MOST_SENT or len(plain) > MOST_UNPACKED:
        raise SyncStopped("large")
    return packed


def pack(found: dict) -> bytes:
    """An answer as it is sent, or SyncStopped when it is more than one sync can carry."""
    return _squeeze(found)


def unpack(data: bytes) -> dict:
    """What `pack` made, or ValueError; never more than one computer should have to hold."""
    reader = zlib.decompressobj(31)
    try:
        plain = reader.decompress(data, MOST_UNPACKED)
        found = json.loads(plain) if not reader.unconsumed_tail and reader.eof else None
    except (zlib.error, UnicodeDecodeError, RecursionError) as error:
        raise ValueError("not readable") from error
    if not isinstance(found, dict):
        raise ValueError("not readable")
    return found


def join(conn: sqlite3.Connection, loaded: list, data_dir: Path, address, code, person: dict, shown: dict) -> dict:
    """Join the main computer at an address with its code. `person` is who this computer belongs to and says yes, to
    what `shown` says it will send. The main computer's certificate is checked against the code before anything is sent."""
    links.check_can_join(data_dir)
    secret, mark = links.split_code(code)
    address, port = links.split_address(address)
    der = _certificate(address, port)
    if not hmac.compare_digest(links.certificate_mark(der), mark):
        raise links.LinkError(links.NOT_THAT_ONE)
    certificate = ssl.DER_cert_to_PEM_cert(der)
    registry = merging.lists_for(conn, registry_of(conn, loaded), person["uid"])
    blocks = sync.before_pairing(conn, registry, every_list=False)
    if blocks or shown != rules_now(conn, registry):
        raise links.LinkError("Your sharing choices changed, or are not all answered. Look at this page again. Nothing was changed.")
    try:
        given = _ask(address, port, certificate, "/connect/computer", {"code": secret})
        link_id, key, theirs = given["id"], given["key"], links.check_name(given["name"])
        if not links.LINK_ID.fullmatch(link_id) or not isinstance(key, str) or len(key) > 100:
            raise ValueError("answer")
    except SyncStopped as stop:
        raise links.LinkError(links.CODE_WRONG if stop.why == "unknown" else words(stop.why, "the main computer")) from stop
    except (KeyError, TypeError, ValueError) as error:
        raise links.LinkError(words("odd", "The main computer")) from error
    sync_consent.record(conn, registry, theirs, person["name"], pairing_id=link_id, joining=True, every_list=False)
    links.add(conn, data_dir, link_id, theirs, links.JOINED, person["uid"], True, key, address, port, certificate)
    return links.main_computer(data_dir)


def rules_now(conn, registry: dict) -> dict:
    from dashboard.core import sync_sharing
    return sync_sharing.current(conn, registry)


def _certificate(address: str, port: int) -> bytes:
    """The home certificate the computer at an address gives anybody. Not trusted until the code says it is the right one."""
    asking = http.client.HTTPConnection(address, port, timeout=15)
    try:
        asking.request("GET", "/connect/home-certificate.crt")
        reply = asking.getresponse()
        der = reply.read(20_001)
    except (OSError, http.client.HTTPException) as error:
        raise links.LinkError(words("unreachable", "that computer").replace(" Nothing is lost: the next sync brings everything.", "")
                              + " Nothing was changed.") from error
    finally:
        asking.close()
    if reply.status != 200 or not 200 < len(der) <= 20_000:
        raise links.LinkError(links.NOT_THAT_ONE)
    return der


def run(loaded: list, data_dir: Path, extra_backup_dir: Path | None = None) -> dict:
    """One whole sync with the main computer: {saved, sent, waiting}. Raises SyncStopped, after keeping why. Stopping at
    any point loses nothing: each computer saves in one transaction, and the next sync starts from what is there."""
    computer = links.main_computer(data_dir)
    if computer is None or not links.is_on(data_dir):
        raise SyncStopped("paused")
    if not _one_at_a_time.acquire(blocking=False):
        raise SyncStopped("busy")
    path = database_path(data_dir)
    try:
        with db.gate(path).shared():
            conn = db.connect(path)
            try:
                return _run(conn, loaded, data_dir, computer, extra_backup_dir)
            except (KeyError, TypeError, ValueError, AttributeError, OSError, sqlite3.Error, PlainError) as error:
                stop = error if isinstance(error, SyncStopped) else SyncStopped(
                    "saving_here" if isinstance(error, (OSError, sqlite3.Error, PlainError)) else "odd")
                log.warning("A sync stopped (%s, %s)", stop.why, type(error).__name__)
                try:
                    with db.transaction(conn):
                        _peer(conn, computer)
                        _result(conn, computer, stop.why)
                except sqlite3.Error:
                    pass  # the drive that could not take the sync may not take this line either
                raise stop from error
            finally:
                conn.close()
    finally:
        _one_at_a_time.release()


def _run(conn, loaded, data_dir, computer: dict, extra_backup_dir) -> dict:
    registry, link = registry_of(conn, loaded), computer["id"]
    store, mine = records.Records(conn, registry), offered(conn, registry, computer)

    def ask(step: str, sent: dict) -> dict:
        return _ask(computer["address"], computer["port"], computer["certificate"], f"/sync/{step}", sent, computer["key"])

    with db.transaction(conn):
        _peer(conn, computer)
        _result(conn, computer, "unfinished")  # what this computer says if it is switched off before the end
    about = _about(conn, data_dir, mine, link)
    main = ask("start", about)
    _check_about(data_dir, main)
    both = merging.in_both(store, mine, main["lists"])
    about["both"], marks = _agreed_on(both), merging.Marks(link, both)
    with db.transaction(conn):
        _same_past(conn, computer, both, about["epoch"], main["epoch"])
    if not _synced(conn, computer):
        backups.before_sync(data_dir, extra_backup_dir)
    unconfirmed = [{"list": k[0], "id": k[1], "marks": m}
                   for k, m in merging.read_marks(conn, merging.UNCONFIRMED, link).items()]
    keep = [{"list": r["list_name"], "id": r["global_id"], "kind": r["kind"], "marks": json.loads(r["marks"])}
            for r in conn.execute(f"SELECT * FROM {merging.CHOICES} WHERE link_id = ? AND keep = 1", (link,))]
    reply = ask("exchange", dict(about, records=merging.to_wire(merging.state(conn, both)), unconfirmed=unconfirmed, keep=keep))
    changes, choices = _entries(reply["changes"], both), _entries(reply["choices"], both)
    with db.transaction(conn):
        saved = merging.bring_in(store, marks, changes, f"computer:{link}")
        found: dict = {}
        _agree(found, saved.done)
        conn.execute(f"DELETE FROM {merging.UNCONFIRMED} WHERE link_id = ?", (link,))  # the main computer has those now
        merging.write_marks(conn, merging.UNCONFIRMED, link, found)
        asked = {(c["list"], c["id"]) for c in choices}
        refused = [r for r in saved.refused if r["why"] != "parent" and (r["list"], r["id"]) not in asked]
        choices += [{"list": r["list"], "id": r["id"], "detail": "", "kind": "deleted" if r["why"] == "used" else "refused",
                     "reason": "used" if r["why"] == "used" else "rule_joined", "here": True,
                     "marks_here": {merging.GONE: 1} if r["why"] == "used" else {}} for r in refused]
        waiting = merging.write_choices(conn, link, choices, "there", _now())
        sync.put_state(conn, f"turn:{link}", str(reply["turn"])[:40])
    done = [{"list": k[0], "id": k[1], "marks": m} for k, m in found.items()]
    ask("confirm", dict(about, done=done, refused=refused, saved=int(reply["saved"])))
    with db.transaction(conn):
        conn.execute(f"DELETE FROM {merging.UNCONFIRMED} WHERE link_id = ?", (link,))
        _result(conn, computer, done=True)
        links.note(conn, "sync_done", "system", name=computer["name"], got=len(done), sent=int(reply["saved"]), waiting=waiting)
    return {"saved": len(done), "sent": int(reply["saved"]), "waiting": waiting}
