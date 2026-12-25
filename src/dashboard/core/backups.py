"""Automatic backups: one a day, one at every safe close, kept in two places."""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import sqlite3
import sys
from contextlib import closing
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path, PurePath

from dashboard.core import db, encryption
from dashboard.data_location import mac_application_support

log = logging.getLogger("dashboard.backups")
KEEP = {"daily": 14, "close": 10, "before-update": 5, "before-move": 5, "before-tidy": 30, "before-sync": 5, "before-repair": 10}
STATUS_FILE = "status.json"  # in the data folder's backups folder: how the last backup went
KINDS = "daily|close|before-update|before-restore|before-undo|before-move|before-tidy|before-sync|before-repair"
MADE_NAME = re.compile(rf"^({KINDS})-[0-9][0-9-]*\.db$")  # exactly the names this program gives its backups
MAC_FOLDER_NAME = "Dashboard Plus Backups"  # beside "Dashboard Plus", so it is outside the Mac app's data folder
EARLIER_MAC_FOLDER = "~/.local/share/dashboard-plus/backups"  # the hidden folder used before decision 0327


def default_extra_dir(platform: str | None = None, home: PurePath | None = None) -> PurePath:
    """A second backup folder on the computer itself (decision 0006), outside the data folder. On a Mac it is in
    this account's Application Support folder (decision 0327). `platform` and `home` are for tests."""
    platform = sys.platform if platform is None else platform
    if platform == "win32" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "Dashboard Plus" / "backups"
    home = Path.home() if home is None else home
    if platform == "darwin":
        return mac_application_support(home).with_name(MAC_FOLDER_NAME)
    return _hidden_folder(home)


def _hidden_folder(home: PurePath) -> PurePath:
    return home / ".local" / "share" / "dashboard-plus" / "backups"


def earlier_extra_dir(extra_dir: PurePath | None, platform: str | None = None,
                      home: PurePath | None = None) -> PurePath | None:
    """On a Mac, the hidden folder second copies went to before decision 0327; otherwise None. Nothing in it is
    ever changed: it is only read, to list its copies until the new folder has one and to say where they are."""
    platform = sys.platform if platform is None else platform
    if platform != "darwin" or extra_dir is None or extra_dir != default_extra_dir(platform, home):
        return None
    return _hidden_folder(Path.home() if home is None else home)


def count_copies(folder: Path) -> int:
    """How many backups this program made are in a folder; 0 when it is missing or cannot be read."""
    try:
        return sum(1 for p in Path(folder).iterdir() if MADE_NAME.match(p.name))
    except OSError:
        return 0


def backup_dirs(data_dir: Path, extra_dir: Path | None) -> list[Path]:
    dirs = [Path(data_dir) / "backups"]
    if extra_dir is not None:
        dirs.append(Path(extra_dir))
    return dirs


FOLDER_ID = re.compile(r"[0-9a-f]{12}")


def _write(data_dir: Path, extra_dir: Path | None, filename: str) -> list[Path]:
    """Copy the database into every backup folder; a failing second copy is logged, not fatal.

    The household can switch the second copy off in Settings (`backups.second_copy`).
    """
    written: list[Path] = []
    path = Path(data_dir) / "dashboard.db"
    with db.gate(path).shared():  # never while a restore is swapping the file (decision 0079)
        conn = db.connect(path)
        try:
            extra_dir = second_folder(conn, extra_dir)
            second: dict = {"state": "off"}
            for i, folder in enumerate(backup_dirs(data_dir, extra_dir)):
                try:
                    written.append(db.backup_to(conn, folder / filename))
                    if i == 1:
                        second = {"state": "ok", "folder": str(folder)}
                except Exception as error:  # noqa: BLE001 - the main copy must not depend on the second
                    if i == 0:
                        _record_main_failure(data_dir, error)  # the household is told on Home, not only in a log (0398)
                        raise
                    log.warning("The second backup copy could not be written (%s)", _reason(error))
                    second = {"state": "failed", "folder": str(folder), "reason": _reason(error)}
        finally:
            conn.close()
    _record(data_dir, filename, second)
    for folder in backup_dirs(data_dir, extra_dir):
        prune(folder)
    return written


