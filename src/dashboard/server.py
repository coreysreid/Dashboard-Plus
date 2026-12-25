"""Start and stop the local web server, and remember how to reach it."""
from __future__ import annotations

import http.client
import json
import logging
import os
import secrets
import signal
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from waitress import create_server

from dashboard import launching
from dashboard.core import backups, db, encryption_store, helper_address, startup
from dashboard.web.app import create_app
from dashboard.web.encryption_unlock import Front
from dashboard.web.tls_door import IN_MEMORY, Door

HOST = "127.0.0.1"
STARTING_SECONDS = 90  # how long a second copy waits for the first one to finish starting (decision 0386)
log = logging.getLogger("dashboard.server")
# Asks only this computer, and never through a proxy: Windows and Mac pass on the household's proxy settings (an office or
# school computer has one), and a proxy would be asked for 127.0.0.1, answer "not found" and make a running copy look closed.
_OWN_COMPUTER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@dataclass
class RunState:
    """What a second copy of the program needs to find or close the running one."""
    port: int
    token: str
    pid: int
    session: str = ""

    @property
    def url(self) -> str:
        return f"http://{HOST}:{self.port}/"

    @property
    def launch_url(self) -> str:
        """The address to open in the browser: it carries the session key once."""
        return f"{self.url}?key={self.session}"


def state_file(data_dir: Path) -> Path:
    """Where the running program records its port and close token."""
    return Path(data_dir) / "run" / "dashboard.json"


def read_state(data_dir: Path) -> RunState | None:
    """Return the recorded run state, or None if there is none or it is unreadable."""
    try:
        raw = json.loads(state_file(data_dir).read_text(encoding="utf-8"))
        return RunState(port=int(raw["port"]), token=str(raw["token"]), pid=int(raw["pid"]),
                        session=str(raw.get("session", "")))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def is_responding(state: RunState, timeout: float = 1.0) -> bool:
    """True if this very run is answering at the recorded port. After a crash another program, or Dashboard Plus on
    another data folder, may have been given the same port: that is not this one, and is never sent its keys (0386)."""
    try:
        with _OWN_COMPUTER.open(state.url + "api/ping", timeout=timeout) as response:
            found = json.loads(response.read(4096))
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        return False
    if not isinstance(found, dict) or found.get("ok") is not True:
        return False
    return "run" not in found or found["run"] == launching.run_mark(state.session)  # a version before 2.0 sends none


