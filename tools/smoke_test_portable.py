"""Check a built portable folder or Mac app holds every file, start it fresh and on older records, check it answers, and close it safely."""
from __future__ import annotations

import http.cookiejar
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OLDER_DATA = ROOT / "tests" / "older_data" / "beta-0.1.0-garcia.sql"  # a made-up household saved by the 0.1.0 beta
SHIPPED = ("src/dashboard", "modules")  # what copy_program puts in every build
# Run by the bundled Python: every pinned library loads, `cryptography` makes a home certificate and encrypts, time
# zones are there, and SQLite can take the updates (decision 0386).
PARTS_CHECK = """
import importlib, sqlite3, ssl, sys, tempfile
from pathlib import Path
for name in ("flask", "waitress", "jinja2", "tzdata", "cryptography", "cffi", "pycparser", "webbrowser"):
    importlib.import_module(name)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
box = AESGCM(bytes(32))
assert box.decrypt(bytes(12), box.encrypt(bytes(12), b"words", None), None) == b"words"
from dashboard.core import tls
folder = Path(tempfile.mkdtemp())
tls.make_home(folder)
served = tls.serving(folder, ["192.168.0.2"])
ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(served.file)
from zoneinfo import ZoneInfo
ZoneInfo("Pacific/Auckland")
assert sqlite3.sqlite_version_info >= (3, 35), sqlite3.sqlite_version
import dashboard
print("every part works from", Path(dashboard.__file__).resolve().parents[2])
"""


def program_folder(folder: Path) -> Path:
    """Where a build keeps src, modules and lib."""
    return folder / "Contents" / "Resources" if folder.suffix == ".app" else folder / "app"