def second_folder(conn, extra_dir: Path | None, make: bool = True) -> Path | None:
    """This data folder's own sub-folder of the second backup folder, or None when the second copy is off.

    Each data folder keeps its second copies in its own sub-folder, so two copies of the program on one
    computer never overwrite each other's backups. With `make` False nothing is written: a data folder
    that has no sub-folder name yet has no second copies, and None is returned."""
    from dashboard.core import settings

    if extra_dir is None or not settings.get(conn, "backups.second_copy", True):
        return None
    folder_id = settings.get(conn, "backups.folder_id")
    if not isinstance(folder_id, str) or not FOLDER_ID.fullmatch(folder_id):
        # Only a name this program made: anything else (such as "../" or a full path) could
        # send the backup, and the clearing out of old ones, somewhere else (security review).
        if not make:
            return None
        folder_id = secrets.token_hex(6)
        settings.put(conn, "backups.folder_id", folder_id)
    return Path(extra_dir) / folder_id


def _reason(error: Exception) -> str:
    """A short, plain reason a copy failed, for the Settings page."""
    if isinstance(error, PermissionError):
        return "the folder could not be written to (no permission)"
    if isinstance(error, OSError) and getattr(error, "errno", None) == 28:
        return "the disk is full"
    if isinstance(error, OSError):
        return "the folder could not be written to"
    return "an unexpected problem"


def _record(data_dir: Path, filename: str | None, second: dict) -> None:
    """Remember how this backup went, so the household can see a failed second copy. With no `filename` only a
    second copy was made, and what is known of the main one is kept."""
    now = datetime.now().isoformat(timespec="seconds")
    found = status(data_dir)
    previous, main = found.get("second", {}), {"file": filename, "at": now} if filename else found.get("main", {})
    second = dict(second, at=now)
    if second["state"] == "ok":
        second["last_ok"] = now
    elif previous.get("last_ok"):
        second["last_ok"] = previous["last_ok"]
    path = Path(data_dir) / "backups" / STATUS_FILE
    try:
        path.write_text(json.dumps({"main": main, "second": second}, indent=1),
                        encoding="utf-8")
    except OSError:
        log.warning("Could not record how the backup went")


def _record_main_failure(data_dir: Path, error: Exception) -> None:
    """Remember that the copy in the data folder could not be made (a full or read-only drive), with the reason in plain
    words. The next copy that is made takes the note away (decision 0398)."""
    found = status(data_dir)
    found["main_failed"] = {"at": datetime.now().isoformat(timespec="seconds"), "reason": _reason(error)}
    try:
        (Path(data_dir) / "backups" / STATUS_FILE).write_text(json.dumps(found, indent=1), encoding="utf-8")
    except OSError:
        log.warning("Could not record that the backup failed")