def setup_logging(data_dir: Path) -> logging.Handler:
    """Send technical details to a log file in the data folder, never to the screen.

    The caller must pass the returned handler to `release_logging` when it stops,
    so the file is closed and the drive can be unplugged (or the folder deleted).
    """
    logs = Path(data_dir) / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(logs / "dashboard.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    return handler


def release_logging(handler: logging.Handler) -> None:
    """Stop writing to the log file and close it."""
    logging.getLogger().removeHandler(handler)
    handler.close()


def serve(data_dir: Path, open_browser: bool = True, ready: threading.Event | None = None,
          modules_dir: Path | None = None, extra_backup_dir: Path | None = None, keys_dir: Path | None = None) -> None:
    """Run the dashboard until a safe close is requested. Blocks until then.

    `extra_backup_dir` is the second backup folder on the computer (decision 0006);
    None means backups are kept in the data folder only. `keys_dir` is where a Secret Key may be remembered
    on this computer (decision 0376); None means it is never offered.
    """
    data_dir = Path(data_dir)
    launching.prepare_folder(data_dir)
    deadline, waited = time.monotonic() + STARTING_SECONDS, False
    while not _open_the_running_one(data_dir, open_browser, ready):
        with launching.only_one(data_dir) as first:
            if first:
                handler = setup_logging(data_dir)
                try:
                    _serve(data_dir, open_browser, ready, modules_dir, extra_backup_dir, keys_dir)
                finally:
                    release_logging(handler)
                return
        # Opened twice in a row, or again before the last copy had finished closing (decision 0386).
        if not waited:
            print("Another copy of Dashboard Plus is still starting or closing. Waiting for it...")
            waited = True
        if time.monotonic() > deadline:
            raise launching.StartError(
                "Another copy of Dashboard Plus has these records open, but it is not answering. Wait a minute and try "
                "again. If this keeps happening, restart the computer; your records are safe.")
        time.sleep(0.5)


def _open_the_running_one(data_dir: Path, open_browser: bool, ready: threading.Event | None) -> bool:
    """If these records are already open, show their page again and say so."""
    existing = read_state(data_dir)
    if not existing or not is_responding(existing):
        return False
    print("Dashboard Plus is already open.")
    if open_browser:
        launching.show_page(existing.launch_url, True)
    if ready:
        ready.set()
    return True


def _close_on_signals(request_shutdown: Callable[[], None]) -> Callable[[], None]:
    """Treat the system's own "please stop" (a logout or shutdown, `kill`, a closed terminal window, Ctrl+Break) like Save
    and exit, so the closing backup is made and the run file removed (decision 0395). Only the main thread may do this;
    returns a function that puts the old handlers back."""
    if threading.current_thread() is not threading.main_thread():
        return lambda: None
    names = ("SIGTERM", "SIGHUP", "SIGBREAK")  # SIGHUP is not on Windows, SIGBREAK is only there
    before = {}
    for name in names:
        number = getattr(signal, name, None)
        if number is None:
            continue
        try:
            before[number] = signal.signal(number, lambda *_: request_shutdown())
        except (OSError, ValueError):
            pass

    def restore() -> None:
        for number, handler in before.items():
            try:
                signal.signal(number, handler)
            except (OSError, ValueError, TypeError):
                pass
    return restore


def _listen(front):
    """Listen on this computer only, on any free port the system gives, so a busy port never stops a start."""
    try:
        return create_server(front, host=HOST, port=0, threads=4, **IN_MEMORY)
    except OSError as error:
        raise launching.StartError(
            f"This computer did not let Dashboard Plus open its own private address ({HOST}). A security program may be "
            "blocking it: allow Dashboard Plus there, or restart the computer, then try again.") from error


def _daily_backups(data_dir: Path, extra_dir: Path | None, stopping: threading.Event) -> None:
    """Make today's backup now, then check again every hour until the program closes."""
    while not stopping.is_set():
        try:
            if not encryption_store.is_locked(data_dir):  # locked records wait for their password (decision 0376)
                backups.daily(data_dir, extra_dir)
        except Exception:  # noqa: BLE001 - a failed backup is logged and retried, never fatal
            log.exception("The daily backup could not be made")
        stopping.wait(3600)


def _serve(data_dir: Path, open_browser: bool, ready: threading.Event | None,
           modules_dir: Path | None, extra_backup_dir: Path | None, keys_dir: Path | None = None) -> None:
    encryption_store.settle(data_dir)
    # Encrypted records are opened by whoever types the password, on the page `Front` shows until then (decision 0376).
    report = None if encryption_store.is_on(data_dir) else startup.prepare(data_dir, modules_dir)
    token = secrets.token_urlsafe(32)
    session = secrets.token_urlsafe(32)
    stopping = threading.Event()
    holder: dict[str, object] = {}

    def request_shutdown() -> None:
        stopping.set()
        # Close from another thread so the current reply can finish first.
        threading.Timer(0.3, lambda: holder["server"].close()).start()

    def open_records(report):
        """The app for records that are open: at the start, and again each time locked records are opened."""
        app = create_app(token, request_shutdown, report, data_dir=data_dir, session_key=session,
                         extra_backup_dir=extra_backup_dir)
        app.config.update(PORT=port, HELPER_ADDRESS_RUN=run_id, KEYS_DIR=keys_dir)
        app.config["DOOR"] = Door(app, data_dir)  # other devices at home: shut unless the household has it on (0377)
        return app

    front = Front(data_dir, open_records, lambda: startup.prepare(data_dir, modules_dir), token, request_shutdown,
                  session, keys_dir)
    server = _listen(front)
    holder["server"] = server
    restore_signals = _close_on_signals(request_shutdown)  # before the run file says the program is up
    port = front.port = int(server.effective_port)
    state = RunState(port=port, token=token, pid=os.getpid(), session=session)

    path = state_file(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Holds the session key and the shutdown token: readable by this computer account only.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"port": port, "token": token, "pid": state.pid, "session": session}))
    db.keep_private(path.parent, path)
    # A separate file for connectors with only the address and a run ID (decision 0092), never the tokens above.
    try:
        run_id = helper_address.write(data_dir, port)
    except OSError:
        run_id = None
        log.warning("The connections' address file could not be written")
    if report is not None:
        front.show(open_records(report))
    log.info("Dashboard started on %s", state.url)

    print("Dashboard Plus is running.")
    if report is not None and report.backup is not None:
        print("Your records were updated for this version. A copy from before is kept in the backups folder:")
        print(f"  {report.backup.name}")
    if sys.stdout is not None and sys.stdout.isatty():
        print("Keep this window open while you use it.")
    print("To stop, click 'Save and exit' on the page.")
    if report is None:
        print("Your records are encrypted. Type the password in your browser to open them.")
    launching.show_page(state.launch_url, open_browser)
    try:
        if report is not None:
            backups.daily(data_dir, extra_backup_dir)
    except Exception:  # noqa: BLE001 - a failed backup is reported in Settings, not a reason to stop
        logging.getLogger("dashboard.backups").exception("The first daily backup could not be made")
    front.start(stopping, lambda: backups.daily(data_dir, extra_backup_dir))
    threading.Thread(target=_daily_backups, args=(data_dir, extra_backup_dir, stopping), daemon=True).start()
    if ready:
        ready.set()
    try:
        server.run()
    except (OSError, ValueError):
        # Closing the listening socket ends the loop with an error on some systems.
        if not stopping.is_set():
            raise
    finally:
        restore_signals()
        front.stop()
        try:
            path.unlink()
        except OSError:
            pass
        if run_id:
            helper_address.remove(data_dir, run_id)
        log.info("Dashboard stopped")
    stopping.set()
    if encryption_store.is_locked(data_dir):
        print("Closed. Your records are encrypted and were already locked. You can unplug the drive now.")
        return
    try:
        backups.on_close(data_dir, extra_backup_dir)
    except Exception:  # noqa: BLE001 - say so, but still finish closing
        log.exception("The backup on close could not be made")
        print("Note: the backup on close could not be made. Your data is still saved.")
    if encryption_store.is_on(data_dir) and not encryption_store.close(data_dir):
        print("Note: your last change could not be saved to the drive. If a backup was made as it closed, the change is in it.")
        return
    print("Saved and closed. You can unplug the drive now.")


def close_running(data_dir: Path, timeout: float = 10.0) -> bool:
    """Ask a running dashboard to close safely. Returns True if one was closed."""
    state = read_state(data_dir)
    if not state or not is_responding(state):
        return False
    request = urllib.request.Request(
        state.url + "api/shutdown", method="POST", headers={"X-Shutdown-Token": state.token}
    )
    with _OWN_COMPUTER.open(request, timeout=timeout):
        pass
    deadline = timeout
    step = 0.2
    while deadline > 0 and is_responding(state, timeout=step):
        threading.Event().wait(step)
        deadline -= step
    return True
