"""Starting well on every computer (decision 0386): one start at a time, a data folder that can be written to, opening the browser or saying the address, and how to open the program again in this system's own words."""
from __future__ import annotations

import hashlib
import os
import secrets
import sys
import webbrowser
from contextlib import contextmanager
from pathlib import Path, PurePath

from dashboard import data_location
from dashboard.errors import PlainError

LOCK_FILE = "starting.lock"  # in the data folder's run folder: held while a copy of the program is starting or running
LOCK_AT = 1 << 20  # the byte that is locked, far past the end of the empty file, so copying the folder is never blocked


class StartError(PlainError):
    """Dashboard Plus cannot start here, and the message says what to do about it."""


def run_mark(session_key: str) -> str:
    """A short mark that says which run is answering, without giving away its session key."""
    return hashlib.sha256(b"dashboard-plus-run:" + session_key.encode()).hexdigest()[:16]


def prepare_folder(data_dir: Path) -> None:
    """Make the data folder and check that it can be written to, before anything else is tried in it."""
    data_dir = Path(data_dir)
    trial = data_dir / f".can-write-{secrets.token_hex(4)}"
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        trial.write_bytes(b"")
    except OSError as error:
        if getattr(error, "errno", None) == 28:
            raise StartError("The disk or USB stick is full, so your records could not be opened safely. "
                             "Make some room on it, then open Dashboard Plus again.") from error
        raise StartError(f"Dashboard Plus cannot save anything in its data folder: {data_dir}\n"
                         "Move the whole Dashboard Plus folder somewhere of your own, such as Documents or a USB stick "
                         "that is not write-protected, then open it again.") from error
    finally:
        try:
            trial.unlink(missing_ok=True)
        except OSError:
            pass


def _lock(handle) -> bool:
    """Take the lock without waiting. True too where the drive has no locks: then nothing can be known."""
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(LOCK_AT)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, PermissionError):
        return False
    except OSError:
        return True
    return True


@contextmanager
def only_one(data_dir: Path):
    """Hold this data folder while the program starts and runs; gives False if another copy already holds it. The
    system lets go by itself when a program ends, even after a crash or a pulled plug, so it is never left behind."""
    path = Path(data_dir) / "run" / LOCK_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(path, "ab")
    except OSError:
        yield True
        return
    try:
        yield _lock(handle)
    finally:
        handle.close()


def open_page(url: str) -> bool:
    """Open the browser at this address. False when no browser could be opened."""
    try:
        return bool(webbrowser.open(url))
    except Exception:  # noqa: BLE001 - whatever went wrong, the address is printed instead
        return False


def show_page(launch_url: str, open_browser: bool) -> None:
    """Open the page, and say what to do if it does not appear. The address carries this run's key, so it only works
    until Save and exit; it is printed only when the browser did not open."""
    if open_browser and open_page(launch_url):
        print("Your browser is opening it now. If no page appears, " + how_to_open(again=True) + ".")
        return
    if open_browser:
        print("Your browser did not open by itself. Copy this whole address into it:")
    else:
        print("Open this whole address in your browser:")
    print(f"  {launch_url}")


def how_to_open(again: bool = False, platform: str | None = None, package_file: PurePath | None = None) -> str:
    """How a person opens the program on this system, to follow a comma: 'double-click Open Dashboard again'."""
    platform = sys.platform if platform is None else platform
    more = " again" if again else ""
    if data_location.app_bundle(package_file) is not None:
        return f"open Dashboard Plus{more} from your Applications folder"
    if platform.startswith("linux"):
        return f"run open-dashboard.sh{more}, or choose Dashboard Plus{more} in your applications menu"
    return f"double-click Open Dashboard{more} in the Dashboard Plus folder"