def status(data_dir: Path) -> dict:
    """How the last backup went: {"main": {...}, "second": {"state": "ok" | "failed" | "off", ...}}."""
    try:
        return json.loads((Path(data_dir) / "backups" / STATUS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def daily(data_dir: Path, extra_dir: Path | None = None, today: date | None = None) -> list[Path]:
    """Make today's backup if there is not one yet. Returns the files written (empty if done already)."""
    name = f"daily-{(today or date.today()).isoformat()}.db"
    done = (Path(data_dir) / "backups" / name).exists()
    if done and status(data_dir).get("second", {}).get("state") != "failed":
        # Already made today (a failed second copy is tried again).
        return [] if earlier_extra_dir(extra_dir) is None else _first_in_new_folder(data_dir, extra_dir, name)
    return _write(data_dir, extra_dir, name)


def _first_in_new_folder(data_dir: Path, extra_dir: Path, filename: str) -> list[Path]:
    """On a Mac whose second copies just moved (decision 0327), put a first copy in the new folder now instead of
    tomorrow. Does nothing once the new folder has a copy, or while the second copy is switched off; today's copy
    in the data folder and every earlier second copy are left as they are."""
    path = Path(data_dir) / "dashboard.db"
    with db.gate(path).shared():
        conn = db.connect(path)
        try:
            folder = second_folder(conn, extra_dir)
            if folder is None or count_copies(folder):
                return []
            try:
                written = [db.backup_to(conn, folder / filename)]
                second = {"state": "ok", "folder": str(folder)}
            except Exception as error:  # noqa: BLE001 - said on Settings and Home, and tried again
                log.warning("The first second copy in the new folder could not be written (%s)", _reason(error))
                written, second = [], {"state": "failed", "folder": str(folder), "reason": _reason(error)}
        finally:
            conn.close()
    _record(data_dir, None, second)
    return written


def on_close(data_dir: Path, extra_dir: Path | None = None) -> list[Path]:
    """Back up as the program closes safely."""
    return _write(data_dir, extra_dir, f"close-{datetime.now():%Y%m%d-%H%M%S}.db")


def before_move(data_dir: Path, extra_dir: Path | None = None) -> list[Path]:
    """Back up just before a reminder is moved between lists or moved back (decision 0117)."""
    return _write(data_dir, extra_dir, f"before-move-{datetime.now():%Y%m%d-%H%M%S}.db")


def before_repair(data_dir: Path, extra_dir: Path | None = None) -> list[Path]:
    """Back up just before a repair on "Is my data healthy?" (decision 0382), so it can be undone by restoring."""
    return _write(data_dir, extra_dir, f"before-repair-{datetime.now():%Y%m%d-%H%M%S}.db")


def before_tidy(data_dir: Path, extra_dir: Path | None = None) -> list[Path]:
    """Back up just before a sensitive detail is tidied or a tidy is undone or forgotten (decision 0141).

    Thirty are kept, so the copy from before a household's first tidy outlasts a long tidying session."""
    return _write(data_dir, extra_dir, f"before-tidy-{datetime.now():%Y%m%d-%H%M%S-%f}.db")


def before_sync(data_dir: Path, extra_dir: Path | None = None) -> list[Path]:
    """Back up just before the first sync with another computer (decision 0381)."""
    return _write(data_dir, extra_dir, f"before-sync-{datetime.now():%Y%m%d-%H%M%S-%f}.db")


def prune(folder: Path) -> None:
    """Keep the newest few of each kind of backup; never delete the newest one. A renamed copy, such as
    "daily-2026-06-01 (1).db", was put there by a person, so it is never cleared out (decision 0327)."""
    for kind, keep in KEEP.items():
        files = sorted(p for p in Path(folder).glob(f"{kind}-*.db") if MADE_NAME.match(p.name))
        for old in files[:-keep]:
            try:
                old.unlink()
            except OSError:
                log.warning("Could not remove old backup %s", old.name)


def _moment(text) -> datetime | None:
    """A time kept in the database, as this computer's own clock time, or None if it is not a time."""
    try:
        found = datetime.fromisoformat(text)
        return found.astimezone().replace(tzinfo=None) if found.tzinfo else found
    except (TypeError, ValueError, OverflowError, OSError):
        return None


@lru_cache(maxsize=512)
def _read_times(path: str, size: int, changed: int) -> tuple[datetime | None, datetime | None]:
    """(when a copy was made, the last change recorded in it), read from inside it without changing it. The size
    and change time are only there so that an unchanged file is read once. An encrypted copy says when it was made in
    the open, so its keys are not needed (decision 0376)."""
    try:
        if db.is_encrypted(Path(path)):
            head = encryption.read_head(Path(path))
            return _moment(head.made) if head.made else None, None
        with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            made = conn.execute("SELECT value FROM core__settings WHERE key = ?", (db.MADE_AT,)).fetchone()
            if made and (moment := _moment(json.loads(made[0]))):
                return moment, None
            last = [conn.execute(f"SELECT MAX({column}) FROM {table}").fetchone()[0] for table, column in
                    (("core__settings", "updated_at"), ("core__migrations", "applied_at"), ("core__audit", "at"))]
    except (sqlite3.Error, OSError, ValueError, encryption.EncryptionError):
        return None, None
    return None, max((m for m in map(_moment, last) if m), default=None)


def made(path: Path) -> tuple[datetime, str]:
    """When a backup was made, and where that is known from (decision 0327): "inside" (the time kept in the copy),
    "change" (a copy from before that was kept: the last change recorded in it) or "file" (it cannot be read)."""
    info = Path(path).stat()
    inside, change = _read_times(str(path), info.st_size, info.st_mtime_ns)
    if inside:
        return inside, "inside"
    return (change, "change") if change else (datetime.fromtimestamp(info.st_mtime), "file")


def latest(data_dir: Path) -> tuple[str, datetime] | None:
    """The newest backup in the data folder, as (file name, time made). One with no made time inside goes by its
    file time here: its last change can be days before it was made."""
    found = []
    for path in (Path(data_dir) / "backups").glob("*.db"):
        moment, source = made(path)
        written = datetime.fromtimestamp(path.stat().st_mtime)
        found.append((moment if source == "inside" else written, written, path.name))
    if not found:
        return None
    moment, _, name = max(found)
    return name, moment