def missing_files(folder: Path, libraries: bool = True) -> list[str]:
    """Every program file in this repository that the build does not hold, or holds changed: code, database steps,
    templates, scripts, help pages, country packs and modules. With `libraries`, each pinned library too."""
    app, problems = program_folder(folder), []
    for part in SHIPPED:
        for path in sorted((ROOT / part).rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            name = path.relative_to(ROOT).as_posix()
            copy = app / name
            if not copy.is_file():
                problems.append(f"{name} is missing from the build")
            elif copy.read_bytes() != path.read_bytes():
                problems.append(f"{name} in the build is not the one in this repository")
    if libraries:
        have = {re.sub(r"[-_.]+", "-", p.name[:-len(".dist-info")]).lower() for p in (app / "lib").glob("*.dist-info")}
        for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
            pin = line.split("#", 1)[0].strip()
            if pin and re.sub(r"[-_.]+", "-", pin.replace("==", "-")).lower() not in have:
                problems.append(f"the library {pin} is missing from the build")
    return problems


def older_records(data: Path) -> None:
    """Put a made-up household saved by the 0.1.0 beta into an empty data folder."""
    data.mkdir(parents=True)
    conn = sqlite3.connect(data / "dashboard.db")
    try:
        conn.executescript(OLDER_DATA.read_text(encoding="utf-8"))
    finally:
        conn.close()


def wait_for(condition, seconds: float, step: float = 0.25) -> bool:
    """Poll `condition` until it is true or the time runs out."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(step)
    return False


OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def fetch(url: str, host: str | None = None) -> tuple[int, str]:
    """Return (status, body) for a GET request, keeping cookies like a browser.

    `host` forges the Host header, to check that such requests are refused.
    """
    request = urllib.request.Request(url, headers={"Host": host} if host else {})
    try:
        with OPENER.open(request, timeout=5) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        # Refusals (such as 403) still carry a page worth checking.
        return error.code, error.read().decode("utf-8", "replace")


def commands(folder: Path) -> tuple[list[str], list[str]]:
    """How to start the build, and how to run its bundled Python: (start, python).

    A Mac app (a folder ending in .app) is started through its own launcher, as Finder would; the
    launcher's failure window is turned off so a test machine never waits for a click."""
    if folder.suffix == ".app":
        python = [str(folder / "Contents" / "Resources" / "python" / "bin" / "python3"), "-I"]
        return [str(folder / "Contents" / "MacOS" / "Dashboard Plus")], python
    linux = folder / "app" / "python" / "bin" / "python3"
    if linux.exists():  # the Linux folder (decision 0233): started like its open-dashboard.sh, ignoring Python settings
        python = [str(linux), "-I"]
        return python + ["-m", "dashboard"], python
    python = [str(folder / "app" / "python" / ("python.exe" if sys.platform == "win32" else "python"))]
    return python + ["-m", "dashboard"], python


def check_mac_default(python: list[str]) -> list[str]:
    """Inside a Mac app, the records' default home must be Application Support, outside the app."""
    found = subprocess.run(python + ["-c", "from dashboard import data_location as d; print(d.default_data_dir())"],
                           capture_output=True, text=True, timeout=60).stdout.strip()
    expected = str(Path.home() / "Library" / "Application Support" / "Dashboard Plus")
    if found != expected:
        return [f"the Mac app's default data folder was {found!r}, not {expected!r}"]
    return []


def check_parts(python: list[str], env: dict | None = None) -> list[str]:
    """The bundled Python loads every library and can make a certificate, encrypt and update records."""
    done = subprocess.run(python + ["-c", PARTS_CHECK], capture_output=True, text=True, timeout=120, env=env)
    print(done.stdout.strip())
    return [] if done.returncode == 0 else [f"a part of the build does not work: {done.stderr.strip()[-800:]}"]


def run(folder: Path) -> list[str]:
    """Run the checks and return a list of failures (empty means it worked)."""
    start, python = commands(folder)
    failures = missing_files(folder) + check_parts(python)
    if folder.suffix == ".app" and sys.platform == "darwin":
        failures += check_mac_default(python)
    for older in (False, True):
        failures += [f"{'older records' if older else 'a fresh start'}: {f}" for f in run_once(start, python, older)]
    return failures


def run_once(start: list[str], python: list[str], older: bool = False, env: dict | None = None) -> list[str]:
    """Start it on an empty data folder, or on records an earlier version saved; check it answers and close it."""
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        if older:
            older_records(data)
        process = subprocess.Popen(start + ["--data", str(data), "--no-browser"],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   env=dict(env or os.environ, DASHBOARD_PLUS_NO_ALERT="1"))
        state_path = data / "run" / "dashboard.json"
        try:
            if not wait_for(state_path.exists, 30):
                return ["the program did not start within 30 seconds"]
            state = json.loads(state_path.read_text(encoding="utf-8"))
            base = f"http://127.0.0.1:{state['port']}/"
            status, body = fetch(base)
            if status != 403 or "open Dashboard Plus from its shortcut" not in body:
                failures.append(f"a browser without the launch link was not turned away (got {status})")
            status, body = fetch(f"{base}?key={state['session']}")
            if older:
                if status != 200 or "Dashboard Plus was updated." not in body:
                    failures.append(f"Home did not open and say the records were updated (got {status})")
                if len(list((data / "backups").glob("before-update-*.db"))) != 1:
                    failures.append("no copy was made before the update")
                status, body = fetch(f"{base}settings/health")
                if status != 200 or "No problems found" not in body:
                    failures.append(f"Is my data healthy? found something after the update (got {status})")
            elif status != 200 or "Welcome to Dashboard Plus" not in body:
                failures.append(f"the first-run wizard did not appear (got {status})")
            for name in ("list-sort.js", "received-ticks.js", "common.js"):
                if fetch(f"{base}static/{name}")[0] != 200:
                    failures.append(f"{name} was not served")
            if fetch(f"{base}help")[0] != 200:
                failures.append("the help pages did not open")
            status, _ = fetch(base, host="evil.example")
            if status != 403:
                failures.append(f"a request naming another host was not refused (got {status})")
            close = subprocess.run(python + ["-m", "dashboard", "--data", str(data), "--close"],
                                   capture_output=True, text=True, timeout=60, env=env)
            if "Saved and closed" not in close.stdout:
                failures.append(f"close command said: {close.stdout.strip()}")
            try:
                code = process.wait(timeout=20)
                if code != 0:
                    failures.append(f"the program exited with code {code}")
            except subprocess.TimeoutExpired:
                failures.append("the program did not stop after a safe close")
            if state_path.exists():
                failures.append("the run file was left behind after closing")
        finally:
            if process.poll() is None:
                process.kill()
            output = process.communicate()[0] if process.stdout else ""
            print(output)
    return failures


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns 1 if any check fails."""
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("Usage: python tools/smoke_test_portable.py <built folder, or the built Dashboard Plus.app>")
        return 2
    failures = run(Path(args[0]))
    if failures:
        print("Portable smoke test FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("Portable smoke test passed: it holds every file and library, showed the first-run wizard, updated records "
          "saved by the 0.1.0 beta, turned away a browser without the launch link and saved and closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
